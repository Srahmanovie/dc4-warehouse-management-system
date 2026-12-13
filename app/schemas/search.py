from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal


class SearchRequest(BaseModel):
    query: Optional[str] = None
    business_id: Optional[int] = None
    category_id: Optional[int] = None
    source_id: Optional[int] = None
    type_id: Optional[int] = None
    status: Optional[str] = Field(None, pattern="^(active|discontinued|draft|all)$")
    tags: Optional[list[str]] = None
    min_price: Optional[Decimal] = None
    max_price: Optional[Decimal] = None
    has_images: Optional[bool] = None
    in_stock: Optional[bool] = None
    warehouse_id: Optional[int] = None
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)
    sort_by: Optional[str] = Field(None, pattern="^(name|sku|price|created_at|updated_at)$")
    sort_order: str = Field(default="asc", pattern="^(asc|desc)$")


class ImageSearchRequest(BaseModel):
    image_path: str
    business_id: Optional[int] = None
    threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    limit: int = Field(default=10, ge=1, le=50)


class SearchResultItem(BaseModel):
    id: int
    sku: str
    name: str
    category_name: Optional[str] = None
    source_name: Optional[str] = None
    type_name: Optional[str] = None
    sale_price: Optional[Decimal] = None
    currency: str = "USD"
    status: str
    primary_image: Optional[str] = None
    similarity_score: Optional[float] = None


class SearchResponse(BaseModel):
    items: list[SearchResultItem]
    total: int
    page: int
    page_size: int
    total_pages: int
    query_time_ms: float