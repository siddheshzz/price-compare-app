"""Back-compat shim. Canonical code lives in app.domain (pure layer):
extraction format, title matching, and validation rules."""

from .domain.extraction import Extraction
from .domain.matching import ParsedTitle, parse_title
from .domain.validation import ValidationResult, validate

__all__ = ["Extraction", "ParsedTitle", "parse_title", "ValidationResult", "validate"]
