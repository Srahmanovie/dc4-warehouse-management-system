from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import Optional
import os
import uuid
import shutil
from pathlib import Path
from PIL import Image

from app.api.deps import get_current_business, get_db
from app.config import settings
from app.models.product import Product, ProductVariation
from app.models.image import ProductImage
from app.schemas.image import ProductImageCreate, ProductImageResponse
from app.services.embedding_service import EmbeddingService

router = APIRouter(prefix="/images", tags=["Images"])


@router.post("/upload", response_model=ProductImageResponse, status_code=status.HTTP_201_CREATED)
async def upload_image(
    product_id: int = Form(...),
    variation_id: Optional[int] = Form(None),
    is_primary: bool = Form(False),
    file: UploadFile = File(...),
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    embedding_service: EmbeddingService = Depends(),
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

    # Verify variation if provided
    if variation_id:
        result = await db.execute(
            select(ProductVariation)
            .join(Product)
            .where(ProductVariation.id == variation_id, Product.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Variation not found",
            )

    # Validate file
    ext = Path(file.filename).suffix.lower().lstrip(".")
    if ext not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type not allowed. Allowed: {', '.join(settings.allowed_extensions)}",
        )

    # Read file content
    content = await file.read()
    if len(content) > settings.max_file_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Max size: {settings.max_file_size} bytes",
        )

    # Save file
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = settings.upload_dir / filename
    with open(file_path, "wb") as f:
        f.write(content)

    # Verify it's a valid image
    try:
        with Image.open(file_path) as img:
            img.verify()
    except Exception:
        file_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file",
        )

    # Generate embedding
    embedding = await embedding_service.generate_embedding(file_path)

    # If this is primary, unset other primary images
    if is_primary:
        if variation_id:
            await db.execute(
                ProductImage.__table__.update()
                .where(ProductImage.variation_id == variation_id, ProductImage.is_primary == True)
                .values(is_primary=False)
            )
        else:
            await db.execute(
                ProductImage.__table__.update()
                .where(ProductImage.product_id == product_id, ProductImage.is_primary == True)
                .values(is_primary=False)
            )

    # Get next sort order
    result = await db.execute(
        select(func.max(ProductImage.sort_order))
        .where(
            ProductImage.product_id == product_id,
            ProductImage.variation_id == variation_id,
        )
    )
    max_sort = result.scalar() or 0

    # Create image record
    image = ProductImage(
        product_id=product_id,
        variation_id=variation_id,
        image_path=str(file_path),
        image_url=f"/uploads/images/{filename}",
        is_primary=is_primary,
        sort_order=max_sort + 1,
        embedding=embedding,
    )
    db.add(image)
    await db.commit()
    await db.refresh(image)
    return image


@router.get("/product/{product_id}", response_model=list[ProductImageResponse])
async def list_product_images(
    product_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    variation_id: Optional[int] = None,
):
    result = await db.execute(
        select(Product).where(Product.id == product_id, Product.business_id == business.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    query = select(ProductImage).where(ProductImage.product_id == product_id)
    if variation_id:
        query = query.where(ProductImage.variation_id == variation_id)
    else:
        query = query.where(ProductImage.variation_id.is_(None))

    result = await db.execute(query.order_by(ProductImage.sort_order))
    return result.scalars().all()


@router.patch("/{image_id}", response_model=ProductImageResponse)
async def update_image(
    image_id: int,
    is_primary: Optional[bool] = None,
    sort_order: Optional[int] = None,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductImage)
        .join(Product)
        .where(ProductImage.id == image_id, Product.business_id == business.id)
    )
    image = result.scalar_one_or_none()
    if not image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found",
        )

    if is_primary is not None and is_primary:
        if image.variation_id:
            await db.execute(
                ProductImage.__table__.update()
                .where(
                    ProductImage.variation_id == image.variation_id,
                    ProductImage.is_primary == True,
                    ProductImage.id != image_id,
                )
                .values(is_primary=False)
            )
        else:
            await db.execute(
                ProductImage.__table__.update()
                .where(
                    ProductImage.product_id == image.product_id,
                    ProductImage.variation_id.is_(None),
                    ProductImage.is_primary == True,
                    ProductImage.id != image_id,
                )
                .values(is_primary=False)
            )
        image.is_primary = True

    if sort_order is not None:
        image.sort_order = sort_order

    await db.commit()
    await db.refresh(image)
    return image


@router.delete("/{image_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image(
    image_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductImage)
        .join(Product)
        .where(ProductImage.id == image_id, Product.business_id == business.id)
    )
    image = result.scalar_one_or_none()
    if not image:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Image not found",
        )

    # Delete file
    try:
        Path(image.image_path).unlink(missing_ok=True)
    except Exception:
        pass

    await db.delete(image)
    await db.commit()