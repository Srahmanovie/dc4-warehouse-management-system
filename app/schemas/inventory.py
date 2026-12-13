from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class InventoryBase(BaseModel):
    product_id: int
    variation_id: Optional[int] = None
    warehouse_id: int
    quantity: int = Field(default=0, ge=0)
    reserved_quantity: int = Field(default=0, ge=0)
    location_code: Optional[str] = Field(None, max_length=100)


class InventoryCreate(InventoryBase):
    pass


class InventoryUpdate(BaseModel):
    quantity: Optional[int] = Field(None, ge=0)
    reserved_quantity: Optional[int] = Field(None, ge=0)
    location_code: Optional[str] = Field(None, max_length=100)


class InventoryResponse(InventoryBase):
    id: int
    available_quantity: int
    last_counted_at: Optional[datetime] = None
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

