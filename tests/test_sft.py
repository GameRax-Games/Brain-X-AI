import json

from brainx.sft import load_pairs


def test_sft_masks_prompt_and_keeps_answer_targets(tmp_path):
    path = tmp_path / "train.jsonl"
    rows = [
        {"prompt": f"Question number {i}?", "answer": f"Answer number {i}."}
        for i in range(110)
    ]
    path.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")

    inputs, labels = load_pairs(path, block_size=128)
    assert inputs.shape == (110, 128)
    assert labels.shape == (110, 128)
    assert (labels == -100).any()
    assert (labels != -100).any()
