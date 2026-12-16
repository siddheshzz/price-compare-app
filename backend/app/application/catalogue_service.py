"""Initial catalogue from AGENT.md §2 — kept small and easy to modify.

Storage lists are exactly those in AGENT.md (TB converted to GB).
RAM is set only where actually observed in real titles during M0
(Galaxy S25 / S25 Ultra: 12 GB). Everything else is None = unverified,
never invented. reference_price is None until a real MRP is observed
for that variant; anomaly checks are skipped without one.
"""

import re

from ..domain.constants import (
    AcquisitionMethod,
    Brand,
    CatalogueSource,
    Category,
    DiscoveryState,
    Model,
    StoreName,
)
from ..infrastructure.models import Product, Store, Variant, utcnow

# (brand, model, ram_gb_or_None, [storage_gb, ...])
PRODUCTS = [
    (Brand.SAMSUNG, Model.GALAXY_S25, 12, [128, 256, 512]),
    (Brand.SAMSUNG, Model.GALAXY_S25_ULTRA, 12, [256, 512, 1024]),
    (Brand.ONEPLUS, Model.ONEPLUS_15, None, [256, 512]),
    (Brand.APPLE, Model.IPHONE_18_PRO, None, [256, 512, 1024, 2048]),
    (Brand.APPLE, Model.IPHONE_18_PRO_MAX, None, [256, 512, 1024, 2048]),
]

STORES = [
    (StoreName.AMAZON_IN, AcquisitionMethod.HTML, True),
    (StoreName.FLIPKART, AcquisitionMethod.HTML, True),
    (StoreName.APPLE_INDIA, AcquisitionMethod.HTML, True),
    (StoreName.GIRIAS, AcquisitionMethod.HTML, True),
    (StoreName.VIJAY_SALES, AcquisitionMethod.PUBLIC_API, True),
    (StoreName.ONEPLUS_INDIA, AcquisitionMethod.PUBLIC_API, True),
    (StoreName.SANGEETHA_MOBILES, AcquisitionMethod.PUBLIC_API, True),
    (StoreName.POORVIKA, AcquisitionMethod.HTML, True),
    (StoreName.TATA_CLIQ, AcquisitionMethod.PUBLIC_API, True),
    (StoreName.BAJAJ_ELECTRONICS, AcquisitionMethod.HTML, True),
    (StoreName.SAMSUNG_INDIA, AcquisitionMethod.BROWSER, True),
    (StoreName.CROMA, AcquisitionMethod.CONSENSUS_ONLY, False),
    (StoreName.RELIANCE_DIGITAL, AcquisitionMethod.CONSENSUS_ONLY, False),
]


# Store domains: used for favicons in the UI (and as a human-readable link).
STORE_WEBSITES = {
    StoreName.AMAZON_IN: "amazon.in",
    StoreName.FLIPKART: "flipkart.com",
    StoreName.APPLE_INDIA: "apple.com",
    StoreName.GIRIAS: "giriasindia.com",
    StoreName.CROMA: "croma.com",
    StoreName.RELIANCE_DIGITAL: "reliancedigital.in",
    StoreName.VIJAY_SALES: "vijaysales.com",
    StoreName.ONEPLUS_INDIA: "oneplus.in",
    StoreName.TATA_CLIQ: "tatacliq.com",
    StoreName.POORVIKA: "poorvika.com",
    StoreName.SANGEETHA_MOBILES: "sangeetha.com",
    StoreName.BAJAJ_ELECTRONICS: "bajajelectronics.com",
    StoreName.SAMSUNG_INDIA: "samsung.com",
}


def seed_catalogue(db) -> None:
    for name, method, works in STORES:
        website = STORE_WEBSITES.get(name)
        existing = db.query(Store).filter_by(name=name).first()
        if not existing:
            db.add(
                Store(name=name, acquisition_method=method, automation_works=works, website=website)
            )
        elif (
            str(existing.acquisition_method) != str(method)
            or existing.automation_works != works
            or existing.website != website
        ):
            # keep store metadata in sync with code (health fields preserved)
            existing.acquisition_method = str(method)
            existing.automation_works = works
            existing.website = website
    for brand, model, ram, storages in PRODUCTS:
        product = db.query(Product).filter_by(brand=brand, model=model).first()
        if not product:
            product = Product(brand=brand, model=model)
            db.add(product)
            db.flush()
        product.category = product.category or Category.PHONE
        product.source = product.source or CatalogueSource.SEED
        for storage in storages:
            exists = (
                db.query(Variant)
                .filter_by(product_id=product.id, storage_gb=storage, ram_gb=ram, colour=None)
                .first()
            )
            if not exists:
                db.add(Variant(product_id=product.id, ram_gb=ram, storage_gb=storage, colour=None))
    db.commit()


# --- runtime catalogue additions (admin API) --------------------------------

MAX_NAME_LEN = 60
ALLOWED_STORAGE_GB = range(8, 4097)


def _clean(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip())


def normalise_product_input(brand: str, model: str) -> tuple[str, str]:
    """Trim/collapse spaces; drop a repeated brand prefix ("Samsung Galaxy S26"
    -> "Galaxy S26") unless the model is just the brand + a number ("OnePlus
    13" stays as stores title it). Raises ValueError with a readable message."""
    brand, model = _clean(brand), _clean(model)
    if not brand or not model:
        raise ValueError("brand and model are required")
    if len(brand) > MAX_NAME_LEN or len(model) > MAX_NAME_LEN:
        raise ValueError(f"brand and model must be at most {MAX_NAME_LEN} characters")
    if not re.search(r"[A-Za-z]", model) or not re.search(r"\d|[A-Za-z]{2,}", model):
        raise ValueError("model must contain letters, e.g. 'Galaxy S26' or 'Pixel 10'")
    rest = model[len(brand) :].strip() if model.lower().startswith(brand.lower() + " ") else ""
    if rest and len(rest.split()) >= 2:
        model = rest
    return brand, model


def add_product(
    db,
    *,
    brand: str,
    model: str,
    storages_gb: list[int] | None = None,
    ram_gb: int | None = None,
    variants: list[tuple[int, int | None]] | None = None,
    category: str = Category.PHONE,
    source: str = CatalogueSource.ADMIN,
    allow_no_variants: bool = False,
) -> tuple[Product, list[Variant], bool]:
    """Create a product (or extend an existing one) with RAM/storage variants.

    Variants come either as explicit (storage_gb, ram_gb) pairs, or as
    storages_gb sharing one ram_gb (None = any RAM). With allow_no_variants
    (user requests that named no size) the product starts empty and discovery
    adds the sizes stores actually sell.
    Returns (product, newly_created_variants, product_was_created)."""
    brand, model = normalise_product_input(brand, model)
    if category != Category.PHONE:
        raise ValueError("only phones are supported for now")
    pairs = list(variants or []) + [(s, ram_gb) for s in (storages_gb or [])]
    combos = sorted(
        {(int(s), None if r in (None, "") else int(r)) for s, r in pairs},
        key=lambda c: (c[0], c[1] or 0),
    )
    if not combos and not allow_no_variants:
        raise ValueError("pick at least one storage size")
    for storage, ram in combos:
        if storage not in ALLOWED_STORAGE_GB:
            raise ValueError("storage sizes must be between 8 GB and 4 TB")
        if ram is not None and not 1 <= ram <= 64:
            raise ValueError("RAM must be between 1 and 64 GB")

    created = False
    product = next(
        (
            p
            for p in db.query(Product).all()
            if p.brand.lower() == brand.lower() and p.model.lower() == model.lower()
        ),
        None,
    )
    if product is None:
        product = Product(
            brand=brand,
            model=model,
            category=category,
            source=source,
            created_at=utcnow(),
        )
        db.add(product)
        db.flush()
        created = True
    new_variants = []
    existing = {(v.storage_gb, v.ram_gb) for v in product.variants}
    for storage, ram in combos:
        if (storage, ram) in existing:
            continue
        v = Variant(
            product_id=product.id, ram_gb=ram, storage_gb=storage, colour=None, source=source
        )
        db.add(v)
        new_variants.append(v)
    product.discovery_state = DiscoveryState.QUEUED
    product.discovery_note = "waiting to search stores"
    product.discovery_updated_at = utcnow()
    db.commit()
    return product, new_variants, created
