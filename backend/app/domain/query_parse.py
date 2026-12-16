"""Free-text phone query -> brand, model, RAM, storage. Pure, no I/O.

Used for "request this phone": "pixel 10 12gb 256gb" -> Google / Pixel 10 /
12 GB RAM / 256 GB. Strict on purpose: an unknown brand or a model without a
number (e.g. "best phone") is not a phone we can search stores for.
"""

import re
from dataclasses import dataclass

from .constants import (
    BRAND_FROM_MODEL_WORD,
    KNOWN_PHONE_BRANDS,
    PHONE_STORAGE_SIZES_GB,
    Brand,
)

# Words with a fixed spelling in model names.
_CASING = {"iphone": "iPhone", "oneplus": str(Brand.ONEPLUS), "iqoo": "iQOO", "5g": "5G"}
_NOISE = {"phone", "mobile", "smartphone", "5g", "4g", "latest", "price", "buy"}


@dataclass
class ParsedQuery:
    brand: str | None = None
    model: str | None = None
    ram_gb: int | None = None
    storage_gb: int | None = None

    @property
    def key(self) -> str | None:
        return f"{self.brand}|{self.model}".lower() if self.brand and self.model else None


def _to_gb(value: str, unit: str) -> int:
    return int(value) * (1024 if unit.lower() == "tb" else 1)


def _word(token: str) -> str:
    low = token.lower()
    if low in _CASING:
        return _CASING[low]
    if re.search(r"\d", token):
        return token.upper() if re.fullmatch(r"[a-z]+\d+[a-z]*|\d+[a-z]+", low) else token
    return token[:1].upper() + token[1:].lower()


def parse_product_query(query: str) -> ParsedQuery:
    q = re.sub(r"\s+", " ", (query or "").strip())
    out = ParsedQuery()

    # RAM + storage: "12/256", "12gb+256gb", "12 GB RAM", "256 GB", "1 TB"
    m = re.search(r"\b(\d{1,2})\s*(?:gb)?\s*[/+]\s*(\d{2,4})\s*(gb|tb)?\b", q, re.I)
    if m:
        out.ram_gb = int(m.group(1))
        out.storage_gb = _to_gb(m.group(2), m.group(3) or "gb")
        q = q[: m.start()] + " " + q[m.end() :]
    m = re.search(r"\b(\d{1,2})\s*gb\s*ram\b", q, re.I)
    if m:
        out.ram_gb = int(m.group(1))
        q = q[: m.start()] + " " + q[m.end() :]
    for m in list(re.finditer(r"\b(\d{1,4})\s*(gb|tb)\b", q, re.I)):
        gb = _to_gb(m.group(1), m.group(2))
        # "16gb" on a phone means RAM; storage starts at 32 GB in practice.
        if gb <= 24 and out.ram_gb is None:
            out.ram_gb = gb
        elif gb in PHONE_STORAGE_SIZES_GB and out.storage_gb is None:
            out.storage_gb = gb
    q = re.sub(r"\b\d{1,4}\s*(gb|tb)\b", " ", q, flags=re.I)
    q = re.sub(r"\bram\b|\brom\b|\bstorage\b|[(),|]", " ", q, flags=re.I)

    raw = q.split()
    # Noise words go, except one followed by a number ("Nothing Phone 3").
    tokens = [
        t
        for i, t in enumerate(raw)
        if t.lower() not in _NOISE or (i + 1 < len(raw) and re.fullmatch(r"\(?\d+\)?", raw[i + 1]))
    ]
    # A bare trailing size ("pixel 10 256") is storage, not part of the model,
    # when the model already has its own number.
    if (
        len(tokens) >= 2
        and tokens[-1].isdigit()
        and int(tokens[-1]) in PHONE_STORAGE_SIZES_GB
        and int(tokens[-1]) >= 64
        and any(re.search(r"\d", t) for t in tokens[:-1])
    ):
        out.storage_gb = out.storage_gb or int(tokens[-1])
        tokens = tokens[:-1]
    if not tokens:
        return out
    first = tokens[0].lower()
    if first in KNOWN_PHONE_BRANDS:
        out.brand = KNOWN_PHONE_BRANDS[first]
        tokens = tokens[1:]
    for t in tokens[:1]:
        implied = BRAND_FROM_MODEL_WORD.get(t.lower())
        if implied and out.brand in (None, implied):
            out.brand = implied
    if not tokens or out.brand is None:
        return out
    # "OnePlus 13" -> model "OnePlus 13" (stores title it that way): a model
    # that is only a number needs the brand in front.
    if len(tokens) == 1 and re.search(r"\d", tokens[0]):
        tokens = [out.brand, *tokens]
    model = " ".join(_word(t) for t in tokens)
    if len(model) > 40 or not re.search(r"\d", model) and len(tokens) < 2:
        return out
    out.model = model
    return out
