"""Application service: users ask for phones we do not list yet.

Each request is parsed ("pixel 10 12gb 256gb" -> Google / Pixel 10 / 12 / 256)
and stored once per person (salted hash of their IP, never the raw IP). When
`threshold` different people asked for the same phone within the window, it is
added to the catalogue automatically (source=user_request) and the caller
starts a store search. Sizes people asked for become its first variants;
discovery adds whatever other RAM/storage combinations stores sell.
"""

import hashlib
from datetime import timedelta

from ..domain.constants import CatalogueSource, RequestStatus
from ..domain.query_parse import parse_product_query
from ..infrastructure.models import ProductRequest, utcnow
from ..infrastructure.repositories import ProductRepository
from .catalogue_service import add_product

PARSE_HELP = "Include the brand and model, e.g. 'Google Pixel 10 12GB 256GB'."


def requester_id(client_ip: str, salt: str) -> str:
    return hashlib.sha256(f"{salt}:{client_ip}".encode()).hexdigest()[:32]


class RequestService:
    def __init__(self, db, *, threshold: int = 3, window_days: int = 30):
        self.db = db
        self.threshold = threshold
        self.window = timedelta(days=window_days)
        self.products = ProductRepository(db)

    def _has_variant(self, product, storage_gb, ram_gb) -> bool:
        if storage_gb is None:
            return True  # no size asked: the phone itself is enough
        return any(
            v.storage_gb == storage_gb and (ram_gb is None or v.ram_gb in (None, ram_gb))
            for v in product.variants
        )

    def submit(self, query: str, requester: str) -> dict:
        parsed = parse_product_query(query)
        if parsed.key is None:
            raise ValueError(PARSE_HELP)
        product = self.products.find(parsed.brand, parsed.model)
        base = {
            "brand": parsed.brand,
            "model": parsed.model,
            "ram_gb": parsed.ram_gb,
            "storage_gb": parsed.storage_gb,
            "threshold": self.threshold,
        }
        if product and self._has_variant(product, parsed.storage_gb, parsed.ram_gb):
            return {**base, "status": RequestStatus.EXISTS, "product_id": product.id, "count": 0}

        since = utcnow() - self.window
        recent = (
            self.db.query(ProductRequest)
            .filter(ProductRequest.request_key == parsed.key)
            .filter(ProductRequest.created_at >= since)
            .all()
        )
        mine = [r for r in recent if r.requester == requester]
        same_size = any(
            r.storage_gb == parsed.storage_gb and r.ram_gb == parsed.ram_gb for r in mine
        )
        if not same_size:
            row = ProductRequest(
                request_key=parsed.key,
                brand=parsed.brand,
                model=parsed.model,
                ram_gb=parsed.ram_gb,
                storage_gb=parsed.storage_gb,
                query=query.strip()[:80],
                requester=requester,
                created_at=utcnow(),
            )
            self.db.add(row)
            self.db.commit()
            recent.append(row)
        pending = [r for r in recent if r.product_id is None]
        people = len({r.requester for r in pending})
        if mine and same_size and people < self.threshold:
            return {**base, "status": RequestStatus.ALREADY_REQUESTED, "count": people}
        if people < self.threshold:
            return {**base, "status": RequestStatus.RECORDED, "count": people}

        combos = sorted(
            {(r.storage_gb, r.ram_gb) for r in pending if r.storage_gb},
            key=lambda c: (c[0], c[1] or 0),
        )
        product, _new, _created = add_product(
            self.db,
            brand=parsed.brand,
            model=parsed.model,
            variants=combos,
            source=CatalogueSource.USER_REQUEST,
            allow_no_variants=True,
        )
        for r in pending:
            r.product_id = product.id
        self.db.commit()
        return {**base, "status": RequestStatus.ADDED, "product_id": product.id, "count": people}

    def summary(self) -> list[dict]:
        """Open requests grouped by phone (for the admin page)."""
        since = utcnow() - self.window
        groups: dict[str, dict] = {}
        rows = (
            self.db.query(ProductRequest)
            .filter(ProductRequest.created_at >= since)
            .order_by(ProductRequest.created_at.desc())
            .all()
        )
        for r in rows:
            g = groups.setdefault(
                r.request_key,
                {
                    "brand": r.brand,
                    "model": r.model,
                    "people": set(),
                    "sizes": set(),
                    "product_id": r.product_id,
                    "last_requested_at": r.created_at,
                },
            )
            g["people"].add(r.requester)
            if r.storage_gb:
                g["sizes"].add((r.storage_gb, r.ram_gb))
            g["product_id"] = g["product_id"] or r.product_id
        return [
            {
                "brand": g["brand"],
                "model": g["model"],
                "people": len(g["people"]),
                "threshold": self.threshold,
                "sizes": [
                    {"storage_gb": s, "ram_gb": ram}
                    for s, ram in sorted(g["sizes"], key=lambda c: (c[0], c[1] or 0))
                ],
                "product_id": g["product_id"],
                "last_requested_at": g["last_requested_at"],
            }
            for g in groups.values()
        ]
