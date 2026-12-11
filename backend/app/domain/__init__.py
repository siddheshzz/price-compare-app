"""Pure domain layer: no FastAPI, SQLAlchemy, httpx or BeautifulSoup imports."""

from .consensus import compute_consensus
from .constants import (
    COMMUNITY_LABEL,
    AcquisitionMethod,
    Brand,
    CommunityStatus,
    Condition,
    Confidence,
    ConsensusOutcome,
    Model,
    ReadingStatus,
    SourceType,
    StoreName,
)
from .extraction import Extraction
from .matching import ParsedTitle, parse_title
from .validation import ValidationResult, validate

__all__ = [
    "Extraction",
    "ParsedTitle",
    "parse_title",
    "ValidationResult",
    "validate",
    "compute_consensus",
    "StoreName",
    "Brand",
    "Model",
    "ReadingStatus",
    "CommunityStatus",
    "SourceType",
    "AcquisitionMethod",
    "Condition",
    "ConsensusOutcome",
    "Confidence",
    "COMMUNITY_LABEL",
]
