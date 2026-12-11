"""Adapter registry: store name -> RetailerAdapter instance.

This is the ONLY place that maps store names to concrete retailer classes.
Application services receive `dict[str, RetailerAdapter]` and stay retailer-
agnostic. Adding a retailer: new adapter class + one line here (+ store seed).
"""

from ..config import Settings
from ..ports.retailers import RetailerAdapter
from .amazon import AmazonAdapter
from .apple import AppleAdapter
from .bajaj import BajajAdapter
from .browser import BrowserFetcher
from .flipkart import FlipkartAdapter
from .girias import GiriasAdapter
from .http import HttpFetcher
from .oneplus import OnePlusAdapter
from .poorvika import PoorvikaAdapter
from .samsung import SamsungAdapter
from .sangeetha import SangeethaAdapter
from .tatacliq import TataCliqAdapter
from .vijaysales import VijaySalesAdapter


def build_registry(settings: Settings) -> dict[str, RetailerAdapter]:
    http = HttpFetcher(settings)
    adapters = [
        AmazonAdapter(http),
        FlipkartAdapter(http),
        AppleAdapter(http),
        GiriasAdapter(http),
        VijaySalesAdapter(http),
        OnePlusAdapter(http),
        SangeethaAdapter(http),
        PoorvikaAdapter(http),
        TataCliqAdapter(http),
        BajajAdapter(http),
        SamsungAdapter(BrowserFetcher(settings)),
    ]
    return {a.store_name: a for a in adapters}
