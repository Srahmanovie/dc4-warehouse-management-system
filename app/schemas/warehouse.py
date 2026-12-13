from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class WarehouseBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    is_default: bool = False


class WarehouseCreate(WarehouseBase):
    pass


class WarehouseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    address: Optional[str] = None
    is_default: Optional[bool] = None


class WarehouseResponse(WarehouseBase):
    id: int
    business_id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

