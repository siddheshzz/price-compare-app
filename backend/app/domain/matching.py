"""Title -> (brand, model, storage, RAM, colour) parsing. Pure functions.

Longest/most-specific model first so look-alikes win over the base model:
the Ultra model must never match a plain base variant, and the Pro Max
must never match the Pro.
"""

import re
from dataclasses import dataclass

from .constants import Brand, Model

MODEL_PATTERNS = [
    (Brand.SAMSUNG, Model.GALAXY_S25_ULTRA, r"Galaxy\s*S25\s*Ultra"),
    (Brand.SAMSUNG, Model.GALAXY_S25_FE, r"Galaxy\s*S25\s*FE"),
    (Brand.SAMSUNG, Model.GALAXY_S25_EDGE, r"Galaxy\s*S25\s*Edge"),
    (Brand.SAMSUNG, Model.GALAXY_S25_PLUS, r"Galaxy\s*S25\s*\+|Galaxy\s*S25\s*Plus"),
    (Brand.SAMSUNG, Model.GALAXY_S25, r"Galaxy\s*S25\b"),
    (Brand.APPLE, Model.IPHONE_18_PRO_MAX, r"iPhone\s*18\s*Pro\s*Max"),
    (Brand.APPLE, Model.IPHONE_18_PRO, r"iPhone\s*18\s*Pro\b"),
    (Brand.ONEPLUS, Model.ONEPLUS_15, r"OnePlus\s*15\b"),
]

BAD_CONDITION_WORDS = (
    "refurbished",
    "renewed",
    "re-newed",
    "open box",
    "open-box",
    "display unit",
    "pre-owned",
    "used",
)

# Accessories must never be recorded as phones (cases/covers/films appear in
# almost every retailer's search results for a phone model query).
ACCESSORY_WORDS = (
    "case",
    "cover",
    "tempered",
    "protector",
    "screen guard",
    "film",
    "charger",
    "cable",
    "pouch",
    "stand",
    "holder",
    "lens",
    "skin",
    "decal",
    "back panel",
    "bumper",
)


@dataclass
class ParsedTitle:
    brand: str | None = None
    model: str | None = None
    storage_gb: int | None = None
    ram_gb: int | None = None
    colour: str | None = None


def _to_gb(value: str, unit: str) -> int:
    n = int(value)
    return n * 1024 if unit.lower() == "tb" else n


def parse_title(title: str) -> ParsedTitle:
    p = ParsedTitle()
    for brand, model, pattern in MODEL_PATTERNS:
        if re.search(pattern, title, re.I):
            p.brand, p.model = brand, model
            break
    m = re.search(r"(\d+)\s*GB\s*RAM", title, re.I)
    if m:
        p.ram_gb = int(m.group(1))
    m = re.search(r"(\d+)\s*(GB|TB)\s*(?:ROM|Storage)", title, re.I)
    if not m:
        m = re.search(r"(\d+)\s*(GB|TB)\b(?=\s*[,\)])", title, re.I)
    if not m:  # "8GB+256GB" style
        m = re.search(r"\+\s*(\d+)\s*(GB|TB)", title, re.I)
    if m:
        p.storage_gb = _to_gb(m.group(1), m.group(2))
    if p.storage_gb is None:
        # Generic "256GB Silver" / "1TB Burgundy" styles (Apple buy page):
        # first >=128GB token that is not a RAM spec.
        for m in re.finditer(r"(\d+)\s*(GB|TB)\b", title):
            if title[m.end() :].lstrip().upper().startswith("RAM"):
                continue
            value = _to_gb(m.group(1), m.group(2))
            if value >= 128:
                p.storage_gb = value
                break
    if p.storage_gb is None:
        # Indian-retail shorthand "(12/256)" = RAM/storage, e.g. Girias titles.
        m = re.search(r"\((\d{1,2})\s*/\s*(\d{2,4})\)", title)
        if m and int(m.group(1)) < int(m.group(2)):
            p.ram_gb = p.ram_gb or int(m.group(1))
            p.storage_gb = int(m.group(2))
    m = re.search(r"\(([^)]+)\)", title)
    if m:
        # "(Mint, 12GB RAM, …)" and "(256GB Storage, Burgundy)" both occur:
        # the colour is the first parenthetical segment without digits.
        for segment in m.group(1).split(","):
            segment = segment.strip()
            if segment and not re.search(r"\d", segment) and len(segment) >= 3:
                p.colour = segment
                break
    return p
