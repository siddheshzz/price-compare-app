from .amazon import AmazonAdapter
from .apple import AppleAdapter
from .flipkart import FlipkartAdapter
from .girias import GiriasAdapter
from .registry import build_registry

__all__ = ["AmazonAdapter", "FlipkartAdapter", "AppleAdapter", "GiriasAdapter", "build_registry"]
