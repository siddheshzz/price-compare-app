"""Initial catalogue from AGENT.md §2 — kept small and easy to modify.

Storage lists are exactly those in AGENT.md (TB converted to GB).
RAM is set only where actually observed in real titles during M0
(Galaxy S25 / S25 Ultra: 12 GB). Everything else is None = unverified,
never invented. reference_price is None until a real MRP is observed
for that variant; anomaly checks are skipped without one.
"""
from ..infrastructure.models import Product, Store, Variant

# (brand, model, ram_gb_or_None, [storage_gb, ...])
PRODUCTS = [
    ("Samsung", "Galaxy S25", 12, [128, 256, 512]),
    ("Samsung", "Galaxy S25 Ultra", 12, [256, 512, 1024]),
    ("OnePlus", "OnePlus 15", None, [256, 512]),
    ("Apple", "iPhone 18 Pro", None, [256, 512, 1024, 2048]),
    ("Apple", "iPhone 18 Pro Max", None, [256, 512, 1024, 2048]),
]

STORES = [
    ("Amazon.in", "html", True),
    ("Flipkart", "html", True),
    ("Croma", "consensus_only", False),
    ("Reliance Digital", "consensus_only", False),
    ("Vijay Sales", "graphql_observed_needs_browser_spike", None),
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
            exists = db.query(Variant).filter_by(
                product_id=product.id, storage_gb=storage, ram_gb=ram, colour=None
            ).first()
            if not exists:
                db.add(Variant(product_id=product.id, ram_gb=ram,
                               storage_gb=storage, colour=None))
    db.commit()
