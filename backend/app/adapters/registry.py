"""Adapter registry: store name -> RetailerAdapter instance.

This is the ONLY place that maps store names to concrete retailer classes.
Application services receive `dict[str, RetailerAdapter]` and stay retailer-
agnostic. Adding a retailer: new adapter class + one line here (+ store seed).
"""

from ..config import Settings
from ..ports.retailers import RetailerAdapter
from .amazon import AmazonAdapter
from .apple import AppleAdapter
from .flipkart import FlipkartAdapter
from .girias import GiriasAdapter
from .http import HttpFetcher


def build_registry(settings: Settings) -> dict[str, RetailerAdapter]:
    http = HttpFetcher(settings)
    adapters = [AmazonAdapter(http), FlipkartAdapter(http), AppleAdapter(http), GiriasAdapter(http)]
    return {a.store_name: a for a in adapters}
