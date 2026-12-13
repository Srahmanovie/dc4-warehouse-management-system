from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from enum import Enum


class ImportEntityType(str, Enum):
    PRODUCTS = "products"
    VARIATIONS = "variations"
    CATEGORIES = "categories"
    SOURCES = "sources"
    PRODUCT_TYPES = "product_types"
    WAREHOUSES = "warehouses"
    INVENTORY = "inventory"


class ImportRequest(BaseModel):
    entity_type: ImportEntityType
    business_id: int
    file_content: str  # base64 encoded
    filename: str
    column_mapping: Optional[dict[str, str]] = None
    skip_header: bool = True
    update_existing: bool = False


class ImportError(BaseModel):
    row: int
    field: Optional[str] = None
    message: str
    data: Optional[dict] = None


class ImportResponse(BaseModel):
    success: bool
    imported_count: int
    updated_count: int
    error_count: int
    errors: list[ImportError] = []
    preview: Optional[list[dict]] = None


class ExportRequest(BaseModel):
    entity_type: ImportEntityType
    business_id: int
    format: str = Field(default="xlsx", pattern="^(csv|xlsx)$")
    filters: Optional[dict] = None
    columns: Optional[list[str]] = None


class ExportResponse(BaseModel):
    success: bool
    file_content: str  # base64 encoded
    filename: str
    record_count: int