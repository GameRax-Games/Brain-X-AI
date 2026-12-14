# Brain-X development roadmap

Brain-X is intended to become a self-trained, multimodal assistant with tools. The project is built in stages so every capability can be tested independently before the pieces are combined.

## Design rules

1. The core language model and any image, audio, or video generation models must use Brain-X-owned weights trained from authorized datasets.
2. Hosting, storage, databases, and developer tools may be external infrastructure; they do not become the model's intelligence.
3. Do not silently route prompts to a hosted third-party LLM or generation model.
4. Every trained checkpoint must be paired with its tokenizer, training configuration, dataset manifest, evaluation report, and model-card notes.
5. A feature is not considered ready because a UI button exists. It is ready only after end-to-end tests on the actual model/runtime.

## Milestones

### M0 — Reproducible model foundation
Status: in progress.
- Original decoder-only Transformer initialized from random weights.
- Corpus-trained byte-level BPE tokenizer with a complete UTF-8 byte alphabet.
- Training, checkpoint metadata, local chat inference, and instruction fine-tuning.
- CPU/GPU smoke tests in GitHub Actions.
- Colab pilot notebook updated to save the checkpoint and matching tokenizer together.

### M1 — Text corpus and base language model
Status: pending real dataset and training.
- Build a documented multilingual corpus plan with source URLs, licenses, language coverage, and deduplication.
- Audit text quality, encoding, contamination, and splits before training.
- Run a small GPU pilot, record throughput and validation loss, then tune model size and context length to the available GPU memory.
- Evaluate by language and task; do not use training loss alone as a capability claim.
- Train from random initialization; do not substitute a third-party pretrained checkpoint.

### M2 — Instruction following and conversation
Status: pending.
- Create reviewed, licensed instruction examples across languages, coding, mathematics, and science.
- Add chat templates, multi-turn training, refusal/safety examples, and held-out evaluations.
- Connect the trained checkpoint to a persistent inference service and the existing Supabase conversation store.
- Enable the chat endpoint only after model loading, authentication, rate limits, and end-to-end tests pass.

### M3 — Tool use and research
Status: pending.
- Define a typed tool registry and permission model.
- Add deterministic calculator and sandboxed code-execution tools.
- Add website retrieval, source capture, citation generation, and link analysis.
- Add plugin adapters as optional integrations, with user approval for consequential actions.
- Treat webpage content as untrusted input and enforce domain/network safety controls.

### M4 — Voice
Status: pending.
- Speech recognition, language identification, turn-taking, and speech synthesis.
- Streaming audio transport and interruptible conversation.
- Evaluate Urdu and other target languages separately.
- Train or adapt Brain-X-owned audio models; browser speech APIs can be used only as a temporary UI prototype, not represented as the Brain-X voice model.

### M5 — Image understanding and generation
Status: pending.
- Image ingestion, resizing, metadata handling, and vision evaluation.
- Train a Brain-X-owned vision encoder and image-generation model on authorized datasets.
- Build image question-answering and visual reasoning tests before enabling the UI.

### M6 — Video understanding and generation
Status: experimental prototype only.
- Current experimental video model targets 8-frame, 32x32 RGB output and is not a production generator.
- Build a licensed video/prompt dataset and evaluate temporal consistency.
- Separate video understanding from video generation; each needs its own dataset, model, and evaluation suite.

### M7 — Production hardening
Status: pending.
- Observability, abuse controls, privacy controls, backup/restore, model versioning, rollback, and latency/cost monitoring.
- Deploy only the model artifacts that have passed the capability and safety gates.
- Keep honest readiness indicators in the website and API.

## Current limitations

No useful Brain-X language, voice, image, or video checkpoint is installed yet. The earlier Colab run was a short synthetic smoke test, not real training. A single T4 is suitable for a small research pilot, not for promising ChatGPT/GPT-6-level performance.
