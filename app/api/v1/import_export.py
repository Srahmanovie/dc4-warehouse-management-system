from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.api.deps import get_current_business, get_db
from app.schemas.import_export import (
    ImportRequest,
    ImportResponse,
    ExportRequest,
    ExportResponse,
    ImportEntityType,
)
from app.services.import_service import ImportService
from app.services.export_service import ExportService

router = APIRouter(prefix="/import-export", tags=["Import/Export"])


@router.post("/import", response_model=ImportResponse)
async def import_data(
    request: ImportRequest,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Verify business ownership
    if request.business_id != business.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot import data for another business",
        )

    return await ImportService.import_data(db, request)


@router.post("/export", response_model=ExportResponse)
async def export_data(
    request: ExportRequest,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Verify business ownership
    if request.business_id != business.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot export data for another business",
        )

    return await ExportService.export_data(db, request)


@router.get("/template/{entity_type}")
async def get_import_template(
    entity_type: ImportEntityType,
    business: Business = Depends(get_current_business),
):
    """Generate an Excel template for importing data."""
    import io
    import base64
    import pandas as pd

    templates = {
        ImportEntityType.CATEGORIES: pd.DataFrame({
            "code": ["CAT001", "CAT002"],
            "name": ["Electronics", "Clothing"],
            "parent_code": ["", "CAT001"],
            "description": ["Electronic devices", "Clothing items"],
        }),
        ImportEntityType.SOURCES: pd.DataFrame({
            "code": ["SRC001", "SRC002"],
            "name": ["Supplier A", "Supplier B"],
            "contact_info": ['{"email": "supplier@a.com", "phone": "123-456-7890"}', '{"email": "supplier@b.com"}'],
        }),
        ImportEntityType.PRODUCT_TYPES: pd.DataFrame({
            "code": ["TYPE001", "TYPE002"],
            "name": ["Electronics", "Apparel"],
            "attributes": ['{"warranty_months": 12}', '{"sizes": ["S", "M", "L"], "colors": ["Red", "Blue"]}'],
        }),
        ImportEntityType.PRODUCTS: pd.DataFrame({
            "sku": ["PROD001", "PROD002"],
            "name": ["iPhone 15", "T-Shirt"],
            "description": ["Latest iPhone", "Cotton t-shirt"],
            "category_code": ["CAT001", "CAT002"],
            "source_code": ["SRC001", "SRC002"],
            "type_code": ["TYPE001", "TYPE002"],
            "barcode": ["123456789012", "234567890123"],
            "brand": ["Apple", "Generic"],
            "unit_of_measure": ["EA", "EA"],
            "weight": [0.2, 0.15],
            "dimensions": ['{"length": 15, "width": 7, "height": 1}', '{"length": 30, "width": 20, "height": 1}'],
            "cost_price": [800.00, 10.00],
            "sale_price": [999.00, 25.00],
            "currency": ["USD", "USD"],
            "status": ["active", "active"],
            "tags": [["smartphone", "mobile"], ["clothing", "casual"]],
            "attributes": ['{"storage": "128GB", "color": "black"}', '{"material": "cotton", "fit": "regular"}'],
        }),
        ImportEntityType.VARIATIONS: pd.DataFrame({
            "product_sku": ["PROD002", "PROD002"],
            "sku": ["PROD002-S-RED", "PROD002-M-BLUE"],
            "name": ["T-Shirt Small Red", "T-Shirt Medium Blue"],
            "attributes": ['{"size": "S", "color": "Red"}', '{"size": "M", "color": "Blue"}'],
            "barcode": ["234567890124", "234567890125"],
            "cost_price": [10.00, 10.00],
            "sale_price": [25.00, 25.00],
            "weight": [0.15, 0.16],
            "status": ["active", "active"],
        }),
        ImportEntityType.WAREHOUSES: pd.DataFrame({
            "code": ["WH001", "WH002"],
            "name": ["Main Warehouse", "Secondary Warehouse"],
            "address": ["123 Main St", "456 Oak Ave"],
            "is_default": [True, False],
        }),
        ImportEntityType.INVENTORY: pd.DataFrame({
            "product_sku": ["PROD001", "PROD002-S-RED"],
            "variation_sku": ["", "PROD002-S-RED"],
            "warehouse_code": ["WH001", "WH001"],
            "location_code": ["A-01-01", "B-02-03"],
            "quantity": [100, 50],
            "reserved_quantity": [10, 5],
        }),
    }

    df = templates.get(entity_type)
    if df is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No template available for {entity_type.value}",
        )

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Template")

    return {
        "filename": f"{entity_type.value}_template.xlsx",
        "content": base64.b64encode(output.getvalue()).decode(),
    }