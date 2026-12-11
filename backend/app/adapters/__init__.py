from .amazon import AmazonAdapter
from .flipkart import FlipkartAdapter
from .registry import build_registry

__all__ = ["AmazonAdapter", "FlipkartAdapter", "build_registry"]
