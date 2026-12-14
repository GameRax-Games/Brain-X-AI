"""Brain-X byte-level BPE tokenizer trained only on the supplied text corpus.

The byte-level alphabet provides a lossless UTF-8 fallback for scripts that are
rare or absent in the training corpus. Vocabulary merges are learned from the
user's own licensed text files; no pretrained tokenizer assets are downloaded.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

PAD_TOKEN = "<|pad|>"
BOS_TOKEN = "<|bos|>"
EOS_TOKEN = "<|eos|>"
UNK_TOKEN = "<|unk|>"
SPECIAL_TOKENS = [PAD_TOKEN, BOS_TOKEN, EOS_TOKEN, UNK_TOKEN]


class BrainXBpeTokenizer:
    """A small wrapper around a locally trained byte-level BPE tokenizer."""

    def __init__(self, backend: Tokenizer):
        self.backend = backend
        self.pad_id = self._required_id(PAD_TOKEN)
        self.bos_id = self._required_id(BOS_TOKEN)
        self.eos_id = self._required_id(EOS_TOKEN)
        self.unk_id = self._required_id(UNK_TOKEN)

    def _required_id(self, token: str) -> int:
        token_id = self.backend.token_to_id(token)
        if token_id is None:
            raise ValueError(f"Tokenizer is missing required special token: {token}")
        return int(token_id)

    @property
    def vocab_size(self) -> int:
        return int(self.backend.get_vocab_size(with_added_tokens=True))

    @classmethod
    def train_from_files(
        cls,
        files: Iterable[Path],
        output_path: Path,
        *,
        vocab_size: int = 16000,
        min_frequency: int = 2,
    ) -> "BrainXBpeTokenizer":
        paths = sorted({Path(path) for path in files if Path(path).is_file() and Path(path).stat().st_size > 0})
        if not paths:
            raise ValueError("No non-empty UTF-8 text files were provided to train the tokenizer.")
        if vocab_size < 260:
            raise ValueError("BPE vocab_size must be at least 260 for the byte alphabet and special tokens.")
        if min_frequency < 1:
            raise ValueError("min_frequency must be at least 1.")

        backend = Tokenizer(models.BPE(unk_token=UNK_TOKEN))
        backend.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        backend.decoder = decoders.ByteLevel()
        trainer = trainers.BpeTrainer(
            vocab_size=vocab_size,
            min_frequency=min_frequency,
            special_tokens=SPECIAL_TOKENS,
            initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
            show_progress=True,
        )
        backend.train(files=[str(path) for path in paths], trainer=trainer)

        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        backend.save(str(output_path))
        return cls(backend)

    @classmethod
    def from_file(cls, path: Path) -> "BrainXBpeTokenizer":
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Brain-X BPE tokenizer file not found: {path}")
        return cls(Tokenizer.from_file(str(path)))

    def encode(self, text: str, *, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be str")
        ids = self.backend.encode(text, add_special_tokens=False).ids
        if add_bos:
            ids.insert(0, self.bos_id)
        if add_eos:
            ids.append(self.eos_id)
        return ids

    def decode(self, ids, *, skip_special_tokens: bool = True) -> str:
        return self.backend.decode([int(token) for token in ids], skip_special_tokens=skip_special_tokens)

    def encode_batch(self, texts: list[str], *, max_length: int, add_bos: bool = True):
        if max_length <= 0:
            raise ValueError("max_length must be positive")
        result = []
        for text in texts:
            ids = self.encode(text, add_bos=add_bos, add_eos=True)[:max_length]
            ids += [self.pad_id] * (max_length - len(ids))
            result.append(ids)
        return result
