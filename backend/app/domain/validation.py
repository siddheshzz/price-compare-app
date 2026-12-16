"""Price/variant validation rules (AGENT.md §7). Pure: data in, verdict out.

Flagged readings are stored but must never be displayed as confirmed prices.
"""

import re
from dataclasses import dataclass, field

from .constants import Condition, ReadingStatus
from .extraction import Extraction
from .matching import ACCESSORY_WORDS, BAD_CONDITION_WORDS, ModelPattern, parse_title


@dataclass
class ValidationResult:
    status: str  # accepted | flagged | rejected | out_of_stock | unavailable
    reasons: list = field(default_factory=list)


def _norm(s: str | None) -> str | None:
    return re.sub(r"\s+", " ", s.strip().lower()) if s else None


def validate(
    extraction: Extraction,
    *,
    variant_brand: str,
    variant_model: str,
    variant_storage_gb: int,
    variant_ram_gb: int | None = None,
    variant_colour: str | None = None,
    reference_price: int | None = None,
    previous_price: int | None = None,
    patterns: list[ModelPattern] | None = None,
) -> ValidationResult:
    reasons: list = []
    parsed = parse_title(extraction.title, patterns)
    low = extraction.title.lower()

    if re.search(r"\b(" + "|".join(ACCESSORY_WORDS) + r")\b", low):
        return ValidationResult(ReadingStatus.REJECTED, ["accessory, not a phone"])
    if any(w in low for w in BAD_CONDITION_WORDS) or extraction.condition != Condition.NEW:
        return ValidationResult(ReadingStatus.REJECTED, ["condition is not new"])
    if parsed.model is None:
        return ValidationResult(ReadingStatus.REJECTED, ["no known model in title"])
    if parsed.model != variant_model:
        return ValidationResult(
            ReadingStatus.REJECTED, [f"look-alike/wrong model: {parsed.model} != {variant_model}"]
        )
    if parsed.brand != variant_brand:
        return ValidationResult(
            ReadingStatus.REJECTED, [f"brand mismatch: {parsed.brand} != {variant_brand}"]
        )
    if parsed.storage_gb is None:
        return ValidationResult(ReadingStatus.REJECTED, ["storage not found in title"])
    if parsed.storage_gb != variant_storage_gb:
        return ValidationResult(
            ReadingStatus.REJECTED,
            [f"storage mismatch: {parsed.storage_gb} != {variant_storage_gb}"],
        )
    if variant_ram_gb is not None and parsed.ram_gb is not None and parsed.ram_gb != variant_ram_gb:
        return ValidationResult(
            ReadingStatus.REJECTED, [f"RAM mismatch: {parsed.ram_gb} != {variant_ram_gb}"]
        )
    if variant_colour and parsed.colour and _norm(parsed.colour) != _norm(variant_colour):
        return ValidationResult(
            ReadingStatus.REJECTED, [f"colour mismatch: {parsed.colour} != {variant_colour}"]
        )

    if extraction.price is None and extraction.in_stock is False:
        return ValidationResult(ReadingStatus.OUT_OF_STOCK, ["in stock = false, no price"])
    if extraction.price is None:
        return ValidationResult(ReadingStatus.UNAVAILABLE, ["no price retrieved"])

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
        return ValidationResult(ReadingStatus.FLAGGED, reasons)
    return ValidationResult(ReadingStatus.ACCEPTED, [])
