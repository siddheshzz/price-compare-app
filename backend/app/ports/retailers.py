"""Ports: the interface every retailer adapter must implement.

Application services depend on this Protocol only — never on a concrete
retailer module. Adding a retailer = new adapter class + one registry
entry; no service/router changes.
"""

from typing import Protocol

from ..domain.extraction import Extraction


class RetailerBlocked(RuntimeError):
    """Retailer denied access (403/captcha/robot-wall). Callers stop; never bypass."""


class RetailerAdapter(Protocol):
    store_name: str

    def search(self, query: str) -> list[Extraction]:
        """Discover candidate listings for a free-text query (price may be None)."""
        ...

    def fetch_product(self, url: str) -> Extraction:
        """Fetch + parse one product page into the common Extraction format."""
        ...
