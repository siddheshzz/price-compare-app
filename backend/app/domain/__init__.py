"""Pure domain layer: no FastAPI, SQLAlchemy, httpx or BeautifulSoup imports."""
from .consensus import compute_consensus
from .extraction import Extraction
from .matching import ParsedTitle, parse_title
from .validation import ValidationResult, validate

__all__ = ["Extraction", "ParsedTitle", "parse_title", "ValidationResult", "validate", "compute_consensus"]
