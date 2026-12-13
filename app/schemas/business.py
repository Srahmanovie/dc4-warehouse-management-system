from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class BusinessBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None


class BusinessCreate(BusinessBase):
    pass


class BusinessUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None


class BusinessResponse(BusinessBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)