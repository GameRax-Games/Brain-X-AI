import subprocess
import sys

import torch


def test_bpe_training_pipeline_saves_matching_tokenizer_and_checkpoint(tmp_path):
    data_dir = tmp_path / "text"
    data_dir.mkdir()
    corpus = (
        "English language sample. اردو زبان کا نمونہ. العربية. 中文. "
        "हिन्दी भाषा. Español. Français. 日本語. 한국어.\\n"
    )
    (data_dir / "sample.txt").write_text(corpus * 1800, encoding="utf-8")

    checkpoint = tmp_path / "brainx-test.pt"
    command = [
        sys.executable,
        "-m",
        "brainx.train",
        "--data-dir", str(data_dir),
        "--out", str(checkpoint),
        "--steps", "2",
        "--batch-size", "2",
        "--block-size", "32",
        "--d-model", "32",
        "--layers", "1",
        "--heads", "2",
        "--tokenizer-type", "bpe",
        "--tokenizer-vocab-size", "512",
        "--tokenizer-min-frequency", "1",
        "--eval-every", "2",
    ]
    subprocess.run(command, check=True, capture_output=True, text=True)

    tokenizer_path = tmp_path / "brainx-test.tokenizer.json"
    assert checkpoint.is_file()
    assert tokenizer_path.is_file()

    saved = torch.load(checkpoint, map_location="cpu", weights_only=True)
    assert saved["tokenizer_type"] == "bpe"
    assert saved["tokenizer_file"] == tokenizer_path.name
    assert saved["config"]["vocab_size"] >= 260
    assert saved["config"]["eos_token_id"] >= 0
    assert saved["step"] == 2
    assert "optimizer" in saved
    assert "scaler" in saved

    resume_command = [
        sys.executable,
        "-m",
        "brainx.train",
        "--data-dir", str(data_dir),
        "--out", str(checkpoint),
        "--resume-from", str(checkpoint),
        "--reuse-tokenizer",
        "--steps", "1",
        "--batch-size", "2",
        "--block-size", "32",
        "--d-model", "32",
        "--layers", "1",
        "--heads", "2",
        "--eval-every", "1",
    ]
    subprocess.run(resume_command, check=True, capture_output=True, text=True)

    resumed = torch.load(checkpoint, map_location="cpu", weights_only=True)
    assert resumed["step"] == 3
    assert resumed["tokenizer_type"] == "bpe"
    assert resumed["tokenizer_file"] == tokenizer_path.name
    assert "optimizer" in resumed
