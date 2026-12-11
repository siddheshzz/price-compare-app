"""Back-compat shim -> app.adapters.flipkart."""

from ..adapters.flipkart import *  # noqa: F401,F403
from ..adapters.flipkart import (
    FlipkartAdapter,
    fetch_product,
    fetch_search,
    parse_product_html,
    parse_search_cards,
    search_url,
)

__all__ = [
    "FlipkartAdapter",
    "parse_search_cards",
    "parse_product_html",
    "fetch_search",
    "fetch_product",
    "search_url",
]
