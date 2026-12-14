"""Run a local Brain-X language-model checkpoint."""
from __future__ import annotations

import argparse
from pathlib import Path
import torch

from .model import BrainXConfig, BrainXLanguageModel
from .tokenizer import load_tokenizer_for_checkpoint


def load_model(checkpoint: Path, device: torch.device):
    saved = torch.load(checkpoint, map_location=device, weights_only=True)
    config = BrainXConfig(**saved["config"])
    model = BrainXLanguageModel(config).to(device)
    model.load_state_dict(saved["model"])
    model.eval()
    return model, saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", type=Path, default=Path("checkpoints/brainx-small.pt"))
    parser.add_argument("--max-new-tokens", type=int, default=160)
    args = parser.parse_args()
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, metadata = load_model(args.checkpoint, device)
    tokenizer = load_tokenizer_for_checkpoint(args.checkpoint, metadata)
    print(f"Brain-X local model | training step {metadata['step']} | type /exit to quit")
    history = ""
    while True:
        try:
            prompt = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if prompt.lower() in {"/exit", "/quit"}:
            break
        if not prompt:
            continue
        history += f"\nUser: {prompt}\nBrain-X:"
        ids = tokenizer.encode(history, add_bos=True)
        context = torch.tensor([ids], dtype=torch.long, device=device)
        generated = model.generate(context, max_new_tokens=args.max_new_tokens)
        response = tokenizer.decode(generated[0, len(ids):].tolist()).strip()
        print(f"Brain-X: {response or '[The model has not learned to answer yet.]'}")
        history += response
        history = history[-model.config.block_size * 6:]


if __name__ == "__main__":
    main()
