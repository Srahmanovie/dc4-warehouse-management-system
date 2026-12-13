from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_current_business, get_db
from app.models.product_type import ProductType
from app.schemas.product_type import ProductTypeCreate, ProductTypeUpdate, ProductTypeResponse

router = APIRouter(prefix="/product-types", tags=["Product Types"])


@router.post("", response_model=ProductTypeResponse, status_code=status.HTTP_201_CREATED)
async def create_product_type(
    data: ProductTypeCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    if data.code:
        result = await db.execute(
            select(ProductType).where(ProductType.code == data.code, ProductType.business_id == business.id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product type with code '{data.code}' already exists",
            )

    product_type = ProductType(**data.model_dump(), business_id=business.id)
    db.add(product_type)
    await db.commit()
    await db.refresh(product_type)
    return product_type


@router.get("", response_model=list[ProductTypeResponse])
async def list_product_types(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    result = await db.execute(
        select(ProductType)
        .where(ProductType.business_id == business.id)
        .offset(skip)
        .limit(limit)
        .order_by(ProductType.name)
    )
    return result.scalars().all()


@router.get("/{type_id}", response_model=ProductTypeResponse)
async def get_product_type(
    type_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductType).where(ProductType.id == type_id, ProductType.business_id == business.id)
    )
    product_type = result.scalar_one_or_none()
    if not product_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product type not found",
        )
    return product_type


@router.patch("/{type_id}", response_model=ProductTypeResponse)
async def update_product_type(
    type_id: int,
    data: ProductTypeUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductType).where(ProductType.id == type_id, ProductType.business_id == business.id)
    )
    product_type = result.scalar_one_or_none()
    if not product_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product type not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    if "code" in update_data and update_data["code"]:
        result = await db.execute(
            select(ProductType).where(
                ProductType.code == update_data["code"],
                ProductType.business_id == business.id,
                ProductType.id != type_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product type with code '{update_data['code']}' already exists",
            )

    for field, value in update_data.items():
        setattr(product_type, field, value)

    await db.commit()
    await db.refresh(product_type)
    return product_type


@router.delete("/{type_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_product_type(
    type_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ProductType).where(ProductType.id == type_id, ProductType.business_id == business.id)
    )
    product_type = result.scalar_one_or_none()
    if not product_type:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product type not found",
        )

    await db.delete(product_type)
    await db.commit()