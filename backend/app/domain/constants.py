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


class Category(StrEnum):
    """Product category. Only phones today; the field exists so other
    electronics can be added later without a schema change."""

    PHONE = "phone"


class CatalogueSource(StrEnum):
    SEED = "seed"  # defined in code (catalogue_service.PRODUCTS)
    ADMIN = "admin"  # added at runtime through the admin API
    USER_REQUEST = "user_request"  # auto-added after enough users asked for it
    DISCOVERED = "discovered"  # variant (RAM/storage) found on a store page


class RequestStatus(StrEnum):
    """Outcome of one user's "add this phone" request."""

    RECORDED = "recorded"  # counted; waiting for more people to ask
    ALREADY_REQUESTED = "already_requested"  # this user already asked
    ADDED = "added"  # this request reached the threshold: phone added now
    EXISTS = "exists"  # the phone (and size) is already in the catalogue


class ListingMatch(StrEnum):
    """Is this store listing really the catalogue product? Only AUTO_APPROVED
    and APPROVED (and legacy NULL) listings are shown and refreshed."""

    AUTO_APPROVED = "auto_approved"  # confidence score above the threshold
    PENDING_REVIEW = "pending_review"  # doubtful: waits for an admin decision
    APPROVED = "approved"  # an admin confirmed it (sticky)
    REJECTED = "rejected"  # wrong product (sticky: discovery never re-adds it)


class DiscoveryState(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"


class CoverageReason(StrEnum):
    """Why a store has no price row for a variant (shown under the table)."""

    NOT_SUPPORTED = "not_supported"  # no adapter: store blocks automated access
    NOT_SEARCHED = "not_searched"  # discovery has not run for this product yet
    NOT_FOUND = "not_found"  # searched, the store does not list this variant
    IN_REVIEW = "in_review"  # found, waiting for admin approval
    NO_RECENT_PRICE = "no_recent_price"  # listing exists, newest price > 48h old


# Real phone storage sizes (GB). Anything else in a title is treated as noise
# when deciding whether a store sells a variant we do not list yet.
PHONE_STORAGE_SIZES_GB = (16, 32, 64, 128, 256, 512, 1024, 2048)
PHONE_RAM_RANGE_GB = (2, 32)

# Brands users may request. Lower-case lookup key -> display name. Model words
# that imply a brand ("iphone" -> Apple) let "pixel 10" be understood too.
KNOWN_PHONE_BRANDS = {
    "apple": "Apple",
    "samsung": "Samsung",
    "oneplus": "OnePlus",
    "google": "Google",
    "xiaomi": "Xiaomi",
    "redmi": "Redmi",
    "poco": "Poco",
    "realme": "Realme",
    "vivo": "Vivo",
    "iqoo": "iQOO",
    "oppo": "Oppo",
    "motorola": "Motorola",
    "nothing": "Nothing",
    "honor": "Honor",
    "nokia": "Nokia",
    "infinix": "Infinix",
    "tecno": "Tecno",
    "lava": "Lava",
    "asus": "Asus",
    "sony": "Sony",
}
BRAND_FROM_MODEL_WORD = {
    "iphone": "Apple",
    "galaxy": "Samsung",
    "pixel": "Google",
    "moto": "Motorola",
}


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
