from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import Optional
from app.api.deps import get_current_business, get_db
from app.models.category import Category
from app.schemas.category import CategoryCreate, CategoryUpdate, CategoryResponse, CategoryTreeResponse

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: CategoryCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Verify parent exists if provided
    if data.parent_id:
        result = await db.execute(
            select(Category).where(Category.id == data.parent_id, Category.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Parent category not found",
            )

    # Check code uniqueness within business
    if data.code:
        result = await db.execute(
            select(Category).where(Category.code == data.code, Category.business_id == business.id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with code '{data.code}' already exists in this business",
            )

    # Calculate level
    level = 0
    if data.parent_id:
        result = await db.execute(select(Category).where(Category.id == data.parent_id))
        parent = result.scalar_one()
        level = parent.level + 1

    category = Category(**data.model_dump(), business_id=business.id, level=level)
    db.add(category)
    await db.commit()
    await db.refresh(category)
    return category


@router.get("", response_model=list[CategoryResponse])
async def list_categories(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    parent_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
):
    query = select(Category).where(Category.business_id == business.id)
    if parent_id is not None:
        query = query.where(Category.parent_id == parent_id)
    else:
        query = query.where(Category.parent_id.is_(None))

    result = await db.execute(query.offset(skip).limit(limit).order_by(Category.name))
    return result.scalars().all()


@router.get("/tree", response_model=list[CategoryTreeResponse])
async def get_category_tree(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Get all categories for this business
    result = await db.execute(
        select(Category)
        .where(Category.business_id == business.id)
        .order_by(Category.level, Category.name)
    )
    categories = result.scalars().all()

    # Build tree
    cat_dict = {c.id: CategoryTreeResponse.model_validate(c, from_attributes=True) for c in categories}
    roots = []

    for cat in cat_dict.values():
        if cat.parent_id and cat.parent_id in cat_dict:
            cat_dict[cat.parent_id].children.append(cat)
        else:
            roots.append(cat)

    return roots


@router.get("/{category_id}", response_model=CategoryResponse)
async def get_category(
    category_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Category).where(Category.id == category_id, Category.business_id == business.id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )
    return category


@router.patch("/{category_id}", response_model=CategoryResponse)
async def update_category(
    category_id: int,
    data: CategoryUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Category).where(Category.id == category_id, Category.business_id == business.id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    # Verify parent exists and prevent circular reference
    if "parent_id" in update_data and update_data["parent_id"]:
        if update_data["parent_id"] == category_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category cannot be its own parent",
            )
        result = await db.execute(
            select(Category).where(Category.id == update_data["parent_id"], Category.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Parent category not found",
            )

    # Check code uniqueness
    if "code" in update_data and update_data["code"]:
        result = await db.execute(
            select(Category).where(
                Category.code == update_data["code"],
                Category.business_id == business.id,
                Category.id != category_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with code '{update_data['code']}' already exists",
            )

    for field, value in update_data.items():
        setattr(category, field, value)

    await db.commit()
    await db.refresh(category)
    return category


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Category).where(Category.id == category_id, Category.business_id == business.id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Category not found",
        )

    # Check for children
    result = await db.execute(
        select(Category).where(Category.parent_id == category_id)
    )
    if result.scalars().first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category with children. Move or delete children first.",
        )

    await db.delete(category)
    await db.commit()