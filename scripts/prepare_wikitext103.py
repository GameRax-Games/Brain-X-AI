"""Prepare the licensed English WikiText-103 corpus for Brain-X scratch training.

This downloads text data only. It does not download model weights or a pretrained
tokenizer. The Brain-X tokenizer and Transformer are trained from the corpus and
random initialization respectively.
"""
from __future__ import annotations

import argparse
from pathlib import Path


DATASET_ID = "Salesforce/wikitext"
DATASET_CONFIG = "wikitext-103-raw-v1"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/text/wikitext-103-train.txt"),
        help="Output UTF-8 text file.",
    )
    parser.add_argument(
        "--max-rows",
        type=int,
        default=None,
        help="Optional row cap for a small data-pipeline test. Omit to stream the full train split.",
    )
    args = parser.parse_args()

    if args.max_rows is not None and args.max_rows < 1:
        raise SystemExit("--max-rows must be positive.")

    try:
        from datasets import load_dataset
    except ImportError as exc:
        raise SystemExit(
            "Missing optional dependency. Install it with: "
            "python -m pip install 'datasets>=3.3'"
        ) from exc

    print(f"Streaming {DATASET_ID} / {DATASET_CONFIG} (train split)...")
    rows = load_dataset(
        DATASET_ID,
        DATASET_CONFIG,
        split="train",
        streaming=True,
    )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    row_count = 0
    char_count = 0

    with args.output.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            text = row.get("text", "")
            if isinstance(text, str) and text.strip():
                handle.write(text.rstrip() + "\n")
                char_count += len(text)
            row_count += 1

            if row_count % 50_000 == 0:
                print(f"Processed {row_count:,} rows | {char_count:,} text characters")

            if args.max_rows is not None and row_count >= args.max_rows:
                break

    if row_count == 0 or args.output.stat().st_size == 0:
        args.output.unlink(missing_ok=True)
        raise SystemExit("The dataset stream returned no usable text rows.")

    print(f"Saved {row_count:,} rows and {char_count:,} text characters to {args.output}")
    print("Dataset source: https://huggingface.co/datasets/Salesforce/wikitext")
    print("Preserve the dataset attribution and license obligations when sharing derived work.")


if __name__ == "__main__":
    main()
