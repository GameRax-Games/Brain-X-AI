"""Validate the Brain-X Kaggle notebook and the safe manual-only workflow."""
from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "brainx_train_kaggle.ipynb"
WORKFLOW = ROOT / ".github" / "workflows" / "kaggle-training.yml"


def main() -> None:
    notebook = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    assert notebook["nbformat"] == 4
    cells = notebook["cells"]
    code_cells = [cell for cell in cells if cell["cell_type"] == "code"]
    assert code_cells, "Kaggle notebook must contain code cells."

    for number, cell in enumerate(code_cells):
        source = "".join(cell["source"])
        compile(source, f"<kaggle notebook cell {number}>", "exec")

    all_source = "\n".join("".join(cell["source"]) for cell in cells)
    for required in (
        "torch.cuda.is_available()",
        "scripts/prepare_wikitext103.py",
        "brainx.train",
        "source",
        "random_initialization",
        "brainx-small.tokenizer.json",
    ):
        assert required in all_source, f"Notebook is missing required item: {required}"

    workflow = WORKFLOW.read_text(encoding="utf-8")
    assert "workflow_dispatch:" in workflow, "Workflow must be manually triggered."
    assert "\n  push:" not in workflow, "Do not expose the Kaggle secret to push-triggered code."
    assert "\n  pull_request:" not in workflow, "Do not expose the Kaggle secret to PR code."
    assert "secrets.KAGGLE_API_TOKEN" in workflow
    assert "from kagglehub.auth import whoami" in workflow
    assert "inputs.kaggle_username" not in workflow
    assert workflow.count("steps.kaggle-auth.outputs.username") == 4
    assert 'output.write(f"username={username}\\n")' in workflow
    assert "kaggle kernels push" in workflow
    assert "kaggle kernels status" in workflow
    assert "kaggle kernels logs" in workflow
    assert "kaggle kernels output" in workflow
    assert 'echo "$KAGGLE_API_TOKEN"' not in workflow
    assert "printenv" not in workflow

    print(f"Notebook JSON valid: {len(cells)} cells ({len(code_cells)} code cells).")
    print("All notebook code cells compile.")
    print("Manual-only Kaggle workflow and secret-safety checks passed.")


if __name__ == "__main__":
    main()
