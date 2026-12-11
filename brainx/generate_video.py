"""Generate a tiny experimental clip using a trained Brain-X video checkpoint."""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
import torch

from .tokenizer import ByteTokenizer, PAD_ID
from .video_model import BrainXVideoDiffusion, sample_video


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/brainx-video.pt"))
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--out", type=Path, default=Path("brainx-experimental.mp4"))
    parser.add_argument("--steps", type=int, default=100)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    saved = torch.load(args.checkpoint, map_location=device, weights_only=True)
    model = BrainXVideoDiffusion().to(device)
    model.load_state_dict(saved["model"])
    tokenizer = ByteTokenizer()
    tokens = tokenizer.encode(args.prompt, add_bos=True)[:256]
    tokens += [PAD_ID] * (256 - len(tokens))
    token_tensor = torch.tensor([tokens], dtype=torch.long, device=device)
    generated = sample_video(model, token_tensor, steps=args.steps, device=device)[0]
    frames = ((generated.permute(1, 2, 3, 0).cpu().numpy() + 1) * 127.5).clip(0, 255).astype(np.uint8)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    height, width = frames.shape[1:3]
    writer = cv2.VideoWriter(str(args.out), cv2.VideoWriter_fourcc(*"mp4v"), 4, (width, height))
    if not writer.isOpened():
        raise SystemExit(f"Could not create video file: {args.out}")
    for frame in frames:
        writer.write(cv2.cvtColor(frame, cv2.COLOR_RGB2BGR))
    writer.release()
    print(f"Generated {len(frames)} frames at {width}x{height}: {args.out}")


if __name__ == "__main__":
    main()
