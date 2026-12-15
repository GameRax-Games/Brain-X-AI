# Brain-X Kaggle training through GitHub Actions

This is a browser-only workflow: GitHub Actions installs the official Kaggle CLI on a temporary hosted runner, then submits the private notebook to Kaggle. No PC software installation is needed.

## One-time parent/guardian setup

The Kaggle account holder should create a Kaggle API token from:

https://www.kaggle.com/settings/api

The current official Kaggle CLI accepts this token through the `KAGGLE_API_TOKEN` environment variable. Do **not** put the token in a repository file, notebook, issue, commit, chat message, or screenshot.

Add the token as a GitHub Actions repository secret:

1. Open the Brain-X repository on GitHub.
2. Select **Settings → Secrets and variables → Actions**.
3. Select **New repository secret**.
4. Set the name to exactly `KAGGLE_API_TOKEN`.
5. Paste the token in the Value field and save.

A repository Actions secret is encrypted and is exposed to workflow steps only when explicitly referenced. GitHub's security docs explain the handling and limitations: https://docs.github.com/en/actions/security-guides/using-secrets-in-github-actions

The repository is public, so the workflow is deliberately restricted to manual `workflow_dispatch` runs on the default branch. It does not run on pushes or pull requests. Do not add other triggers that expose the secret to untrusted code.

## Run or inspect the notebook

1. Open the repository's **Actions** tab.
2. Select **Brain-X Kaggle GPU training**.
3. Select **Run workflow** and branch `main`.
4. Choose one operation:
   - `run`: submit/update the private Kaggle notebook and start a T4 run.
   - `status`: check the latest run status.
   - `logs`: read the latest run logs.
   - `outputs`: download the output files as a GitHub Actions artifact.
5. Enter the Kaggle account username (not the email address). It is the part of the Kaggle profile URL after `kaggle.com/`.
6. Keep the default notebook slug `brainx-english-training`. The workflow validates the API token by making an authenticated `kaggle kernels list --mine` request, then uses the supplied username in the private notebook ID.

No token is entered into the workflow form. The workflow reads the encrypted `KAGGLE_API_TOKEN` secret without printing it. The username is a normal workflow input; it is not a secret.

## What the Kaggle notebook does

- Verifies that Kaggle assigned a CUDA GPU; it stops rather than silently training on CPU.
- Clones the public Brain-X repository.
- Installs only `tokenizers` and `datasets`, preserving Kaggle's installed PyTorch/CUDA build.
- Streams the English WikiText-103 raw training split into the notebook's working storage.
- Trains Brain-X's own BPE tokenizer and randomly initialized Transformer.
- Saves the `.pt` checkpoint and matching `.tokenizer.json` sidecar in Kaggle's output directory.

The initial configuration is a modest research run. A successful pipeline run is not proof of English fluency or general assistant capability. Review actual runtime, quota, loss, and outputs before increasing training steps.

## Cost and safety

- The workflow requests Kaggle's free T4 accelerator; Kaggle may reject the run if the account's GPU quota is exhausted or the accelerator is unavailable.
- GitHub Actions only performs the short upload/status/log/output operation; the training itself runs on Kaggle.
- No paid GPU provider is used.
- Keep the Kaggle notebook private by default.
- Never expose the token in logs, notebooks, commits, or messages. If a token is accidentally exposed, revoke it in Kaggle and create a replacement.
- The account holder must review and authorize Kaggle use and any account eligibility requirements.
