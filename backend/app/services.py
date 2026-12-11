"""Record extractions as append-only readings, validated against the catalogue."""
from .models import Listing, Reading, Store, Variant
from .validation import Extraction, parse_title, validate


def find_variant(db, parsed, extraction=None):
    """Find catalogue variant matching a parsed title (exact model+storage;
    RAM/colour wildcard when the catalogue value is unverified=None)."""
    variants = (
        db.query(Variant)
        .filter(Variant.storage_gb == parsed.storage_gb)
        .all()
    )
    for v in variants:
        if v.product.model != parsed.model or v.product.brand != parsed.brand:
            continue
        if v.ram_gb is not None and parsed.ram_gb is not None and v.ram_gb != parsed.ram_gb:
            continue
        if v.colour and parsed.colour and v.colour.lower() != parsed.colour.lower():
            continue
        return v
    return None


def record_extraction(db, extraction: Extraction, store_name: str) -> Reading:
    store = db.query(Store).filter_by(name=store_name).first()
    if not store:
        raise ValueError(f"unknown store: {store_name}")
    parsed = parse_title(extraction.title)
    variant = find_variant(db, parsed, extraction)

    if variant is None:
        # Still record the rejection against a scratch listing is impossible
        # (no variant) — surface it as a rejected reading-less error instead.
        raise ValueError(f"no catalogue variant matches title: {extraction.title!r}")

    listing = (
        db.query(Listing)
        .filter_by(variant_id=variant.id, store_id=store.id,
                   product_url=extraction.product_url)
        .first()
    )
    if not listing:
        listing = Listing(variant_id=variant.id, store_id=store.id,
                          product_url=extraction.product_url,
                          external_product_id=extraction.external_product_id)
        db.add(listing)
        db.flush()

    prev = (
        db.query(Reading.price)
        .filter(Listing.id == Reading.listing_id, Reading.listing_id == listing.id,
                Reading.status == "accepted", Reading.price.isnot(None))
        .order_by(Reading.observed_at.desc())
        .first()
    )
    result = validate(
        extraction,
        variant_brand=variant.product.brand,
        variant_model=variant.product.model,
        variant_storage_gb=variant.storage_gb,
        variant_ram_gb=variant.ram_gb,
        variant_colour=variant.colour,
        reference_price=variant.reference_price,
        previous_price=prev[0] if prev else None,
    )
    reading = Reading(
        listing_id=listing.id, price=extraction.price, mrp=extraction.mrp,
        in_stock=extraction.in_stock, seller=extraction.seller,
        source=extraction.source, status=result.status,
        observed_at=extraction.observed_at,
        reason="; ".join(result.reasons) or None,
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading
