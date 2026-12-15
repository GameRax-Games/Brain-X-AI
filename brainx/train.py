"""Train or resume the Brain-X language model from random initialization."""
from __future__ import annotations

import argparse
import random
import shutil
import time
from pathlib import Path

import torch
from torch.nn.utils import clip_grad_norm_

from .bpe_tokenizer import BrainXBpeTokenizer
from .model import BrainXConfig, BrainXLanguageModel
from .tokenizer import ByteTokenizer


def find_text_files(data_dir: Path) -> list[Path]:
    paths = sorted(Path(data_dir).rglob("*.txt"))
    paths = [path for path in paths if path.is_file() and path.stat().st_size > 0]
    if not paths:
        raise SystemExit(f"No non-empty .txt training files found in {data_dir}")
    return paths


def load_corpus(data_dir: Path, tokenizer=None) -> torch.Tensor:
    paths = find_text_files(data_dir)
    tokenizer = tokenizer or ByteTokenizer()
    encoded: list[int] = []
    for path in paths:
        text = path.read_text(encoding="utf-8", errors="replace").strip()
        if not text:
            continue
        encoded.extend(tokenizer.encode(text, add_bos=True))
        encoded.append(tokenizer.eos_id)
    if len(encoded) < 4096:
        raise SystemExit(
            f"Only {len(encoded):,} tokens found after tokenization. Add a larger, legally usable "
            "corpus (4,096 is only a smoke-test minimum; millions or more are recommended)."
        )
    return torch.tensor(encoded, dtype=torch.long)


def get_batch(data: torch.Tensor, batch_size: int, block_size: int, device: torch.device):
    if len(data) <= block_size + 1:
        raise ValueError("Corpus must be longer than block_size + 1")
    starts = torch.randint(0, len(data) - block_size - 1, (batch_size,))
    x = torch.stack([data[s:s + block_size] for s in starts])
    y = torch.stack([data[s + 1:s + block_size + 1] for s in starts])
    return x.to(device), y.to(device)


@torch.no_grad()
def estimate_loss(model, train_data, val_data, batch_size, block_size, device, batches=12):
    model.eval()
    result = {}
    for name, data in (("train", train_data), ("val", val_data)):
        losses = []
        for _ in range(batches):
            x, y = get_batch(data, batch_size, block_size, device)
            _, loss = training_model(x, y)
            losses.append(float(loss))
        result[name] = sum(losses) / len(losses)
    model.train()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path("data/text"))
    parser.add_argument("--out", type=Path, default=Path("checkpoints/brainx-small.pt"))
    parser.add_argument("--steps", type=int, default=10000,
                        help="Number of additional optimizer steps to run.")
    parser.add_argument("--resume-from", type=Path, default=None,
                        help="Resume model and optimizer state from a Brain-X checkpoint.")
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--block-size", type=int, default=512)
    parser.add_argument("--d-model", type=int, default=512)
    parser.add_argument("--layers", type=int, default=8)
    parser.add_argument("--heads", type=int, default=8)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--eval-every", type=int, default=250)
    parser.add_argument("--seed", type=int, default=20261211)
    parser.add_argument("--tokenizer-type", choices=("bpe", "byte"), default="bpe")
    parser.add_argument("--tokenizer-path", type=Path, default=None)
    parser.add_argument("--tokenizer-vocab-size", type=int, default=16000)
    parser.add_argument("--tokenizer-min-frequency", type=int, default=2)
    parser.add_argument("--reuse-tokenizer", action="store_true",
                        help="Reuse an existing BPE tokenizer file instead of training a new vocabulary.")
    args = parser.parse_args()

    if args.steps < 1:
        raise SystemExit("--steps must be at least 1.")
    if args.eval_every < 1:
        raise SystemExit("--eval-every must be at least 1.")

    random.seed(args.seed)
    torch.manual_seed(args.seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training on {device}. New models start from RANDOM initialization; no pretrained weights are loaded.")
    if device.type == "cpu":
        print("CPU mode is for smoke tests only. Use a CUDA GPU for meaningful training.")

    paths = find_text_files(args.data_dir)
    resume_checkpoint = None
    if args.resume_from is not None:
        if not args.resume_from.is_file():
            raise SystemExit(f"Resume checkpoint not found: {args.resume_from}")
        try:
            resume_checkpoint = torch.load(args.resume_from, map_location="cpu", weights_only=True)
        except Exception as exc:
            raise SystemExit(f"Could not safely read resume checkpoint: {exc}") from exc
        if not isinstance(resume_checkpoint, dict) or "model" not in resume_checkpoint or "config" not in resume_checkpoint:
            raise SystemExit("The resume file is not a valid Brain-X checkpoint.")
        saved_tokenizer_type = resume_checkpoint.get("tokenizer_type", "byte")
        if saved_tokenizer_type != args.tokenizer_type:
            raise SystemExit(
                f"Checkpoint uses tokenizer type '{saved_tokenizer_type}', but "
                f"--tokenizer-type '{args.tokenizer_type}' was requested."
            )

    tokenizer_output_path = args.tokenizer_path or args.out.with_name(f"{args.out.stem}.tokenizer.json")
    tokenizer = None
    tokenizer_type = args.tokenizer_type

    if tokenizer_type == "bpe":
        if args.reuse_tokenizer:
            if args.tokenizer_path is not None:
                tokenizer_input_path = args.tokenizer_path
            elif resume_checkpoint is not None:
                saved_name = resume_checkpoint.get("tokenizer_file")
                if not saved_name:
                    raise SystemExit("Resume checkpoint does not identify its BPE tokenizer sidecar.")
                tokenizer_input_path = args.resume_from.with_name(saved_name)
            else:
                tokenizer_input_path = tokenizer_output_path

            if not tokenizer_input_path.is_file():
                raise SystemExit(f"Tokenizer file not found: {tokenizer_input_path}")
            tokenizer = BrainXBpeTokenizer.from_file(tokenizer_input_path)
            print(f"Reusing Brain-X BPE tokenizer: {tokenizer_input_path}")
            if tokenizer_input_path.resolve() != tokenizer_output_path.resolve():
                tokenizer_output_path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(tokenizer_input_path, tokenizer_output_path)
                print(f"Copied tokenizer beside output checkpoint: {tokenizer_output_path}")
        else:
            if resume_checkpoint is not None:
                raise SystemExit("When resuming a BPE checkpoint, pass --reuse-tokenizer to preserve its vocabulary.")
            print("Training Brain-X byte-level BPE vocabulary from the supplied text corpus...")
            tokenizer = BrainXBpeTokenizer.train_from_files(
                paths,
                tokenizer_output_path,
                vocab_size=args.tokenizer_vocab_size,
                min_frequency=args.tokenizer_min_frequency,
            )
            print(f"Saved corpus-trained tokenizer: {tokenizer_output_path} | vocabulary: {tokenizer.vocab_size:,}")
    elif args.reuse_tokenizer or args.tokenizer_path:
        raise SystemExit("--reuse-tokenizer and --tokenizer-path can only be used with --tokenizer-type bpe.")

    all_tokens = load_corpus(args.data_dir, tokenizer)
    split = int(len(all_tokens) * 0.90)
    if split <= args.block_size + 1 or len(all_tokens) - split <= args.block_size + 1:
        raise SystemExit("Corpus too small for this block size; add more text or reduce --block-size.")
    train_data, val_data = all_tokens[:split], all_tokens[split:]

    config = BrainXConfig(
        vocab_size=tokenizer.vocab_size if tokenizer is not None else ByteTokenizer.vocab_size,
        block_size=args.block_size,
        d_model=args.d_model,
        n_heads=args.heads,
        n_layers=args.layers,
        eos_token_id=tokenizer.eos_id if tokenizer is not None else ByteTokenizer.eos_id,
    )

    model = BrainXLanguageModel(config).to(device)
    training_model = model
    if device.type == "cuda" and torch.cuda.device_count() > 1:
        gpu_ids = list(range(torch.cuda.device_count()))
        training_model = torch.nn.DataParallel(
            model,
            device_ids=gpu_ids,
            output_device=gpu_ids[0],
        )
        print(
            "Multi-GPU training enabled with DataParallel on "
            f"{len(gpu_ids)} GPUs: "
            + ", ".join(torch.cuda.get_device_name(i) for i in gpu_ids)
        )
    else:
        print("Training on one GPU; only one CUDA device is visible.")

    param_count = sum(p.numel() for p in model.parameters())
    print(f"Parameters: {param_count:,} | corpus tokens: {len(all_tokens):,}")

    # Keep the optimizer and checkpoint attached to the unwrapped model so
    # checkpoints remain loadable by brainx.chat and future resume runs.
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.1)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))
    start_step = 0

    if resume_checkpoint is not None:
        if resume_checkpoint["config"] != config.to_dict():
            raise SystemExit(
                "Resume checkpoint architecture does not match the requested configuration. "
                "Use the same block size, model width, layer count, head count, and tokenizer."
            )
        model.load_state_dict(resume_checkpoint["model"])
        if "optimizer" in resume_checkpoint:
            optimizer.load_state_dict(resume_checkpoint["optimizer"])
            print("Restored optimizer state.")
        else:
            print("WARNING: checkpoint has no optimizer state; model weights will resume with a fresh optimizer.")
        if "scaler" in resume_checkpoint:
            scaler.load_state_dict(resume_checkpoint["scaler"])
        start_step = int(resume_checkpoint.get("step", 0))
        if start_step < 0:
            raise SystemExit("Resume checkpoint contains an invalid training step.")
        print(f"Resumed model weights from {args.resume_from} at step {start_step}.")
        if "torch_rng_state" in resume_checkpoint:
            torch.set_rng_state(resume_checkpoint["torch_rng_state"])
        if device.type == "cuda" and "cuda_rng_states" in resume_checkpoint:
            torch.cuda.set_rng_state_all(resume_checkpoint["cuda_rng_states"])

    args.out.parent.mkdir(parents=True, exist_ok=True)
    started = time.time()
    model.train()
    final_step = start_step + args.steps

    for step in range(start_step + 1, final_step + 1):
        x, y = get_batch(train_data, args.batch_size, args.block_size, device)
        optimizer.zero_grad(set_to_none=True)
        with torch.autocast(device_type=device.type, dtype=torch.float16,
                            enabled=(device.type == "cuda")):
            _, loss = training_model(x, y)
        scaler.scale(loss).backward()
        scaler.unscale_(optimizer)
        clip_grad_norm_(model.parameters(), 1.0)
        scaler.step(optimizer)
        scaler.update()

        if step == start_step + 1 or step % args.eval_every == 0 or step == final_step:
            metrics = estimate_loss(training_model, train_data, val_data, args.batch_size,
                                    args.block_size, device)
            elapsed = time.time() - started
            print(f"step {step:>7}/{final_step} | train {metrics['train']:.4f} "
                  f"| val {metrics['val']:.4f} | elapsed {elapsed:.1f}s")

            checkpoint = {
                "model": model.state_dict(),
                "optimizer": optimizer.state_dict(),
                "scaler": scaler.state_dict(),
                "config": config.to_dict(),
                "step": step,
                "train_loss": metrics["train"],
                "val_loss": metrics["val"],
                "seed": args.seed,
                "source": "random_initialization",
                "tokenizer_type": tokenizer_type,
                "tokenizer_file": tokenizer_output_path.name if tokenizer_type == "bpe" else None,
                "torch_rng_state": torch.get_rng_state(),
                "cuda_rng_states": torch.cuda.get_rng_state_all() if device.type == "cuda" else [],
            }
            torch.save(checkpoint, args.out)

    print(f"Saved trained-from-scratch checkpoint: {args.out}")
    print(f"Training step: {final_step}; saved tokenizer: {tokenizer_output_path if tokenizer_type == 'bpe' else 'byte tokenizer'}")


if __name__ == "__main__":
    main()
