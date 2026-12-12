"""The common extraction format every retailer adapter must produce (AGENT.md §5)."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from .constants import Condition, SourceType


@dataclass
class Extraction:
    title: str
    price: int | None = None
    mrp: int | None = None
    in_stock: bool | None = None
    seller: str | None = None
    colour: str | None = None  # explicit when the source data carries it
    condition: str = Condition.NEW
    source: str = SourceType.HTML
    product_url: str = ""
    external_product_id: str | None = None
    observed_at: datetime = field(default_factory=lambda: datetime.now(UTC))
