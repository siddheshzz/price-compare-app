"""Title -> (brand, model, storage, RAM, colour) parsing. Pure functions.

Longest/most-specific model first so look-alikes win over the base model:
the Ultra model must never match a plain base variant, and the Pro Max
must never match the Pro.

Models come from two places:
- MODEL_PATTERNS below: the seeded phones plus their known look-alikes
  (S25 FE/Edge/+), so look-alikes are named precisely in rejection reasons;
- the live catalogue: `build_patterns(products)` turns any (brand, model)
  added at runtime into a pattern, so new products need no code change.

A generic look-alike guard covers models nobody listed: if a title continues
the matched model with a variant word ("Pro", "Max", "Ultra", "+", "FE"…),
it is a different phone and is reported as such (e.g. "Pixel 10 Pro" never
matches catalogue model "Pixel 10").
"""

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache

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


# Words that, directly after a model name, mean "a different model of the
# same family". "5G", colours and specs are deliberately NOT in this list.
VARIANT_SUFFIXES = (
    "pro max",
    "pro",
    "max",
    "ultra",
    "plus",
    "+",
    "fe",
    "edge",
    "lite",
    "mini",
    "neo",
    "prime",
    "fold",
    "flip",
    "air",
    "slim",
)
_SUFFIX_RE = re.compile(
    r"^[\s\-]*("
    + "|".join(re.escape(x).replace(r"\ ", r"\s*") for x in VARIANT_SUFFIXES)
    + r")(?![A-Za-z0-9])",
    re.I,
)


@dataclass(frozen=True)
class ModelPattern:
    brand: str
    model: str
    regex: re.Pattern


def model_regex(model: str) -> str:
    """Model name -> tolerant regex: case-insensitive, optional space or hyphen
    between letter/digit groups (Galaxy S25 = GALAXY S 25 = galaxy-s25), and
    no letter/digit directly before or after (so S250 or S25R never match)."""
    tokens = re.findall(r"[A-Za-z]+|\d+|\+", model)
    body = r"[\s\-]*".join(r"\+" if t == "+" else re.escape(t) for t in tokens)
    return rf"(?<![A-Za-z0-9]){body}(?![A-Za-z0-9])"


def _specificity(model: str) -> tuple[int, int]:
    return (len(re.findall(r"[A-Za-z]+|\d+|\+", model)), len(model))


def build_patterns(products: Iterable[tuple[str, str]]) -> list[ModelPattern]:
    """Catalogue (brand, model) pairs + the known seed/look-alike patterns,
    most specific first. Catalogue entries win over a duplicate seed entry."""
    seen: dict[str, ModelPattern] = {}
    for brand, model in products:
        if brand and model and model.lower() not in seen:
            seen[model.lower()] = ModelPattern(brand, model, re.compile(model_regex(model), re.I))
    for brand, model, pattern in MODEL_PATTERNS:
        if model.lower() not in seen:
            seen[model.lower()] = ModelPattern(brand, model, re.compile(pattern, re.I))
    return sorted(seen.values(), key=lambda p: _specificity(p.model), reverse=True)


DEFAULT_PATTERNS: list[ModelPattern] = build_patterns([])


@lru_cache(maxsize=256)
def _brand_regex(brand: str) -> re.Pattern:
    return re.compile(model_regex(brand), re.I)


def _mentioned_brands(title: str, brands: Iterable[str]) -> set[str]:
    return {b for b in brands if b and _brand_regex(b).search(title)}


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


def parse_title(title: str, patterns: Sequence[ModelPattern] | None = None) -> ParsedTitle:
    p = ParsedTitle()
    patterns = DEFAULT_PATTERNS if patterns is None else patterns
    for pat in patterns:
        m = pat.regex.search(title)
        if not m:
            continue
        p.brand, p.model = pat.brand, pat.model
        suffix = _SUFFIX_RE.match(title[m.end() :])
        if suffix:
            # e.g. catalogue has only "Pixel 10" and the title says "Pixel 10
            # Pro": a different phone. Name it so validation rejects it.
            word = re.sub(r"\s+", " ", suffix.group(1)).title()
            p.model = f"{pat.model} {word}"
        # Another catalogue brand named instead of ours -> brand mismatch.
        others = _mentioned_brands(title, {x.brand for x in patterns}) - {pat.brand}
        if others and pat.brand not in _mentioned_brands(title, {pat.brand}):
            p.brand = sorted(others)[0]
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
