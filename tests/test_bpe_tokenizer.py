from brainx.bpe_tokenizer import BrainXBpeTokenizer


def test_bpe_tokenizer_round_trip_multilingual_text(tmp_path):
    corpus = tmp_path / "corpus.txt"
    tokenizer_file = tmp_path / "brainx.tokenizer.json"
    corpus.write_text(
        ("English text. اردو زبان. العربية. 中文. हिन्दी. Español. 😀\\n") * 120,
        encoding="utf-8",
    )

    tokenizer = BrainXBpeTokenizer.train_from_files(
        [corpus], tokenizer_file, vocab_size=512, min_frequency=1
    )
    sample = "Brain-X multilingual test: السلام علیکم — 你好 — नमस्ते 😀"
    ids = tokenizer.encode(sample, add_bos=True, add_eos=True)

    assert ids[0] == tokenizer.bos_id
    assert ids[-1] == tokenizer.eos_id
    assert tokenizer.decode(ids) == sample
    assert tokenizer.vocab_size >= 260

    loaded = BrainXBpeTokenizer.from_file(tokenizer_file)
    assert loaded.decode(loaded.encode(sample)) == sample


def test_bpe_tokenizer_rejects_too_small_vocab(tmp_path):
    corpus = tmp_path / "corpus.txt"
    corpus.write_text("A small sample corpus " * 20, encoding="utf-8")
    try:
        BrainXBpeTokenizer.train_from_files([corpus], tmp_path / "too-small.json", vocab_size=100)
    except ValueError as exc:
        assert "at least 260" in str(exc)
    else:
        raise AssertionError("Expected a too-small vocabulary to be rejected.")
