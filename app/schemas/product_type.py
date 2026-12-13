from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class ProductTypeBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    attributes: Optional[dict] = None


class ProductTypeCreate(ProductTypeBase):
    pass


class ProductTypeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    attributes: Optional[dict] = None


class ProductTypeResponse(ProductTypeBase):
    id: int
    business_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

