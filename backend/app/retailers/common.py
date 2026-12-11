"""Back-compat shim -> app.adapters.http / app.ports.retailers."""

from ..adapters.http import HttpFetcher, fetch_html, parse_inr
from ..ports.retailers import RetailerBlocked

__all__ = ["HttpFetcher", "fetch_html", "parse_inr", "RetailerBlocked"]
