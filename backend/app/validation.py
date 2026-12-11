"""Variant matching + price validation (AGENT.md §5 common format, §7 rules).

Pure functions, heavily unit-tested (M1). Flagged readings are stored but
must never be displayed as confirmed lowest prices.
"""
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

# Longest / most-specific first so look-alikes win over the base model:
# "Galaxy S25 Ultra" must not match a plain "Galaxy S25" variant, etc.
MODEL_PATTERNS = [
    ("Samsung", "Galaxy S25 Ultra", r"Galaxy\s*S25\s*Ultra"),
    ("Samsung", "Galaxy S25 FE", r"Galaxy\s*S25\s*FE"),
    ("Samsung", "Galaxy S25 Edge", r"Galaxy\s*S25\s*Edge"),
    ("Samsung", "Galaxy S25+", r"Galaxy\s*S25\s*\+|Galaxy\s*S25\s*Plus"),
    ("Samsung", "Galaxy S25", r"Galaxy\s*S25\b"),
    ("Apple", "iPhone 18 Pro Max", r"iPhone\s*18\s*Pro\s*Max"),
    ("Apple", "iPhone 18 Pro", r"iPhone\s*18\s*Pro\b"),
    ("OnePlus", "OnePlus 15", r"OnePlus\s*15\b"),
]

BAD_CONDITION_WORDS = ("refurbished", "renewed", "open box", "open-box", "pre-owned", "used")


@dataclass
class Extraction:
    """Common extraction format (AGENT.md §5), produced by every retailer parser."""
    title: str
    price: Optional[int] = None
    mrp: Optional[int] = None
    in_stock: Optional[bool] = None
    seller: Optional[str] = None
    condition: str = "new"
    source: str = "html"  # public_api | html | browser | community | manual_test
    product_url: str = ""
    external_product_id: Optional[str] = None
    observed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class ParsedTitle:
    brand: Optional[str] = None
    model: Optional[str] = None
    storage_gb: Optional[int] = None
    ram_gb: Optional[int] = None
    colour: Optional[str] = None


@dataclass
class ValidationResult:
    status: str  # accepted | flagged | rejected | out_of_stock | unavailable
    reasons: list = field(default_factory=list)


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
    # storage: "256GB Storage", "256 GB ROM", "256 GB)" in the variant segment
    m = re.search(r"(\d+)\s*(GB|TB)\s*(?:ROM|Storage)", title, re.I)
    if not m:
        m = re.search(r"(\d+)\s*(GB|TB)\b(?=\s*[,\)])", title, re.I)
    if not m:  # "8GB+256GB" style
        m = re.search(r"\+\s*(\d+)\s*(GB|TB)", title, re.I)
    if m:
        p.storage_gb = _to_gb(m.group(1), m.group(2))
    # colour: first parenthetical segment with no digits, e.g. "(Mint, 12GB RAM, …)"
    m = re.search(r"\(([^,\)]+),", title)
    if m and not re.search(r"\d", m.group(1)) and len(m.group(1).strip()) >= 3:
        p.colour = m.group(1).strip()
    return p


def _norm(s: Optional[str]) -> Optional[str]:
    return re.sub(r"\s+", " ", s.strip().lower()) if s else None


def validate(extraction: Extraction, *, variant_brand: str, variant_model: str,
             variant_storage_gb: int, variant_ram_gb: Optional[int] = None,
             variant_colour: Optional[str] = None,
             reference_price: Optional[int] = None,
             previous_price: Optional[int] = None) -> ValidationResult:
    reasons: list = []
    parsed = parse_title(extraction.title)
    low = extraction.title.lower()

    # --- hard rejects: wrong product / wrong variant / wrong condition ---
    if any(w in low for w in BAD_CONDITION_WORDS) or extraction.condition != "new":
        return ValidationResult("rejected", ["condition is not new"])
    if parsed.model is None:
        return ValidationResult("rejected", ["no known model in title"])
    if parsed.model != variant_model:
        return ValidationResult("rejected", [f"look-alike/wrong model: {parsed.model} != {variant_model}"])
    if parsed.brand != variant_brand:
        return ValidationResult("rejected", [f"brand mismatch: {parsed.brand} != {variant_brand}"])
    if parsed.storage_gb is None:
        return ValidationResult("rejected", ["storage not found in title"])
    if parsed.storage_gb != variant_storage_gb:
        return ValidationResult("rejected", [f"storage mismatch: {parsed.storage_gb} != {variant_storage_gb}"])
    if variant_ram_gb is not None and parsed.ram_gb is not None and parsed.ram_gb != variant_ram_gb:
        return ValidationResult("rejected", [f"RAM mismatch: {parsed.ram_gb} != {variant_ram_gb}"])
    if variant_colour and parsed.colour and _norm(parsed.colour) != _norm(variant_colour):
        return ValidationResult("rejected", [f"colour mismatch: {parsed.colour} != {variant_colour}"])

    # --- unavailable / out of stock (distinct states, AGENT.md §7.10) ---
    if extraction.price is None and extraction.in_stock is False:
        return ValidationResult("out_of_stock", ["in stock = false, no price"])
    if extraction.price is None:
        return ValidationResult("unavailable", ["no price retrieved"])

    # --- flag for review, never display as confirmed ---
    if extraction.price <= 0:
        reasons.append("price <= 0")
    if reference_price:
        if extraction.price < 0.6 * reference_price:
            reasons.append("price >40% below reference")
        elif extraction.price > 1.1 * reference_price:
            reasons.append("price >10% above reference")
    if previous_price and previous_price > 0:
        if abs(extraction.price - previous_price) / previous_price > 0.15:
            reasons.append("price changed >15% from previous accepted observation")
    if not extraction.seller:
        reasons.append("seller not identified")
    if extraction.mrp is not None and extraction.price > extraction.mrp:
        reasons.append("price above MRP")

    if reasons:
        return ValidationResult("flagged", reasons)
    return ValidationResult("accepted", [])
