import time
from typing import Optional
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, text, cast
from sqlalchemy.orm import selectinload
from pgvector.sqlalchemy import Vector

from app.models.product import Product, ProductVariation
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.image import ProductImage
from app.models.warehouse import Inventory, Warehouse
from app.schemas.search import SearchRequest, SearchResponse, SearchResultItem


class SearchService:
    async def search_products(
        self,
        db: AsyncSession,
        request: SearchRequest,
    ) -> SearchResponse:
        start_time = time.time()

        # Base query with joins for related data
        base_query = (
            select(
                Product.id,
                Product.sku,
                Product.name,
                Product.sale_price,
                Product.currency,
                Product.status,
                Category.name.label("category_name"),
                Source.name.label("source_name"),
                ProductType.name.label("type_name"),
                ProductImage.image_url.label("primary_image"),
            )
            .select_from(Product)
            .outerjoin(Category, Product.category_id == Category.id)
            .outerjoin(Source, Product.source_id == Source.id)
            .outerjoin(ProductType, Product.type_id == ProductType.id)
            .outerjoin(
                ProductImage,
                and_(
                    ProductImage.product_id == Product.id,
                    ProductImage.variation_id.is_(None),
                    ProductImage.is_primary == True,
                ),
            )
            .where(Product.business_id == request.business_id)
        )

        # Apply filters
        conditions = []

        if request.query:
            # Full-text search
            search_vector = func.to_tsvector(
                "english",
                func.coalesce(Product.name, "") + " " + func.coalesce(Product.description, "") + " " + Product.sku,
            )
            search_query = func.plainto_tsquery("english", request.query)
            conditions.append(search_vector.op("@@")(search_query))

        if request.category_id:
            conditions.append(Product.category_id == request.category_id)

        if request.source_id:
            conditions.append(Product.source_id == request.source_id)

        if request.type_id:
            conditions.append(Product.type_id == request.type_id)

        if request.status and request.status != "all":
            conditions.append(Product.status == request.status)

        if request.min_price is not None:
            conditions.append(Product.sale_price >= request.min_price)

        if request.max_price is not None:
            conditions.append(Product.sale_price <= request.max_price)

        if request.has_images is not None:
            if request.has_images:
                conditions.append(
                    select(ProductImage.id)
                    .where(
                        ProductImage.product_id == Product.id,
                        ProductImage.variation_id.is_(None),
                    )
                    .exists()
                )
            else:
                conditions.append(
                    ~select(ProductImage.id)
                    .where(
                        ProductImage.product_id == Product.id,
                        ProductImage.variation_id.is_(None),
                    )
                    .exists()
                )

        if request.in_stock is not None:
            if request.in_stock:
                # Check if product or any variation has inventory > reserved
                subquery = (
                    select(Inventory.id)
                    .where(
                        or_(
                            and_(
                                Inventory.product_id == Product.id,
                                Inventory.variation_id.is_(None),
                            ),
                            and_(
                                Inventory.product_id == Product.id,
                                Inventory.variation_id.in_(
                                    select(ProductVariation.id).where(
                                        ProductVariation.product_id == Product.id
                                    )
                                ),
                            ),
                        ),
                        Inventory.quantity > Inventory.reserved_quantity,
                    )
                )
                if request.warehouse_id:
                    subquery = subquery.where(Inventory.warehouse_id == request.warehouse_id)
                conditions.append(subquery.exists())
            else:
                # Out of stock
                subquery = (
                    select(Inventory.id)
                    .where(
                        or_(
                            and_(
                                Inventory.product_id == Product.id,
                                Inventory.variation_id.is_(None),
                            ),
                            and_(
                                Inventory.product_id == Product.id,
                                Inventory.variation_id.in_(
                                    select(ProductVariation.id).where(
                                        ProductVariation.product_id == Product.id
                                    )
                                ),
                            ),
                        ),
                        Inventory.quantity > Inventory.reserved_quantity,
                    )
                )
                if request.warehouse_id:
                    subquery = subquery.where(Inventory.warehouse_id == request.warehouse_id)
                conditions.append(~subquery.exists())

        if request.tags:
            conditions.append(Product.tags.op("&&")(request.tags))

        if conditions:
            base_query = base_query.where(and_(*conditions))

        # Count total
        count_query = select(func.count()).select_from(base_query.subquery())
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Apply sorting
        sort_column = getattr(Product, request.sort_by, Product.created_at) if request.sort_by else Product.created_at
        if request.sort_order == "desc":
            base_query = base_query.order_by(sort_column.desc())
        else:
            base_query = base_query.order_by(sort_column.asc())

        # Apply pagination
        offset = (request.page - 1) * request.page_size
        base_query = base_query.offset(offset).limit(request.page_size)

        # Execute
        result = await db.execute(base_query)
        rows = result.all()

        # Build response items
        items = [
            SearchResultItem(
                id=row.id,
                sku=row.sku,
                name=row.name,
                category_name=row.category_name,
                source_name=row.source_name,
                type_name=row.type_name,
                sale_price=row.sale_price,
                currency=row.currency,
                status=row.status,
                primary_image=row.primary_image,
            )
            for row in rows
        ]

        query_time_ms = (time.time() - start_time) * 1000
        total_pages = math.ceil(total / request.page_size) if request.page_size > 0 else 0

        return SearchResponse(
            items=items,
            total=total,
            page=request.page,
            page_size=request.page_size,
            total_pages=total_pages,
            query_time_ms=query_time_ms,
        )

    async def search_by_image(
        self,
        db: AsyncSession,
        embedding: list[float],
        business_id: int,
        threshold: float = 0.7,
        limit: int = 10,
    ) -> list[SearchResultItem]:
        """Search products by image embedding similarity."""
        query = (
            select(
                Product.id,
                Product.sku,
                Product.name,
                Product.sale_price,
                Product.currency,
                Product.status,
                Category.name.label("category_name"),
                Source.name.label("source_name"),
                ProductType.name.label("type_name"),
                ProductImage.image_url.label("primary_image"),
                (1 - ProductImage.embedding.cosine_distance(cast(embedding, Vector(512)))).label("similarity"),
            )
            .select_from(ProductImage)
            .join(Product, ProductImage.product_id == Product.id)
            .outerjoin(Category, Product.category_id == Category.id)
            .outerjoin(Source, Product.source_id == Source.id)
            .outerjoin(ProductType, Product.type_id == ProductType.id)
            .where(
                Product.business_id == business_id,
                ProductImage.embedding.is_not(None),
                ProductImage.variation_id.is_(None),
                ProductImage.is_primary == True,
            )
            .order_by(ProductImage.embedding.cosine_distance(cast(embedding, Vector(512))))
            .limit(limit)
        )

        result = await db.execute(query)
        rows = result.all()

        return [
            SearchResultItem(
                id=row.id,
                sku=row.sku,
                name=row.name,
                category_name=row.category_name,
                source_name=row.source_name,
                type_name=row.type_name,
                sale_price=row.sale_price,
                currency=row.currency,
                status=row.status,
                primary_image=row.primary_image,
                similarity_score=float(row.similarity),
            )
            for row in rows
            if row.similarity >= threshold
        ]