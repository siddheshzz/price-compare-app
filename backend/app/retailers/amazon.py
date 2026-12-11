"""Back-compat shim -> app.adapters.amazon."""

from ..adapters.amazon import *  # noqa: F401,F403
from ..adapters.amazon import (
    AmazonAdapter,
    fetch_product,
    fetch_search,
    parse_product_html,
    parse_search_cards,
    search_url,
)

__all__ = [
    "AmazonAdapter",
    "parse_search_cards",
    "parse_product_html",
    "fetch_search",
    "fetch_product",
    "search_url",
]
