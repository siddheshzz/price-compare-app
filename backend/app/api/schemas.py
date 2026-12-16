"""HTTP DTOs only. Domain objects (Extraction etc.) never leak into routers
beyond explicit mapping here/in the router."""

from pydantic import BaseModel, Field

from ..domain.constants import Category, Condition, SourceType


class ReadingIn(BaseModel):
    title: str
    price: int | None = None
    mrp: int | None = None
    in_stock: bool | None = None
    seller: str | None = None
    condition: str = Condition.NEW
    source: str = SourceType.MANUAL_TEST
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


class VariantIn(BaseModel):
    storage_gb: int = Field(ge=8, le=4096)
    ram_gb: int | None = Field(default=None, ge=1, le=64)


class ProductIn(BaseModel):
    """Either explicit RAM+storage pairs (`variants`) or `storages_gb` that all
    share `ram_gb` (None = any RAM). At least one size is required."""

    brand: str = Field(min_length=1, max_length=60, examples=["Google"])
    model: str = Field(min_length=1, max_length=60, examples=["Pixel 10"])
    storages_gb: list[int] = Field(default_factory=list, max_length=8, examples=[[128, 256]])
    ram_gb: int | None = Field(default=None, ge=1, le=64)
    variants: list[VariantIn] = Field(default_factory=list, max_length=16)
    category: str = Category.PHONE


class ProductRequestIn(BaseModel):
    query: str = Field(min_length=3, max_length=80, examples=["Google Pixel 10 12GB 256GB"])
