# Brain-X training on Hugging Face

This replaces the interactive Colab notebook workflow with a cloud-job workflow. The Brain-X Transformer and BPE tokenizer remain original project code: the model starts with random weights and the tokenizer is trained on the selected corpus. Hugging Face is used for data hosting and optional compute, not as a pretrained model provider.

## English starter corpus

The recommended first English research corpus is:

- Dataset: [Salesforce/wikitext](https://huggingface.co/datasets/Salesforce/wikitext)
- Configuration: `wikitext-103-raw-v1`
- Split: `train`
- Dataset card reports more than 100 million tokens and about 1.8 million training rows.
- The dataset card describes the collection as Wikipedia Good and Featured articles and lists CC BY-SA / GFDL metadata. Keep the source attribution and review the dataset card's exact license terms before redistributing any derived model or dataset.

Prepare the corpus:

```bash
python -m pip install -r requirements.txt
python -m pip install "datasets>=3.3"
python scripts/prepare_wikitext103.py
```

For a small download-pipeline check only:

```bash
python scripts/prepare_wikitext103.py --max-rows 1000
```

The normal command streams the full training split to `data/text/wikitext-103-train.txt`. It downloads text only, not model weights. The existing Brain-X BPE tokenizer is learned from this text, and the Transformer is initialized randomly.

A starter training configuration is:

```bash
python -m brainx.train \
  --data-dir data/text \
  --out checkpoints/brainx-small.pt \
  --steps 10000 \
  --batch-size 8 \
  --block-size 512 \
  --d-model 512 \
  --layers 8 \
  --heads 8
```

This is an initial research experiment, not a promise of fluent English. WikiText-103 is useful for validating the full training pipeline, but it is not broad enough by itself for a capable general-purpose assistant.

## Hugging Face compute options

Hugging Face has separate products for storage, demos, and batch compute:

- **Hub repositories** store datasets, checkpoints, and model cards. A Hub repository alone does not provide a training GPU.
- **ZeroGPU Spaces** provide shared GPU access for compatible Gradio Spaces. Free personal accounts currently have a small daily quota (5 minutes), so this is suitable for testing, not sustained language-model training.
- **Hugging Face Jobs** run batch training on selected remote CPU/GPU hardware. Jobs are pay-as-you-go and require a positive compute-credit balance.

No paid Hugging Face Job has been submitted by this repository change. Do not enable paid hardware or add credits without the account owner's and a parent/guardian's review. Keep Hugging Face tokens in a private secret store; never commit them to GitHub or paste them into chat.

Official references:
- [Spaces ZeroGPU](https://huggingface.co/docs/hub/spaces-zerogpu)
- [Jobs overview](https://huggingface.co/docs/hub/jobs-overview)
- [Jobs pricing and billing](https://huggingface.co/docs/hub/jobs-pricing)

## Checkpoint continuity

The training script already saves model weights, optimizer state, scaler state, step number, RNG state, and its matching tokenizer sidecar. Any remote training runner must upload both the `.pt` checkpoint and the `.tokenizer.json` file together, then resume from that pair on the next run. A checkpoint without the matching BPE tokenizer must not be treated as a complete release.

## Current limitations

- The current repository does not yet contain a trained Brain-X language checkpoint.
- The existing Colab notebook is no longer the preferred training interface.
- A Hugging Face account and authentication are required to create Jobs or publish checkpoints. Paid Jobs are not started automatically.
- This initial English corpus is only a pipeline and research milestone. Further appropriately licensed English data, evaluation, safety testing, and multiple training rounds are required.
