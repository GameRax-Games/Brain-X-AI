# Brain-X: train our own models

This repository contains original model code initialized with random weights. It does not load a downloaded language model, external pretrained tokenizer vocabulary, pretrained video model, or hosted LLM/video API for model inference.

## Language model components

- brainx/model.py: decoder-only Transformer with RMSNorm, causal attention, SwiGLU blocks, tied embeddings, and configurable vocabulary size.
- brainx/bpe_tokenizer.py: byte-level BPE tokenizer whose merges/vocabulary are learned from the supplied text files. It has a complete byte alphabet, so unseen scripts and UTF-8 text can still be represented.
- brainx/tokenizer.py: legacy UTF-8 byte tokenizer for backwards compatibility and small smoke tests.
- brainx/train.py: next-token training from random model weights; BPE tokenizer training is the default.
- brainx/chat.py: local inference that reloads the exact tokenizer saved alongside a BPE checkpoint.
- brainx/sft.py: instruction fine-tuning using the checkpoint's matching tokenizer.

## Train the language model

Use Python 3.11+ and install dependencies:

    python -m pip install -r requirements.txt

Place licensed UTF-8 text files under data/text/ (subfolders are allowed), then run:

    python -m brainx.train --data-dir data/text --steps 10000 --batch-size 8

By default, the trainer:
1. Finds non-empty .txt files under the data directory.
2. Learns a byte-level BPE vocabulary from those files, starting with a byte alphabet and no pretrained merges.
3. Saves the tokenizer beside the checkpoint as brainx-small.tokenizer.json.
4. Tokenizes the text and trains the Transformer from randomly initialized weights.
5. Saves the model checkpoint, optimizer/scaler state, training step, RNG state, and tokenizer metadata so training can be resumed.

Keep the .pt checkpoint and its .tokenizer.json sidecar together. Each `--steps` value is an additional number of optimizer steps. To continue a saved run without resetting model weights, optimizer state, or the BPE vocabulary, use:

    python -m brainx.train --data-dir data/text --out checkpoints/brainx-small.pt --resume-from checkpoints/brainx-small.pt --reuse-tokenizer --steps 10000

For a small smoke test, the byte tokenizer can be explicitly selected:

    python -m brainx.train --data-dir data/text --tokenizer-type byte --steps 3 --batch-size 2 --block-size 64 --d-model 64 --layers 2 --heads 2

The trainer's 4,096-token floor is only a code smoke-test guard. It is not enough to learn general language ability. Meaningful language modelling needs a much larger, varied corpus, held-out validation data, and extensive evaluation. Byte-level BPE makes multilingual text more token-efficient than one token per UTF-8 byte, but it does not itself teach the model any language.

## Instruction fine-tuning

After training the base model, prepare licensed prompt/answer pairs in data/instructions/train.jsonl and run:

    python -m brainx.sft --base-checkpoint checkpoints/brainx-small.pt --data data/instructions/train.jsonl

The fine-tuned checkpoint is saved to checkpoints/brainx-instruct.pt. Keep the tokenizer sidecar with the fine-tuned checkpoint; the SFT script copies it when needed.

## Experimental video model

The video model is a separate prototype using a tiny text-conditioned 3D diffusion denoiser. It currently targets 8-frame, 32x32 RGB clips and is not a high-quality video generator. It needs its own licensed paired video/prompt dataset and CUDA training.

## Data rights and privacy

Use only text that you wrote, that is public domain, or that you are licensed or explicitly permitted to use for model training. Check each dataset's terms; a page being publicly viewable does not automatically grant training rights. Do not include private messages, personal information, or other people's private conversations.

## Honest capability status

The architecture and training code are original to this repository, and model weights start from random initialization. No useful trained Brain-X language or video checkpoint is included yet. The first model is a research-scale starter, not a ChatGPT replacement. High-quality multilingual, reasoning, voice, image, and video capabilities require separate model/data pipelines, substantially more compute, careful evaluation, safety testing, and iteration.
