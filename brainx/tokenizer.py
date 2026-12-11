"""A self-contained UTF-8 byte tokenizer.

No downloaded vocabulary, merges, embeddings, or pretrained assets are used.
Every UTF-8 byte maps directly to one token, plus three special IDs.
"""
from __future__ import annotations

PAD_ID = 256
BOS_ID = 257
EOS_ID = 258
VOCAB_SIZE = 259


class ByteTokenizer:
    vocab_size = VOCAB_SIZE
    pad_id = PAD_ID
    bos_id = BOS_ID
    eos_id = EOS_ID

    def encode(self, text: str, *, add_bos: bool = False, add_eos: bool = False) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be str")
        ids = list(text.encode("utf-8", errors="replace"))
        if add_bos:
            ids.insert(0, BOS_ID)
        if add_eos:
            ids.append(EOS_ID)
        return ids

    def decode(self, ids, *, skip_special_tokens: bool = True) -> str:
        raw = bytearray()
        for token in ids:
            token = int(token)
            if 0 <= token <= 255:
                raw.append(token)
            elif not skip_special_tokens:
                raw.extend(f"<|{token}|>".encode("ascii"))
        return raw.decode("utf-8", errors="replace")

    def encode_batch(self, texts: list[str], *, max_length: int, add_bos: bool = True):
        result = []
        for text in texts:
            ids = self.encode(text, add_bos=add_bos, add_eos=True)[:max_length]
            ids += [PAD_ID] * (max_length - len(ids))
            result.append(ids)
        return result
