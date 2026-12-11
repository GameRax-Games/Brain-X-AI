"""Train the experimental Brain-X video diffusion model from random weights.

Manifest format: one JSON object per line, e.g.
{"video":"clips/clip001.mp4","prompt":"A small red ball bouncing on a table."}
"""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.nn import functional as F
from torch.nn.utils import clip_grad_norm_

from .tokenizer import ByteTokenizer, PAD_ID
from .video_model import BrainXVideoDiffusion, cosine_beta_schedule


def load_clip(path: Path, frames: int, size: int) -> torch.Tensor:
    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {path}")
    total = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    if total < 1:
        capture.release()
        raise ValueError(f"Video contains no frames: {path}")
    positions = np.linspace(0, max(total - 1, 0), frames).round().astype(int)
    result = []
    for position in positions:
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(position))
        ok, frame = capture.read()
        if not ok:
            frame = np.zeros((size, size, 3), dtype=np.uint8)
        frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = frame.shape[:2]
        side = min(h, w)
        y, x = (h - side) // 2, (w - side) // 2
        frame = frame[y:y + side, x:x + side]
        frame = cv2.resize(frame, (size, size), interpolation=cv2.INTER_AREA)
        result.append(frame)
    capture.release()
    array = np.stack(result).astype(np.float32) / 127.5 - 1.0
    return torch.from_numpy(array).permute(3, 0, 1, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("data/video/manifest.jsonl"))
    parser.add_argument("--steps", type=int, default=20000)
    parser.add_argument("--batch-size", type=int, default=4)
    parser.add_argument("--frames", type=int, default=8)
    parser.add_argument("--size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--out", type=Path, default=Path("checkpoints/brainx-video.pt"))
    parser.add_argument("--seed", type=int, default=20261211)
    args = parser.parse_args()

    if not torch.cuda.is_available():
        raise SystemExit("Video-model training needs a CUDA GPU. This runtime is CPU-only; no weights were trained.")
    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    device = torch.device("cuda")
    entries = [json.loads(line) for line in args.manifest.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len(entries) < 1000:
        raise SystemExit(f"Found {len(entries)} prompt/video pairs. Supply at least 1,000 to begin experiments; much more is needed for quality.")
    base_dir = args.manifest.parent
    tokenizer = ByteTokenizer()
    clips = []
    for item in entries:
        video_path = (base_dir / item["video"]).resolve()
        tokens = tokenizer.encode(item["prompt"], add_bos=True)[:256]
        tokens += [PAD_ID] * (256 - len(tokens))
        clips.append((str(video_path), tokens))
    model = BrainXVideoDiffusion().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=0.01)
    alpha_bar = torch.cumprod(1 - cosine_beta_schedule(1000, device), dim=0)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    model.train()
    for step in range(1, args.steps + 1):
        batch = random.choices(clips, k=args.batch_size)
        clean = torch.stack([load_clip(Path(path), args.frames, args.size) for path, _ in batch]).to(device)
        text = torch.tensor([tokens for _, tokens in batch], dtype=torch.long, device=device)
        time_ids = torch.randint(0, 1000, (args.batch_size,), device=device)
        noise = torch.randn_like(clean)
        a = alpha_bar[time_ids][:, None, None, None, None]
        noisy = torch.sqrt(a) * clean + torch.sqrt(1 - a) * noise
        prediction = model(noisy, time_ids, text)
        loss = F.mse_loss(prediction, noise)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
        if step == 1 or step % 100 == 0:
            print(f"step {step}/{args.steps} | noise loss {loss.item():.5f}")
            torch.save({"model": model.state_dict(), "step": step, "seed": args.seed,
                        "source": "random_initialization", "frames": args.frames,
                        "size": args.size}, args.out)
    print(f"Saved video model checkpoint: {args.out}")


if __name__ == "__main__":
    main()
