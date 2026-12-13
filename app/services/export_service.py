import base64
import io
import pandas as pd
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.models.business import Business
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.product import Product, ProductVariation
from app.models.warehouse import Warehouse, Inventory
from app.schemas.import_export import ExportRequest, ExportResponse, ImportEntityType


class ExportService:
    EXPORT_COLUMNS = {
        ImportEntityType.CATEGORIES: [
            "id", "code", "name", "parent_code", "description", "level", "created_at"
        ],
        ImportEntityType.SOURCES: [
            "id", "code", "name", "contact_info", "created_at"
        ],
        ImportEntityType.PRODUCT_TYPES: [
            "id", "code", "name", "attributes", "created_at"
        ],
        ImportEntityType.PRODUCTS: [
            "id", "sku", "name", "description", "category_code", "source_code", "type_code",
            "barcode", "brand", "unit_of_measure", "weight", "dimensions",
            "cost_price", "sale_price", "currency", "status", "tags", "attributes", "created_at", "updated_at"
        ],
        ImportEntityType.VARIATIONS: [
            "id", "product_sku", "sku", "name", "attributes", "barcode",
            "cost_price", "sale_price", "weight", "dimensions", "status", "created_at"
        ],
        ImportEntityType.WAREHOUSES: [
            "id", "code", "name", "address", "is_default", "created_at"
        ],
        ImportEntityType.INVENTORY: [
            "id", "product_sku", "variation_sku", "warehouse_code", "location_code",
            "quantity", "reserved_quantity", "available_quantity", "last_counted_at", "updated_at"
        ],
    }

    @classmethod
    async def export_data(
        cls,
        db: AsyncSession,
        request: ExportRequest,
    ) -> ExportResponse:
        data = []

        if request.entity_type == ImportEntityType.CATEGORIES:
            data = await cls._export_categories(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.SOURCES:
            data = await cls._export_sources(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.PRODUCT_TYPES:
            data = await cls._export_product_types(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.PRODUCTS:
            data = await cls._export_products(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.VARIATIONS:
            data = await cls._export_variations(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.WAREHOUSES:
            data = await cls._export_warehouses(db, request.business_id, request.filters)
        elif request.entity_type == ImportEntityType.INVENTORY:
            data = await cls._export_inventory(db, request.business_id, request.filters)
        else:
            raise ValueError(f"Unsupported entity type: {request.entity_type}")

        # Create DataFrame
        df = pd.DataFrame(data)

        # Select columns if specified
        if request.columns:
            available_cols = [c for c in request.columns if c in df.columns]
            df = df[available_cols]

        # Generate file
        if request.format == "csv":
            output = io.StringIO()
            df.to_csv(output, index=False)
            file_content = output.getvalue().encode()
            filename = f"{request.entity_type.value}_export.csv"
        else:  # xlsx
            output = io.BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                df.to_excel(writer, index=False, sheet_name=request.entity_type.value)
            file_content = output.getvalue()
            filename = f"{request.entity_type.value}_export.xlsx"

        return ExportResponse(
            success=True,
            file_content=base64.b64encode(file_content).decode(),
            filename=filename,
            record_count=len(data),
        )

    @classmethod
    async def _export_categories(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = select(Category).where(Category.business_id == business_id)

        if filters and filters.get("parent_id") is not None:
            query = query.where(Category.parent_id == filters["parent_id"])

        result = await db.execute(query.order_by(Category.level, Category.name))
        categories = result.scalars().all()

        # Build parent code lookup
        parent_codes = {c.id: c.code for c in categories if c.code}

        return [
            {
                "id": c.id,
                "code": c.code,
                "name": c.name,
                "parent_code": parent_codes.get(c.parent_id) if c.parent_id else None,
                "description": c.description,
                "level": c.level,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in categories
        ]

    @classmethod
    async def _export_sources(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = select(Source).where(Source.business_id == business_id)
        result = await db.execute(query.order_by(Source.name))
        sources = result.scalars().all()

        return [
            {
                "id": s.id,
                "code": s.code,
                "name": s.name,
                "contact_info": s.contact_info,
                "created_at": s.created_at.isoformat() if s.created_at else None,
            }
            for s in sources
        ]

    @classmethod
    async def _export_product_types(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = select(ProductType).where(ProductType.business_id == business_id)
        result = await db.execute(query.order_by(ProductType.name))
        types = result.scalars().all()

        return [
            {
                "id": t.id,
                "code": t.code,
                "name": t.name,
                "attributes": t.attributes,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in types
        ]

    @classmethod
    async def _export_products(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = (
            select(Product)
            .where(Product.business_id == business_id)
            .options(
                selectinload(Product.category),
                selectinload(Product.source),
                selectinload(Product.type),
            )
        )

        if filters:
            if filters.get("category_id"):
                query = query.where(Product.category_id == filters["category_id"])
            if filters.get("source_id"):
                query = query.where(Product.source_id == filters["source_id"])
            if filters.get("type_id"):
                query = query.where(Product.type_id == filters["type_id"])
            if filters.get("status"):
                query = query.where(Product.status == filters["status"])

        result = await db.execute(query.order_by(Product.sku))
        products = result.unique().scalars().all()

        return [
            {
                "id": p.id,
                "sku": p.sku,
                "name": p.name,
                "description": p.description,
                "category_code": p.category.code if p.category else None,
                "source_code": p.source.code if p.source else None,
                "type_code": p.type.code if p.type else None,
                "barcode": p.barcode,
                "brand": p.brand,
                "unit_of_measure": p.unit_of_measure,
                "weight": float(p.weight) if p.weight else None,
                "dimensions": p.dimensions,
                "cost_price": float(p.cost_price) if p.cost_price else None,
                "sale_price": float(p.sale_price) if p.sale_price else None,
                "currency": p.currency,
                "status": p.status,
                "tags": p.tags,
                "attributes": p.attributes,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            }
            for p in products
        ]

    @classmethod
    async def _export_variations(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = (
            select(ProductVariation)
            .join(Product)
            .where(Product.business_id == business_id)
        )

        if filters and filters.get("product_id"):
            query = query.where(ProductVariation.product_id == filters["product_id"])
        if filters and filters.get("status"):
            query = query.where(ProductVariation.status == filters["status"])

        result = await db.execute(query.order_by(ProductVariation.sku))
        variations = result.scalars().all()

        return [
            {
                "id": v.id,
                "product_sku": v.product.sku,
                "sku": v.sku,
                "name": v.name,
                "attributes": v.attributes,
                "barcode": v.barcode,
                "cost_price": float(v.cost_price) if v.cost_price else None,
                "sale_price": float(v.sale_price) if v.sale_price else None,
                "weight": float(v.weight) if v.weight else None,
                "dimensions": v.dimensions,
                "status": v.status,
                "created_at": v.created_at.isoformat() if v.created_at else None,
            }
            for v in variations
        ]

    @classmethod
    async def _export_warehouses(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = select(Warehouse).where(Warehouse.business_id == business_id)
        result = await db.execute(query.order_by(Warehouse.name))
        warehouses = result.scalars().all()

        return [
            {
                "id": w.id,
                "code": w.code,
                "name": w.name,
                "address": w.address,
                "is_default": w.is_default,
                "created_at": w.created_at.isoformat() if w.created_at else None,
            }
            for w in warehouses
        ]

    @classmethod
    async def _export_inventory(
        cls,
        db: AsyncSession,
        business_id: int,
        filters: Optional[dict],
    ) -> list[dict]:
        query = (
            select(Inventory)
            .join(Warehouse)
            .join(Product)
            .outerjoin(ProductVariation)
            .where(Warehouse.business_id == business_id)
        )

        if filters:
            if filters.get("warehouse_id"):
                query = query.where(Inventory.warehouse_id == filters["warehouse_id"])
            if filters.get("product_id"):
                query = query.where(Inventory.product_id == filters["product_id"])
            if filters.get("low_stock"):
                query = query.where(Inventory.quantity - Inventory.reserved_quantity <= 10)

        result = await db.execute(query.order_by(Inventory.updated_at.desc()))
        inventory = result.scalars().all()

        return [
            {
                "id": i.id,
                "product_sku": i.product.sku,
                "variation_sku": i.variation.sku if i.variation else None,
                "warehouse_code": i.warehouse.code,
                "location_code": i.location_code,
                "quantity": i.quantity,
                "reserved_quantity": i.reserved_quantity,
                "available_quantity": i.available_quantity,
                "last_counted_at": i.last_counted_at.isoformat() if i.last_counted_at else None,
                "updated_at": i.updated_at.isoformat() if i.updated_at else None,
            }
            for i in inventory
        ]