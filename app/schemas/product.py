from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal


class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=100)
    name: str = Field(..., min_length=1, max_length=500)
    description: Optional[str] = None
    category_id: Optional[int] = None
    source_id: Optional[int] = None
    type_id: Optional[int] = None
    barcode: Optional[str] = Field(None, max_length=100)
    brand: Optional[str] = Field(None, max_length=255)
    unit_of_measure: Optional[str] = Field(None, max_length=50)
    weight: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=3)
    dimensions: Optional[dict] = None
    cost_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    sale_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    status: str = Field(default="active", pattern="^(active|discontinued|draft)$")
    tags: Optional[list[str]] = None
    attributes: Optional[dict] = None


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    sku: Optional[str] = Field(None, min_length=1, max_length=100)
    name: Optional[str] = Field(None, min_length=1, max_length=500)
    description: Optional[str] = None
    category_id: Optional[int] = None
    source_id: Optional[int] = None
    type_id: Optional[int] = None
    barcode: Optional[str] = Field(None, max_length=100)
    brand: Optional[str] = Field(None, max_length=255)
    unit_of_measure: Optional[str] = Field(None, max_length=50)
    weight: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=3)
    dimensions: Optional[dict] = None
    cost_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    sale_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    currency: Optional[str] = Field(None, min_length=3, max_length=3)
    status: Optional[str] = Field(None, pattern="^(active|discontinued|draft)$")
    tags: Optional[list[str]] = None
    attributes: Optional[dict] = None


class ProductResponse(ProductBase):
    id: int
    business_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)



class ProductDetailResponse(ProductResponse):
    category: Optional["CategoryResponse"] = None
    source: Optional["SourceResponse"] = None
    type: Optional["ProductTypeResponse"] = None
    variations: list["ProductVariationResponse"] = []
    images: list["ProductImageResponse"] = []
    inventory: list["InventoryResponse"] = []

    model_config = ConfigDict(from_attributes=True)



class ProductListResponse(BaseModel):
    items: list[ProductResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class ProductVariationBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=100)
    name: Optional[str] = Field(None, max_length=500)
    attributes: dict
    barcode: Optional[str] = Field(None, max_length=100)
    cost_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    sale_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    weight: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=3)
    dimensions: Optional[dict] = None
    status: str = Field(default="active", pattern="^(active|discontinued|draft)$")


class ProductVariationCreate(ProductVariationBase):
    pass


class ProductVariationUpdate(BaseModel):
    sku: Optional[str] = Field(None, min_length=1, max_length=100)
    name: Optional[str] = Field(None, max_length=500)
    attributes: Optional[dict] = None
    barcode: Optional[str] = Field(None, max_length=100)
    cost_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    sale_price: Optional[Decimal] = Field(None, ge=0, max_digits=12, decimal_places=2)
    weight: Optional[Decimal] = Field(None, ge=0, max_digits=10, decimal_places=3)
    dimensions: Optional[dict] = None
    status: Optional[str] = Field(None, pattern="^(active|discontinued|draft)$")


class ProductVariationResponse(ProductVariationBase):
    id: int
    product_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)



# Forward references
from app.schemas.category import CategoryResponse
from app.schemas.source import SourceResponse
from app.schemas.product_type import ProductTypeResponse
from app.schemas.image import ProductImageResponse
from app.schemas.inventory import InventoryResponse

ProductDetailResponse.model_rebuild()