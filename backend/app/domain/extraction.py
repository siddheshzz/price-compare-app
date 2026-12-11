"""The common extraction format every retailer adapter must produce (AGENT.md §5)."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


@dataclass
class Extraction:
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
