"""Instruction fine-tuning for a Brain-X base checkpoint trained from scratch.

Only Brain-X checkpoints are fine-tuned; no third-party model weights are loaded.
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import torch
from torch.nn.utils import clip_grad_norm_

from .model import BrainXConfig, BrainXLanguageModel
from .tokenizer import ByteTokenizer, load_tokenizer_for_checkpoint


def load_pairs(path: Path, block_size: int, tokenizer=None):
    tokenizer = tokenizer or ByteTokenizer()
    samples = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = json.loads(line)
            prompt = str(item["prompt"]).strip()
            answer = str(item["answer"]).strip()
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise SystemExit(f"Invalid instruction row at line {line_number}: {exc}") from exc
        if not prompt or not answer:
            continue
        prefix_ids = tokenizer.encode(f"User: {prompt}\nBrain-X:")
        answer_ids = tokenizer.encode(" " + answer + "\n") + [tokenizer.eos_id]
        sequence = ([tokenizer.bos_id] + prefix_ids + answer_ids)[:block_size + 1]
        if len(sequence) < len(prefix_ids) + 3:
            continue
        inputs = sequence[:-1]
        labels = sequence[1:]
        first_answer_target = min(len(prefix_ids), len(labels))
        labels[:first_answer_target] = [-100] * first_answer_target
        inputs += [tokenizer.pad_id] * (block_size - len(inputs))
        labels += [-100] * (block_size - len(labels))
        samples.append((inputs, labels))
    if len(samples) < 100:
        raise SystemExit(f"Only {len(samples)} usable examples. Add at least 100 licensed prompt/answer pairs; more are recommended.")
    return torch.tensor([x for x, _ in samples]), torch.tensor([y for _, y in samples])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-checkpoint", type=Path, default=Path("checkpoints/brainx-small.pt"))
    parser.add_argument("--data", type=Path, default=Path("data/instructions/train.jsonl"))
    parser.add_argument("--out", type=Path, default=Path("checkpoints/brainx-instruct.pt"))
    parser.add_argument("--steps", type=int, default=5000)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=5e-5)
    parser.add_argument("--seed", type=int, default=20261211)
    args = parser.parse_args()

    if not args.base_checkpoint.exists():
        raise SystemExit("Train the Brain-X base model first. No external checkpoint can be substituted.")
    random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    if device.type == "cpu":
        print("Warning: CPU fine-tuning is for small smoke tests; use a GPU for real training.")
    saved = torch.load(args.base_checkpoint, map_location=device, weights_only=True)
    config = BrainXConfig(**saved["config"])
    tokenizer = load_tokenizer_for_checkpoint(args.base_checkpoint, saved)
    model = BrainXLanguageModel(config).to(device)
    model.load_state_dict(saved["model"])
    inputs, labels = load_pairs(args.data, config.block_size, tokenizer=tokenizer)
    split = max(1, int(len(inputs) * 0.95))
    if split >= len(inputs):
        split = len(inputs) - 1
    train_inputs, val_inputs = inputs[:split], inputs[split:]
    train_labels, val_labels = labels[:split], labels[split:]

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    model.train()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for step in range(1, args.steps + 1):
        indices = torch.randint(0, len(train_inputs), (args.batch_size,))
        x, y = train_inputs[indices].to(device), train_labels[indices].to(device)
        _, loss = model(x, y)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step == 1 or step % 100 == 0 or step == args.steps:
            model.eval()
            with torch.no_grad():
                sample = min(args.batch_size, len(val_inputs))
                _, val_loss = model(val_inputs[:sample].to(device), val_labels[:sample].to(device))
            model.train()
            print(f"step {step}/{args.steps} | train {loss.item():.4f} | val {val_loss.item():.4f}")
            output = {
                "model": model.state_dict(),
                "config": config.to_dict(),
                "step": step,
                "source": "brainx_random_base_plus_sft",
                "tokenizer_type": saved.get("tokenizer_type", "byte"),
                "tokenizer_file": saved.get("tokenizer_file"),
            }
            torch.save(output, args.out)
            if output["tokenizer_type"] == "bpe" and saved.get("tokenizer_file"):
                sidecar = args.base_checkpoint.parent / Path(saved["tokenizer_file"]).name
                target = args.out.parent / Path(saved["tokenizer_file"]).name
                if sidecar.is_file() and sidecar.resolve() != target.resolve():
                    target.write_bytes(sidecar.read_bytes())
    print(f"Saved instruction-tuned Brain-X checkpoint: {args.out}")


if __name__ == "__main__":
    main()
