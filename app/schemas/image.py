from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class ProductImageBase(BaseModel):
    product_id: int
    variation_id: Optional[int] = None
    image_path: str = Field(..., max_length=500)
    image_url: Optional[str] = Field(None, max_length=500)
    is_primary: bool = False
    sort_order: int = 0


class ProductImageCreate(ProductImageBase):
    pass


class ProductImageResponse(ProductImageBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

