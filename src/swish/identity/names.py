"""Name normalisation for identity matching. Normalised names are a matching *aid*;
they are never a join key on their own (docs/04-ingestion-strategy.md §4.4)."""

from __future__ import annotations

import re
import unicodedata

# Letters that Unicode NFKD does not decompose into ASCII + combining marks.
_SPECIAL = str.maketrans(
    {
        "đ": "d",
        "Đ": "d",
        "ø": "o",
        "Ø": "o",
        "ł": "l",
        "Ł": "l",
        "ß": "ss",
        "æ": "ae",
        "Æ": "ae",
        "œ": "oe",
        "Œ": "oe",
        "ı": "i",
        "þ": "th",
    }
)
_SUFFIXES = {"jr", "sr", "ii", "iii", "iv", "v"}


def normalize_name(name: str) -> str:
    text = name.translate(_SPECIAL)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = text.lower()
    text = re.sub(r"[’'`.]", "", text)  # O'Neal -> oneal, J.J. -> jj
    text = re.sub(r"[^a-z0-9]+", " ", text)  # hyphens and other separators -> space
    tokens = [t for t in text.split() if t]
    while len(tokens) > 1 and tokens[-1] in _SUFFIXES:
        tokens.pop()
    return " ".join(tokens)
