"""Initial catalogue from AGENT.md §2 — kept small and easy to modify.

Storage lists are exactly those in AGENT.md (TB converted to GB).
RAM is set only where actually observed in real titles during M0
(Galaxy S25 / S25 Ultra: 12 GB). Everything else is None = unverified,
never invented. reference_price is None until a real MRP is observed
for that variant; anomaly checks are skipped without one.
"""

from ..domain.constants import AcquisitionMethod, Brand, Model, StoreName
from ..infrastructure.models import Product, Store, Variant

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
    (StoreName.CROMA, AcquisitionMethod.CONSENSUS_ONLY, False),
    (StoreName.RELIANCE_DIGITAL, AcquisitionMethod.CONSENSUS_ONLY, False),
    (StoreName.VIJAY_SALES, AcquisitionMethod.GRAPHQL_NEEDS_SPIKE, None),
]


def seed_catalogue(db) -> None:
    for name, method, works in STORES:
        if not db.query(Store).filter_by(name=name).first():
            db.add(Store(name=name, acquisition_method=method, automation_works=works))
    for brand, model, ram, storages in PRODUCTS:
        product = db.query(Product).filter_by(brand=brand, model=model).first()
        if not product:
            product = Product(brand=brand, model=model)
            db.add(product)
            db.flush()
        for storage in storages:
            exists = (
                db.query(Variant)
                .filter_by(product_id=product.id, storage_gb=storage, ram_gb=ram, colour=None)
                .first()
            )
            if not exists:
                db.add(Variant(product_id=product.id, ram_gb=ram, storage_gb=storage, colour=None))
    db.commit()
