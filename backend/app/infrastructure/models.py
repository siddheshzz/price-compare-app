from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import declarative_base, relationship

from ..domain.constants import CommunityStatus

Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(UTC)


class Product(Base):
    __tablename__ = "products"
    id = Column(Integer, primary_key=True)
    brand = Column(String, nullable=False)
    model = Column(String, nullable=False)
    # values: domain.constants.Category (NULL = phone, for pre-existing rows)
    category = Column(String, nullable=True)
    # values: domain.constants.CatalogueSource (NULL = seed)
    source = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=True)
    # values: domain.constants.DiscoveryState; NULL = never searched
    discovery_state = Column(String, nullable=True)
    discovery_note = Column(String, nullable=True)
    discovery_updated_at = Column(DateTime(timezone=True), nullable=True)
    variants = relationship("Variant", back_populates="product")


class Variant(Base):
    __tablename__ = "variants"
    id = Column(Integer, primary_key=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    ram_gb = Column(Integer, nullable=True)  # null = not verified/discovered yet
    storage_gb = Column(Integer, nullable=False)
    colour = Column(String, nullable=True)  # null = any/unverified
    # Optional reference (e.g. observed MRP) used only for anomaly flagging.
    reference_price = Column(Integer, nullable=True)
    # values: domain.constants.CatalogueSource (NULL = seed/admin)
    source = Column(String, nullable=True)
    product = relationship("Product", back_populates="variants")


class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    acquisition_method = Column(String, nullable=True)
    automation_works = Column(Boolean, nullable=True)
    last_success_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String, nullable=True)
    website = Column(String, nullable=True)  # domain, e.g. flipkart.com (favicons)


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        # one listing per (variant, store, page): makes get_or_create race-safe
        Index(
            "uq_listings_variant_store_url", "variant_id", "store_id", "product_url", unique=True
        ),
        Index("ix_listings_variant", "variant_id"),
    )
    id = Column(Integer, primary_key=True)
    variant_id = Column(Integer, ForeignKey("variants.id"), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    product_url = Column(String, nullable=False)
    external_product_id = Column(String, nullable=True)
    colour = Column(String, nullable=True)  # discovered colour for this listing, if any
    enabled = Column(Boolean, default=True)
    title = Column(String, nullable=True)  # the store's own product title, latest seen
    # values: domain.constants.ListingMatch; NULL = legacy row, treated as approved
    match_status = Column(String, nullable=True)
    match_score = Column(Integer, nullable=True)  # 0-100 confidence, see domain.listing_match
    match_reasons = Column(String, nullable=True)
    last_checked_at = Column(DateTime(timezone=True), nullable=True)
    variant = relationship("Variant")


class Reading(Base):
    """Append-only price observations. Never update/delete rows here."""

    __tablename__ = "readings"
    # "newest reading per listing" is the hottest query (compare/history)
    __table_args__ = (Index("ix_readings_listing_observed", "listing_id", "observed_at"),)
    id = Column(Integer, primary_key=True)
    listing_id = Column(Integer, ForeignKey("listings.id"), nullable=False)
    price = Column(Integer, nullable=True)
    mrp = Column(Integer, nullable=True)
    in_stock = Column(Boolean, nullable=True)
    seller = Column(String, nullable=True)
    colour = Column(String, nullable=True)  # colour observed for this reading, if known
    source = Column(String, nullable=False)  # public_api | html | browser | community | manual_test
    status = Column(
        String, nullable=False
    )  # accepted | flagged | rejected | out_of_stock | unavailable
    observed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    reason = Column(String, nullable=True)


class CommunitySubmission(Base):
    __tablename__ = "community_submissions"
    id = Column(Integer, primary_key=True)
    variant_id = Column(Integer, ForeignKey("variants.id"), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    price = Column(Integer, nullable=False)
    product_url = Column(String, nullable=True)
    seller = Column(String, nullable=True)
    in_stock = Column(Boolean, default=True)
    contributor = Column(
        String, nullable=True
    )  # opaque id, for dedupe (no reputation system in POC)
    submitted_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    # values: domain.constants.CommunityStatus
    status = Column(String, nullable=False, default=CommunityStatus.PENDING)


class ProductRequest(Base):
    """One user's request to add a phone that is not in the catalogue.
    `requester` is a salted hash of the client IP (no raw IPs are stored)."""

    __tablename__ = "product_requests"
    __table_args__ = (Index("ix_product_requests_key", "request_key"),)
    id = Column(Integer, primary_key=True)
    request_key = Column(String, nullable=False)  # "brand|model", lower-case
    brand = Column(String, nullable=False)
    model = Column(String, nullable=False)
    ram_gb = Column(Integer, nullable=True)
    storage_gb = Column(Integer, nullable=True)
    query = Column(String, nullable=True)  # what the user typed (trimmed)
    requester = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)  # set when added
