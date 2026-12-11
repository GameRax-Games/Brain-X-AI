# Brain-X: training our own models

This repository contains original model code initialized with random weights.
It does not load a downloaded language model, external tokenizer vocabulary,
pretrained video model, or hosted LLM/video API for model inference.

## What is included

- brainx/tokenizer.py: UTF-8 byte tokenizer created for this project.
- brainx/model.py: decoder-only Transformer with RMSNorm, causal attention,
  SwiGLU blocks, tied token embeddings, and random initialization.
- brainx/train.py: next-token training loop, validation loss, checkpointing.
- brainx/chat.py: local inference from a trained Brain-X checkpoint.
- brainx/video_model.py: experimental text-conditioned 3D diffusion denoiser.
- brainx/train_video.py: prompt/video-pair diffusion training from random weights.
- brainx/generate_video.py: creates a short, low-resolution clip from a trained
  Brain-X video checkpoint.

## Train the language model

Use Python 3.11+ and install dependencies:

    python -m pip install -r requirements.txt

Add licensed UTF-8 text files under data/text/, then run:

    python -m brainx.train --data-dir data/text --steps 10000 --batch-size 16
    python -m brainx.chat --checkpoint checkpoints/brainx-small.pt

## Instruction fine-tuning

After training the base model, prepare licensed prompt/answer pairs in data/instructions/train.jsonl and run:

    python -m brainx.sft --base-checkpoint checkpoints/brainx-small.pt --data data/instructions/train.jsonl

The fine-tuned checkpoint is saved to checkpoints/brainx-instruct.pt.

For meaningful results, use a GPU and a large, varied corpus. The default model
is a research-scale starter, not a ChatGPT replacement. A tiny corpus can make
the model memorize text without learning general language ability.

## Train the experimental video model

Create data/video/manifest.jsonl using the format in data/video/README.md,
then install the video dependencies and run:

    python -m brainx.train_video --manifest data/video/manifest.jsonl --steps 20000
    python -m brainx.generate_video --checkpoint checkpoints/brainx-video.pt --prompt 'A red kite flying over a field.'

The current video architecture is deliberately tiny: 8 frames, 32x32 RGB,
text-conditioned 3D diffusion. It is a research demonstration, not a
high-quality video generator. Training exits early without CUDA.

## Important honesty about model quality

The architecture and training code are original to this repository, and
weights begin from random initialization. No trained Brain-X checkpoint is
included yet. The connected runtime checked for this project has CPU-only
PyTorch and no CUDA GPU. No model training or video generation has completed
in that runtime. High-quality text and video models require much larger
datasets, substantial GPU compute, evaluation, safety testing, and iteration.