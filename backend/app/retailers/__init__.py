"""Back-compat shim: concrete retailer code now lives in app.adapters."""

from ..adapters.amazon import AmazonAdapter
from ..adapters.flipkart import FlipkartAdapter

__all__ = ["AmazonAdapter", "FlipkartAdapter"]
