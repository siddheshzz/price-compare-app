from .amazon import AmazonAdapter
from .apple import AppleAdapter
from .bajaj import BajajAdapter
from .flipkart import FlipkartAdapter
from .girias import GiriasAdapter
from .oneplus import OnePlusAdapter
from .poorvika import PoorvikaAdapter
from .registry import build_registry
from .samsung import SamsungAdapter
from .sangeetha import SangeethaAdapter
from .tatacliq import TataCliqAdapter
from .vijaysales import VijaySalesAdapter

__all__ = [
    "AmazonAdapter",
    "FlipkartAdapter",
    "AppleAdapter",
    "GiriasAdapter",
    "VijaySalesAdapter",
    "OnePlusAdapter",
    "SangeethaAdapter",
    "PoorvikaAdapter",
    "TataCliqAdapter",
    "BajajAdapter",
    "SamsungAdapter",
    "build_registry",
]
