# Text training data

Place UTF-8 .txt files in this folder (subfolders are allowed). The default Brain-X training path learns a byte-level BPE vocabulary from these local files, then trains the language model from random initialization.

Use only text that you wrote, that is public domain, or that you have a licence or explicit permission to use for model training. Check each dataset's actual terms; public visibility alone does not grant training rights. Do not add private conversations, personal information, or copyrighted books/articles without permission.

The tokenizer starts from a complete byte alphabet, so UTF-8 text from Urdu, Roman Urdu, Arabic, Chinese, Hindi and other scripts can be encoded even when a script is rare in the corpus. BPE merges are learned only from the supplied corpus. This improves token efficiency compared with one token per UTF-8 byte, but language ability still depends on corpus quality, size, balance, and model training.

The trainer's 4,096-token minimum is only a smoke-test guard. Useful language modelling requires a much larger and varied corpus (millions to billions of tokens, depending on the target capability).
