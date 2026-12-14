[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/GameRax-Games/Brain-X-AI/blob/main/notebooks/brainx_train_colab.ipynb)

# Brain-X AI

Brain-X is being developed as an original, self-trained AI system. The live website is a UI and account shell; chat and video endpoints remain disabled until Brain-X's own models have trained checkpoints installed.

## Model independence

- No hosted LLM API is used for chat inference.
- No third-party video-generation model is used.
- Language-model weights start from random initialization.
- Brain-X trains its own byte-level BPE tokenizer from the supplied licensed text corpus.
- The project contains its own decoder-only Transformer, text-training loop, local inference script, instruction fine-tuning path, and an experimental video diffusion training pipeline.

## Repository layout

- brainx/tokenizer.py — UTF-8 byte tokenizer retained for compatibility and smoke tests.
- brainx/bpe_tokenizer.py — Brain-X byte-level BPE vocabulary trainer and tokenizer wrapper.
- brainx/model.py — decoder-only Transformer with RMSNorm, causal attention, SwiGLU blocks, tied embeddings, and random initialization.
- brainx/train.py — next-token training from random weights; trains a BPE tokenizer from the local corpus by default.
- brainx/chat.py — local inference using the exact tokenizer stored with a Brain-X checkpoint.
- brainx/sft.py — instruction fine-tuning on Brain-X base weights and its matching tokenizer.
- brainx/video_model.py — experimental text-conditioned 3D diffusion architecture.
- brainx/train_video.py — video diffusion training from local prompt/video pairs.
- worker.js — website/API gateway; no hosted model calls.
- index.html — responsive chat and Video Studio interface.
- notebooks/brainx_train_colab.ipynb — Google Colab T4 training pilot.

## Current status

- Original language-model architecture and training source: committed.
- Corpus-trained byte-level BPE tokenizer: implemented; requires a real licensed corpus to create a useful vocabulary.
- CPU/GPU smoke tests: included in GitHub Actions; check the latest workflow result before treating a change as verified.
- Language-model checkpoint: not trained yet.
- Video-model checkpoint: not trained yet.
- Live chat and video generation: disabled until Brain-X-owned checkpoints and inference runtimes are installed.

A previous Colab smoke test confirmed that the earlier byte-token training pipeline could execute on a Tesla T4. That smoke test used synthetic sample text and is not a capable trained model. The new BPE pipeline still needs to be run on the selected real corpus.

See [BRAINX_ROADMAP.md](BRAINX_ROADMAP.md) for the staged multimodal development plan.

## Training

Install dependencies:

    python -m pip install -r requirements.txt

Place licensed UTF-8 .txt files under data/text/, then run:

    python -m brainx.train --data-dir data/text --steps 10000 --batch-size 8

By default, training learns a byte-level BPE vocabulary from these files and saves it beside the checkpoint as brainx-small.tokenizer.json. The tokenizer is part of the model artifact: keep it with the checkpoint. To reuse an existing tokenizer for a later run, pass --reuse-tokenizer.

For a quick CPU code check, use a tiny dataset and explicitly select the byte tokenizer:

    python -m brainx.train --data-dir data/text --tokenizer-type byte --steps 3 --batch-size 2 --block-size 64 --d-model 64 --layers 2 --heads 2

Meaningful language capability requires a large, diverse, high-quality corpus and substantial GPU compute. A 1,000-step T4 pilot is only an early experiment, not a capable general-purpose assistant.

## Instruction fine-tuning

After training the base model, prepare licensed prompt/answer pairs in data/instructions/train.jsonl and run:

    python -m brainx.sft --base-checkpoint checkpoints/brainx-small.pt --data data/instructions/train.jsonl

The fine-tuned checkpoint is saved to checkpoints/brainx-instruct.pt. Keep the matching tokenizer sidecar with it.

## Experimental video model

The video model is a separate research experiment. It currently targets only 8-frame, 32x32 RGB clips and requires local prompt/video pairs plus CUDA. It is not a high-quality video generator.

## Important honesty about model quality

Brain-X's architecture and training code are original to this repository, and language-model weights begin from random initialization. The tokenizer vocabulary is learned from the user's licensed corpus. No useful trained Brain-X language or video checkpoint is included yet. The first model is a research-scale starter, not a ChatGPT replacement. High-quality multilingual, reasoning, voice, image, and video capabilities require separate data pipelines, much larger models, substantial compute, evaluation, safety testing, and iteration.

## Infrastructure

- GitHub stores source code.
- Supabase Auth and Postgres store user accounts and private conversation/video-job metadata.
- Cloudflare Workers serves the website and API shell.
- Cloudflare is not used as an external AI model provider in this version.
