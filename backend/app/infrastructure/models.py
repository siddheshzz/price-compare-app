from datetime import UTC, datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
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
    product = relationship("Product", back_populates="variants")


class Store(Base):
    __tablename__ = "stores"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True, nullable=False)
    acquisition_method = Column(String, nullable=True)
    automation_works = Column(Boolean, nullable=True)
    last_success_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(String, nullable=True)


class Listing(Base):
    __tablename__ = "listings"
    id = Column(Integer, primary_key=True)
    variant_id = Column(Integer, ForeignKey("variants.id"), nullable=False)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    product_url = Column(String, nullable=False)
    external_product_id = Column(String, nullable=True)
    colour = Column(String, nullable=True)  # discovered colour for this listing, if any
    enabled = Column(Boolean, default=True)


class Reading(Base):
    """Append-only price observations. Never update/delete rows here."""

    __tablename__ = "readings"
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
