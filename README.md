[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/GameRax-Games/Brain-X-AI/blob/main/notebooks/brainx_train_colab.ipynb)

# Brain-X AI

Brain-X is being developed as an original, self-trained AI system. The live website is a UI and account shell; its chat and video endpoints intentionally remain disabled until Brain-X's own models have trained checkpoints installed.

## Model independence

- No hosted LLM API is used for chat inference.
- No third-party video-generation model is used.
- Model weights start from random initialization.
- The project contains its own byte tokenizer, Transformer language model, text training loop, local inference script, and an experimental video diffusion training pipeline.

## Repository layout

- brainx/tokenizer.py — UTF-8 byte tokenizer with special tokens.
- brainx/model.py — original decoder-only Transformer architecture.
- brainx/train.py — next-token language-model training from random weights.
- brainx/chat.py — local inference from a trained Brain-X checkpoint.
- brainx/sft.py — instruction fine-tuning on local Brain-X base weights.
- brainx/video_model.py — experimental text-conditioned 3D diffusion architecture.
- brainx/train_video.py — video diffusion training from random weights.
- brainx/generate_video.py — local low-resolution video generation from a trained checkpoint.
- worker.js — website/API gateway; no hosted model calls.
- index.html — responsive chat and Video Studio interface.
- TRAINING_FROM_SCRATCH.md — setup and training guide.

## Current status

- Original model source code: committed.
- CPU tests: added; need to be run in CI or a local Python environment.
- Language-model checkpoint: not trained yet.
- Video-model checkpoint: not trained yet.
- Live chat: disabled until a Brain-X language checkpoint and inference runtime are installed.
- Live video: disabled until a Brain-X video checkpoint and inference runtime are installed.

The connected environment has PyTorch CPU-only and no CUDA GPU. No meaningful language or video training has been performed there. Do not describe random weights as a trained or capable AI.

## Training

Install dependencies and follow TRAINING_FROM_SCRATCH.md. Use only datasets you own, that are public-domain, or that you are licensed to use. Meaningful language capability requires a large, diverse dataset and substantial GPU compute. The video model is experimental and currently targets only 8-frame, 32x32 RGB clips.

## Infrastructure

- GitHub stores source code.
- Supabase Auth and Postgres store user accounts and private conversation/video-job metadata.
- Cloudflare Workers serves the website and API shell.
- Cloudflare is not used as an external AI model provider in this version.

The first self-trained model is a research-scale starter, not a ChatGPT competitor. Higher quality will require more data, larger models, GPU training, evaluation, safety checks, and iteration.
