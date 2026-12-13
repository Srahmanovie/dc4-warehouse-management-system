from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime


class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    code: Optional[str] = Field(None, max_length=50)
    description: Optional[str] = None
    parent_id: Optional[int] = None


class CategoryResponse(CategoryBase):
    id: int
    business_id: int
    level: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)



class CategoryTreeResponse(CategoryResponse):
    children: list["CategoryTreeResponse"] = []

    model_config = ConfigDict(from_attributes=True)



CategoryTreeResponse.model_rebuild()