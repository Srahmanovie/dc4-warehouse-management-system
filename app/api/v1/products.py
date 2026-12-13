from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, and_, text
from sqlalchemy.orm import selectinload
from typing import Optional
from decimal import Decimal
import math

from app.api.deps import get_current_business, get_db
from app.models.product import Product, ProductVariation
from app.models.category import Category
from app.models.source import Source
from app.models.product_type import ProductType
from app.models.image import ProductImage
from app.models.warehouse import Inventory
from app.schemas.product import (
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductDetailResponse,
    ProductListResponse,
    ProductVariationCreate,
    ProductVariationUpdate,
    ProductVariationResponse,
)
from app.services.search_service import SearchService

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
async def create_product(
    data: ProductCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Check SKU uniqueness
    result = await db.execute(
        select(Product).where(Product.sku == data.sku, Product.business_id == business.id)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Product with SKU '{data.sku}' already exists",
        )

    # Verify foreign keys
    if data.category_id:
        result = await db.execute(
            select(Category).where(Category.id == data.category_id, Category.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )

    if data.source_id:
        result = await db.execute(
            select(Source).where(Source.id == data.source_id, Source.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Source not found",
            )

    if data.type_id:
        result = await db.execute(
            select(ProductType).where(ProductType.id == data.type_id, ProductType.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product type not found",
            )

    product = Product(**data.model_dump(), business_id=business.id)
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


@router.get("", response_model=ProductListResponse)
async def list_products(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    search_service: SearchService = Depends(),
    q: Optional[str] = Query(None, description="Search query"),
    category_id: Optional[int] = None,
    source_id: Optional[int] = None,
    type_id: Optional[int] = None,
    status: Optional[str] = Query(None, pattern="^(active|discontinued|draft|all)$"),
    min_price: Optional[Decimal] = None,
    max_price: Optional[Decimal] = None,
    has_images: Optional[bool] = None,
    in_stock: Optional[bool] = None,
    warehouse_id: Optional[int] = None,
    tags: Optional[list[str]] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    sort_by: Optional[str] = Query(None, pattern="^(name|sku|sale_price|created_at|updated_at)$"),
    sort_order: str = Query("asc", pattern="^(asc|desc)$"),
):
    # Build search request
    from app.schemas.search import SearchRequest
    search_request = SearchRequest(
        query=q,
        business_id=business.id,
        category_id=category_id,
        source_id=source_id,
        type_id=type_id,
        status=status,
        min_price=min_price,
        max_price=max_price,
        has_images=has_images,
        in_stock=in_stock,
        warehouse_id=warehouse_id,
        tags=tags,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    return await search_service.search_products(db, search_request)


@router.get("/{product_id}", response_model=ProductDetailResponse)
async def get_product(
    product_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product)
        .options(
            selectinload(Product.category),
            selectinload(Product.source),
            selectinload(Product.type),
            selectinload(Product.variations),
            selectinload(Product.images),
            selectinload(Product.inventory).selectinload(Inventory.warehouse),
        )
        .where(Product.id == product_id, Product.business_id == business.id)
    )
    product = result.unique().scalar_one_or_none()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )
    return product


@router.patch("/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: int,
    data: ProductUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.business_id == business.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    # Check SKU uniqueness
    if "sku" in update_data:
        result = await db.execute(
            select(Product).where(
                Product.sku == update_data["sku"],
                Product.business_id == business.id,
                Product.id != product_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with SKU '{update_data['sku']}' already exists",
            )

    # Verify foreign keys
    if "category_id" in update_data and update_data["category_id"]:
        result = await db.execute(
            select(Category).where(Category.id == update_data["category_id"], Category.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category not found",
            )

    if "source_id" in update_data and update_data["source_id"]:
        result = await db.execute(
            select(Source).where(Source.id == update_data["source_id"], Source.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Source not found",
            )

    if "type_id" in update_data and update_data["type_id"]:
        result = await db.execute(
            select(ProductType).where(ProductType.id == update_data["type_id"], ProductType.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Product type not found",
            )

    for field, value in update_data.items():
        setattr(product, field, value)

    await db.commit()
    await db.refresh(product)
    return product


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product(
    product_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.business_id == business.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    await db.delete(product)
    await db.commit()


# Product Variations
@router.post("/{product_id}/variations", response_model=ProductVariationResponse, status_code=status.HTTP_201_CREATED)
async def create_variation(
    product_id: int,
    data: ProductVariationCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Verify product exists
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.business_id == business.id)
    )
    product = result.scalar_one_or_none()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    # Check SKU uniqueness
    result = await db.execute(
        select(ProductVariation).where(ProductVariation.sku == data.sku)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Variation with SKU '{data.sku}' already exists",
        )

    variation = ProductVariation(**data.model_dump(), product_id=product_id)
    db.add(variation)
    await db.commit()
    await db.refresh(variation)
    return variation


@router.get("/{product_id}/variations", response_model=list[ProductVariationResponse])
async def list_variations(
    product_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    status_filter: Optional[str] = Query(None, pattern="^(active|discontinued|draft)$"),
):
    # Verify product exists
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.business_id == business.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    query = select(ProductVariation).where(ProductVariation.product_id == product_id)
    if status_filter:
        query = query.where(ProductVariation.status == status_filter)

    result = await db.execute(query.order_by(ProductVariation.sku))
    return result.scalars().all()


@router.patch("/variations/{variation_id}", response_model=ProductVariationResponse)
async def update_variation(
    variation_id: int,
    data: ProductVariationUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductVariation)
        .join(Product)
        .where(ProductVariation.id == variation_id, Product.business_id == business.id)
    )
    variation = result.scalar_one_or_none()
    if not variation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variation not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    if "sku" in update_data:
        result = await db.execute(
            select(ProductVariation).where(
                ProductVariation.sku == update_data["sku"],
                ProductVariation.id != variation_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Variation with SKU '{update_data['sku']}' already exists",
            )

    for field, value in update_data.items():
        setattr(variation, field, value)

    await db.commit()
    await db.refresh(variation)
    return variation


@router.delete("/variations/{variation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_variation(
    variation_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductVariation)
        .join(Product)
        .where(ProductVariation.id == variation_id, Product.business_id == business.id)
    )
    variation = result.scalar_one_or_none()
    if not variation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Variation not found",
        )

    await db.delete(variation)
    await db.commit()