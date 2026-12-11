"""HTTP DTOs only. Domain objects (Extraction etc.) never leak into routers
beyond explicit mapping here/in the router."""
from pydantic import BaseModel, Field


class ReadingIn(BaseModel):
    title: str
    price: int | None = None
    mrp: int | None = None
    in_stock: bool | None = None
    seller: str | None = None
    condition: str = "new"
    source: str = "manual_test"
    store: str = Field(description="retailer name, e.g. Amazon.in")
    product_url: str = ""
    external_product_id: str | None = None


class DiscoverIn(BaseModel):
    query: str = "Samsung Galaxy S25 256GB"
    fetch_products: bool = True


class CommunityIn(BaseModel):
    variant_id: int
    store_id: int
    price: int
    contributor: str = "anonymous"
    product_url: str | None = None
    seller: str | None = None
    in_stock: bool = True
