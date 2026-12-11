"""Canonical values. NO magic domain strings anywhere else in production code:
statuses, sources, store/brand/model names, conditions and labels are defined
here once and imported. (Parser CSS selectors and human-readable UI/error
copy are inherently localised strings — see ARCHITECTURE.md standards.)

All enums are StrEnum: they serialise to their plain string value in JSON
and compare equal to that string, so DB rows / API payloads stay simple.
"""

from enum import StrEnum


class StoreName(StrEnum):
    AMAZON_IN = "Amazon.in"
    FLIPKART = "Flipkart"
    APPLE_INDIA = "Apple India"
    GIRIAS = "Girias"
    CROMA = "Croma"
    RELIANCE_DIGITAL = "Reliance Digital"
    VIJAY_SALES = "Vijay Sales"
    ONEPLUS_INDIA = "OnePlus India"
    TATA_CLIQ = "Tata CLiQ"
    POORVIKA = "Poorvika"
    SANGEETHA_MOBILES = "Sangeetha Mobiles"
    BAJAJ_ELECTRONICS = "Bajaj Electronics"
    SAMSUNG_INDIA = "Samsung India"


class Brand(StrEnum):
    SAMSUNG = "Samsung"
    APPLE = "Apple"
    ONEPLUS = "OnePlus"


class Model(StrEnum):
    GALAXY_S25 = "Galaxy S25"
    GALAXY_S25_ULTRA = "Galaxy S25 Ultra"
    GALAXY_S25_FE = "Galaxy S25 FE"
    GALAXY_S25_EDGE = "Galaxy S25 Edge"
    GALAXY_S25_PLUS = "Galaxy S25+"
    IPHONE_18_PRO = "iPhone 18 Pro"
    IPHONE_18_PRO_MAX = "iPhone 18 Pro Max"
    ONEPLUS_15 = "OnePlus 15"


class ReadingStatus(StrEnum):
    ACCEPTED = "accepted"
    FLAGGED = "flagged"
    REJECTED = "rejected"
    OUT_OF_STOCK = "out_of_stock"
    UNAVAILABLE = "unavailable"


class CommunityStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DISPUTED = "disputed"
    REJECTED = "rejected"
    EXPIRED = "expired"


class SourceType(StrEnum):
    PUBLIC_API = "public_api"
    HTML = "html"
    BROWSER = "browser"
    COMMUNITY = "community"
    MANUAL_TEST = "manual_test"


class AcquisitionMethod(StrEnum):
    HTML = "html"
    BROWSER = "browser"
    PUBLIC_API = "public_api"
    CONSENSUS_ONLY = "consensus_only"
    GRAPHQL_NEEDS_SPIKE = "graphql_observed_needs_browser_spike"


class Condition(StrEnum):
    NEW = "new"


class ConsensusOutcome(StrEnum):
    OK = "ok"
    DISPUTED = "disputed"
    NO_DATA = "no_data"


class Confidence(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    NONE = "none"


class HealthStatus(StrEnum):
    OK = "ok"


COMMUNITY_LABEL = "Community-reported"
