import base64
import io
import pandas as pd
from typing import Optional
from decimal import Decimal
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.business import Business
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.product import Product, ProductVariation
from app.models.warehouse import Warehouse, Inventory
from app.schemas.import_export import ImportRequest, ImportResponse, ImportError, ImportEntityType


class ImportService:
    ENTITY_MODELS = {
        ImportEntityType.CATEGORIES: Category,
        ImportEntityType.SOURCES: Source,
        ImportEntityType.PRODUCT_TYPES: ProductType,
        ImportEntityType.PRODUCTS: Product,
        ImportEntityType.VARIATIONS: ProductVariation,
        ImportEntityType.WAREHOUSES: Warehouse,
        ImportEntityType.INVENTORY: Inventory,
    }

    REQUIRED_COLUMNS = {
        ImportEntityType.CATEGORIES: ["name"],
        ImportEntityType.SOURCES: ["name"],
        ImportEntityType.PRODUCT_TYPES: ["name"],
        ImportEntityType.PRODUCTS: ["sku", "name"],
        ImportEntityType.VARIATIONS: ["product_sku", "sku", "attributes"],
        ImportEntityType.WAREHOUSES: ["name"],
        ImportEntityType.INVENTORY: ["product_sku", "warehouse_code", "quantity"],
    }

    @classmethod
    async def import_data(
        cls,
        db: AsyncSession,
        request: ImportRequest,
    ) -> ImportResponse:
        # Decode file content
        file_content = base64.b64decode(request.file_content)
        file_ext = request.filename.split(".")[-1].lower()

        # Read file
        if file_ext in ["xlsx", "xls"]:
            df = pd.read_excel(io.BytesIO(file_content), header=0 if request.skip_header else None)
        elif file_ext == "csv":
            df = pd.read_csv(io.BytesIO(file_content), header=0 if request.skip_header else None)
        else:
            raise ValueError(f"Unsupported file format: {file_ext}")

        # Apply column mapping
        if request.column_mapping:
            df = df.rename(columns=request.column_mapping)

        # Validate required columns
        required = cls.REQUIRED_COLUMNS.get(request.entity_type, [])
        missing = [col for col in required if col not in df.columns]
        if missing:
            return ImportResponse(
                success=False,
                imported_count=0,
                updated_count=0,
                error_count=len(missing),
                errors=[
                    ImportError(row=0, field=col, message=f"Required column '{col}' not found")
                    for col in missing
                ],
            )

        # Process based on entity type
        if request.entity_type == ImportEntityType.CATEGORIES:
            return await cls._import_categories(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.SOURCES:
            return await cls._import_sources(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.PRODUCT_TYPES:
            return await cls._import_product_types(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.PRODUCTS:
            return await cls._import_products(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.VARIATIONS:
            return await cls._import_variations(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.WAREHOUSES:
            return await cls._import_warehouses(db, df, request.business_id, request.update_existing)
        elif request.entity_type == ImportEntityType.INVENTORY:
            return await cls._import_inventory(db, df, request.business_id, request.update_existing)
        else:
            raise ValueError(f"Unsupported entity type: {request.entity_type}")

    @classmethod
    async def _import_categories(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        for idx, row in df.iterrows():
            try:
                code = row.get("code")
                name = row.get("name")
                parent_code = row.get("parent_code")
                description = row.get("description")

                if pd.isna(name):
                    errors.append(ImportError(row=idx + 1, field="name", message="Name is required", data=row.to_dict()))
                    continue

                # Find parent
                parent_id = None
                if parent_code and not pd.isna(parent_code):
                    result = await db.execute(
                        select(Category).where(Category.code == str(parent_code), Category.business_id == business_id)
                    )
                    parent = result.scalar_one_or_none()
                    if parent:
                        parent_id = parent.id
                    else:
                        errors.append(
                            ImportError(row=idx + 1, field="parent_code", message="Parent category not found", data=row.to_dict())
                        )
                        continue

                # Check existing
                existing = None
                if code and not pd.isna(code):
                    result = await db.execute(
                        select(Category).where(Category.code == str(code), Category.business_id == business_id)
                    )
                    existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(name)
                        existing.description = str(description) if description and not pd.isna(description) else None
                        existing.parent_id = parent_id
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="code", message="Category already exists", data=row.to_dict()))
                else:
                    # Calculate level
                    level = 0
                    if parent_id:
                        result = await db.execute(select(Category).where(Category.id == parent_id))
                        parent = result.scalar_one()
                        level = parent.level + 1

                    category = Category(
                        business_id=business_id,
                        code=str(code) if code and not pd.isna(code) else None,
                        name=str(name),
                        description=str(description) if description and not pd.isna(description) else None,
                        parent_id=parent_id,
                        level=level,
                    )
                    db.add(category)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_sources(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        for idx, row in df.iterrows():
            try:
                code = row.get("code")
                name = row.get("name")
                contact_info = row.get("contact_info")

                if pd.isna(name):
                    errors.append(ImportError(row=idx + 1, field="name", message="Name is required", data=row.to_dict()))
                    continue

                existing = None
                if code and not pd.isna(code):
                    result = await db.execute(
                        select(Source).where(Source.code == str(code), Source.business_id == business_id)
                    )
                    existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(name)
                        existing.contact_info = contact_info if not pd.isna(contact_info) else None
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="code", message="Source already exists", data=row.to_dict()))
                else:
                    source = Source(
                        business_id=business_id,
                        code=str(code) if code and not pd.isna(code) else None,
                        name=str(name),
                        contact_info=contact_info if not pd.isna(contact_info) else None,
                    )
                    db.add(source)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_product_types(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        for idx, row in df.iterrows():
            try:
                code = row.get("code")
                name = row.get("name")
                attributes = row.get("attributes")

                if pd.isna(name):
                    errors.append(ImportError(row=idx + 1, field="name", message="Name is required", data=row.to_dict()))
                    continue

                existing = None
                if code and not pd.isna(code):
                    result = await db.execute(
                        select(ProductType).where(ProductType.code == str(code), ProductType.business_id == business_id)
                    )
                    existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(name)
                        existing.attributes = attributes if not pd.isna(attributes) else None
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="code", message="Product type already exists", data=row.to_dict()))
                else:
                    product_type = ProductType(
                        business_id=business_id,
                        code=str(code) if code and not pd.isna(code) else None,
                        name=str(name),
                        attributes=attributes if not pd.isna(attributes) else None,
                    )
                    db.add(product_type)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_products(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        # Pre-load lookup data
        categories = {c.code: c.id for c in (await db.execute(select(Category).where(Category.business_id == business_id))).scalars() if c.code}
        sources = {s.code: s.id for s in (await db.execute(select(Source).where(Source.business_id == business_id))).scalars() if s.code}
        types = {t.code: t.id for t in (await db.execute(select(ProductType).where(ProductType.business_id == business_id))).scalars() if t.code}

        for idx, row in df.iterrows():
            try:
                sku = row.get("sku")
                name = row.get("name")

                if pd.isna(sku) or pd.isna(name):
                    errors.append(ImportError(row=idx + 1, field="sku/name", message="SKU and name are required", data=row.to_dict()))
                    continue

                # Look up foreign keys
                category_id = None
                if row.get("category_code") and not pd.isna(row.get("category_code")):
                    category_id = categories.get(str(row.get("category_code")))

                source_id = None
                if row.get("source_code") and not pd.isna(row.get("source_code")):
                    source_id = sources.get(str(row.get("source_code")))

                type_id = None
                if row.get("type_code") and not pd.isna(row.get("type_code")):
                    type_id = types.get(str(row.get("type_code")))

                # Check existing
                result = await db.execute(
                    select(Product).where(Product.sku == str(sku), Product.business_id == business_id)
                )
                existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(name)
                        existing.description = str(row.get("description")) if row.get("description") and not pd.isna(row.get("description")) else None
                        existing.category_id = category_id
                        existing.source_id = source_id
                        existing.type_id = type_id
                        existing.barcode = str(row.get("barcode")) if row.get("barcode") and not pd.isna(row.get("barcode")) else None
                        existing.brand = str(row.get("brand")) if row.get("brand") and not pd.isna(row.get("brand")) else None
                        existing.unit_of_measure = str(row.get("unit_of_measure")) if row.get("unit_of_measure") and not pd.isna(row.get("unit_of_measure")) else None
                        existing.weight = Decimal(str(row.get("weight"))) if row.get("weight") and not pd.isna(row.get("weight")) else None
                        existing.cost_price = Decimal(str(row.get("cost_price"))) if row.get("cost_price") and not pd.isna(row.get("cost_price")) else None
                        existing.sale_price = Decimal(str(row.get("sale_price"))) if row.get("sale_price") and not pd.isna(row.get("sale_price")) else None
                        existing.currency = str(row.get("currency")) if row.get("currency") and not pd.isna(row.get("currency")) else "USD"
                        existing.status = str(row.get("status")) if row.get("status") and not pd.isna(row.get("status")) else "active"
                        existing.tags = row.get("tags") if row.get("tags") and not pd.isna(row.get("tags")) else None
                        existing.attributes = row.get("attributes") if row.get("attributes") and not pd.isna(row.get("attributes")) else None
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="sku", message="Product already exists", data=row.to_dict()))
                else:
                    product = Product(
                        business_id=business_id,
                        sku=str(sku),
                        name=str(name),
                        description=str(row.get("description")) if row.get("description") and not pd.isna(row.get("description")) else None,
                        category_id=category_id,
                        source_id=source_id,
                        type_id=type_id,
                        barcode=str(row.get("barcode")) if row.get("barcode") and not pd.isna(row.get("barcode")) else None,
                        brand=str(row.get("brand")) if row.get("brand") and not pd.isna(row.get("brand")) else None,
                        unit_of_measure=str(row.get("unit_of_measure")) if row.get("unit_of_measure") and not pd.isna(row.get("unit_of_measure")) else None,
                        weight=Decimal(str(row.get("weight"))) if row.get("weight") and not pd.isna(row.get("weight")) else None,
                        cost_price=Decimal(str(row.get("cost_price"))) if row.get("cost_price") and not pd.isna(row.get("cost_price")) else None,
                        sale_price=Decimal(str(row.get("sale_price"))) if row.get("sale_price") and not pd.isna(row.get("sale_price")) else None,
                        currency=str(row.get("currency")) if row.get("currency") and not pd.isna(row.get("currency")) else "USD",
                        status=str(row.get("status")) if row.get("status") and not pd.isna(row.get("status")) else "active",
                        tags=row.get("tags") if row.get("tags") and not pd.isna(row.get("tags")) else None,
                        attributes=row.get("attributes") if row.get("attributes") and not pd.isna(row.get("attributes")) else None,
                    )
                    db.add(product)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_variations(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        # Get product SKUs for this business
        products = {p.sku: p.id for p in (await db.execute(
            select(Product).where(Product.business_id == business_id)
        )).scalars()}

        for idx, row in df.iterrows():
            try:
                product_sku = row.get("product_sku")
                sku = row.get("sku")
                attributes = row.get("attributes")

                if pd.isna(product_sku) or pd.isna(sku) or pd.isna(attributes):
                    errors.append(ImportError(row=idx + 1, field="product_sku/sku/attributes", message="Required fields missing", data=row.to_dict()))
                    continue

                product_id = products.get(str(product_sku))
                if not product_id:
                    errors.append(ImportError(row=idx + 1, field="product_sku", message="Product not found", data=row.to_dict()))
                    continue

                # Check existing
                result = await db.execute(select(ProductVariation).where(ProductVariation.sku == str(sku)))
                existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(row.get("name")) if row.get("name") and not pd.isna(row.get("name")) else None
                        existing.attributes = attributes
                        existing.barcode = str(row.get("barcode")) if row.get("barcode") and not pd.isna(row.get("barcode")) else None
                        existing.cost_price = Decimal(str(row.get("cost_price"))) if row.get("cost_price") and not pd.isna(row.get("cost_price")) else None
                        existing.sale_price = Decimal(str(row.get("sale_price"))) if row.get("sale_price") and not pd.isna(row.get("sale_price")) else None
                        existing.weight = Decimal(str(row.get("weight"))) if row.get("weight") and not pd.isna(row.get("weight")) else None
                        existing.status = str(row.get("status")) if row.get("status") and not pd.isna(row.get("status")) else "active"
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="sku", message="Variation already exists", data=row.to_dict()))
                else:
                    variation = ProductVariation(
                        product_id=product_id,
                        sku=str(sku),
                        name=str(row.get("name")) if row.get("name") and not pd.isna(row.get("name")) else None,
                        attributes=attributes,
                        barcode=str(row.get("barcode")) if row.get("barcode") and not pd.isna(row.get("barcode")) else None,
                        cost_price=Decimal(str(row.get("cost_price"))) if row.get("cost_price") and not pd.isna(row.get("cost_price")) else None,
                        sale_price=Decimal(str(row.get("sale_price"))) if row.get("sale_price") and not pd.isna(row.get("sale_price")) else None,
                        weight=Decimal(str(row.get("weight"))) if row.get("weight") and not pd.isna(row.get("weight")) else None,
                        status=str(row.get("status")) if row.get("status") and not pd.isna(row.get("status")) else "active",
                    )
                    db.add(variation)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_warehouses(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        for idx, row in df.iterrows():
            try:
                code = row.get("code")
                name = row.get("name")
                address = row.get("address")
                is_default = row.get("is_default", False)

                if pd.isna(name):
                    errors.append(ImportError(row=idx + 1, field="name", message="Name is required", data=row.to_dict()))
                    continue

                existing = None
                if code and not pd.isna(code):
                    result = await db.execute(
                        select(Warehouse).where(Warehouse.code == str(code), Warehouse.business_id == business_id)
                    )
                    existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.name = str(name)
                        existing.address = str(address) if address and not pd.isna(address) else None
                        existing.is_default = bool(is_default)
                        if is_default:
                            await db.execute(
                                Warehouse.__table__.update()
                                .where(Warehouse.business_id == business_id, Warehouse.is_default == True, Warehouse.id != existing.id)
                                .values(is_default=False)
                            )
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, field="code", message="Warehouse already exists", data=row.to_dict()))
                else:
                    warehouse = Warehouse(
                        business_id=business_id,
                        code=str(code) if code and not pd.isna(code) else None,
                        name=str(name),
                        address=str(address) if address and not pd.isna(address) else None,
                        is_default=bool(is_default),
                    )
                    db.add(warehouse)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )

    @classmethod
    async def _import_inventory(
        cls,
        db: AsyncSession,
        df: pd.DataFrame,
        business_id: int,
        update_existing: bool,
    ) -> ImportResponse:
        errors = []
        imported = 0
        updated = 0

        # Get lookups
        products = {p.sku: p.id for p in (await db.execute(
            select(Product).where(Product.business_id == business_id)
        )).scalars()}
        variations = {v.sku: v.id for v in (await db.execute(
            select(ProductVariation).join(Product).where(Product.business_id == business_id)
        )).scalars()}
        warehouses = {w.code: w.id for w in (await db.execute(
            select(Warehouse).where(Warehouse.business_id == business_id)
        )).scalars() if w.code}

        for idx, row in df.iterrows():
            try:
                product_sku = row.get("product_sku")
                variation_sku = row.get("variation_sku")
                warehouse_code = row.get("warehouse_code")
                quantity = row.get("quantity", 0)
                location_code = row.get("location_code")

                if pd.isna(product_sku) or pd.isna(warehouse_code):
                    errors.append(ImportError(row=idx + 1, field="product_sku/warehouse_code", message="Required fields missing", data=row.to_dict()))
                    continue

                product_id = products.get(str(product_sku))
                if not product_id:
                    errors.append(ImportError(row=idx + 1, field="product_sku", message="Product not found", data=row.to_dict()))
                    continue

                warehouse_id = warehouses.get(str(warehouse_code))
                if not warehouse_id:
                    errors.append(ImportError(row=idx + 1, field="warehouse_code", message="Warehouse not found", data=row.to_dict()))
                    continue

                variation_id = None
                if variation_sku and not pd.isna(variation_sku):
                    variation_id = variations.get(str(variation_sku))
                    if not variation_id:
                        errors.append(ImportError(row=idx + 1, field="variation_sku", message="Variation not found", data=row.to_dict()))
                        continue

                # Check existing
                query = select(Inventory).where(
                    Inventory.product_id == product_id,
                    Inventory.variation_id == variation_id,
                    Inventory.warehouse_id == warehouse_id,
                    Inventory.location_code == (str(location_code) if location_code and not pd.isna(location_code) else None),
                )
                result = await db.execute(query)
                existing = result.scalar_one_or_none()

                if existing:
                    if update_existing:
                        existing.quantity = int(quantity) if not pd.isna(quantity) else 0
                        existing.reserved_quantity = int(row.get("reserved_quantity", 0)) if not pd.isna(row.get("reserved_quantity")) else 0
                        updated += 1
                    else:
                        errors.append(ImportError(row=idx + 1, message="Inventory already exists", data=row.to_dict()))
                else:
                    inventory = Inventory(
                        product_id=product_id,
                        variation_id=variation_id,
                        warehouse_id=warehouse_id,
                        quantity=int(quantity) if not pd.isna(quantity) else 0,
                        reserved_quantity=int(row.get("reserved_quantity", 0)) if not pd.isna(row.get("reserved_quantity")) else 0,
                        location_code=str(location_code) if location_code and not pd.isna(location_code) else None,
                    )
                    db.add(inventory)
                    imported += 1

            except Exception as e:
                errors.append(ImportError(row=idx + 1, message=str(e), data=row.to_dict()))

        await db.commit()
        return ImportResponse(
            success=len(errors) == 0,
            imported_count=imported,
            updated_count=updated,
            error_count=len(errors),
            errors=errors,
        )