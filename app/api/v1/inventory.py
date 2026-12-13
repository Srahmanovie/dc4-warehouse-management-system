from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload
from typing import Optional

from app.api.deps import get_current_business, get_db
from app.models.warehouse import Warehouse, Inventory
from app.models.product import Product, ProductVariation
from app.schemas.inventory import InventoryCreate, InventoryUpdate, InventoryResponse

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.post("", response_model=InventoryResponse, status_code=status.HTTP_201_CREATED)
async def create_inventory(
    data: InventoryCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    # Verify product exists
    result = await db.execute(
        select(Product).where(Product.id == data.product_id, Product.business_id == business.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product not found",
        )

    # Verify variation if provided
    if data.variation_id:
        result = await db.execute(
            select(ProductVariation)
            .join(Product)
            .where(ProductVariation.id == data.variation_id, Product.business_id == business.id)
        )
        if not result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Variation not found",
            )

    # Verify warehouse exists
    result = await db.execute(
        select(Warehouse).where(Warehouse.id == data.warehouse_id, Warehouse.business_id == business.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    # Check for existing inventory at same location
    result = await db.execute(
        select(Inventory).where(
            Inventory.product_id == data.product_id,
            Inventory.variation_id == data.variation_id,
            Inventory.warehouse_id == data.warehouse_id,
            Inventory.location_code == data.location_code,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inventory already exists for this product/variation at this location",
        )

    inventory = Inventory(**data.model_dump())
    db.add(inventory)
    await db.commit()
    await db.refresh(inventory)
    return inventory


@router.get("", response_model=list[InventoryResponse])
async def list_inventory(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    product_id: Optional[int] = None,
    variation_id: Optional[int] = None,
    warehouse_id: Optional[int] = None,
    low_stock: Optional[bool] = None,
    skip: int = 0,
    limit: int = 100,
):
    query = (
        select(Inventory)
        .join(Warehouse)
        .where(Warehouse.business_id == business.id)
        .options(selectinload(Inventory.warehouse), selectinload(Inventory.product), selectinload(Inventory.variation))
    )

    if product_id:
        query = query.where(Inventory.product_id == product_id)
    if variation_id:
        query = query.where(Inventory.variation_id == variation_id)
    if warehouse_id:
        query = query.where(Inventory.warehouse_id == warehouse_id)
    if low_stock:
        query = query.where(Inventory.quantity - Inventory.reserved_quantity <= 10)

    result = await db.execute(query.offset(skip).limit(limit).order_by(Inventory.updated_at.desc()))
    return result.scalars().all()


@router.get("/summary")
async def get_inventory_summary(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    warehouse_id: Optional[int] = None,
):
    query = (
        select(
            func.count(Inventory.id).label("total_items"),
            func.sum(Inventory.quantity).label("total_quantity"),
            func.sum(Inventory.reserved_quantity).label("total_reserved"),
            func.sum(Inventory.quantity - Inventory.reserved_quantity).label("total_available"),
            func.count(Inventory.id).filter(Inventory.quantity - Inventory.reserved_quantity <= 0).label("out_of_stock"),
            func.count(Inventory.id).filter(
                and_(Inventory.quantity - Inventory.reserved_quantity > 0, Inventory.quantity - Inventory.reserved_quantity <= 10)
            ).label("low_stock"),
        )
        .join(Warehouse)
        .where(Warehouse.business_id == business.id)
    )

    if warehouse_id:
        query = query.where(Inventory.warehouse_id == warehouse_id)

    result = await db.execute(query)
    row = result.one()

    return {
        "total_items": row.total_items or 0,
        "total_quantity": row.total_quantity or 0,
        "total_reserved": row.total_reserved or 0,
        "total_available": row.total_available or 0,
        "out_of_stock": row.out_of_stock or 0,
        "low_stock": row.low_stock or 0,
    }


@router.get("/{inventory_id}", response_model=InventoryResponse)
async def get_inventory(
    inventory_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Inventory)
        .join(Warehouse)
        .where(Inventory.id == inventory_id, Warehouse.business_id == business.id)
        .options(selectinload(Inventory.warehouse), selectinload(Inventory.product), selectinload(Inventory.variation))
    )
    inventory = result.scalar_one_or_none()
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found",
        )
    return inventory


@router.patch("/{inventory_id}", response_model=InventoryResponse)
async def update_inventory(
    inventory_id: int,
    data: InventoryUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Inventory)
        .join(Warehouse)
        .where(Inventory.id == inventory_id, Warehouse.business_id == business.id)
    )
    inventory = result.scalar_one_or_none()
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found",
        )

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(inventory, field, value)

    await db.commit()
    await db.refresh(inventory)
    return inventory


@router.post("/adjust", response_model=InventoryResponse)
async def adjust_inventory(
    product_id: int,
    warehouse_id: int,
    quantity_change: int,
    variation_id: Optional[int] = None,
    location_code: Optional[str] = None,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    query = select(Inventory).join(Warehouse).where(
        Inventory.product_id == product_id,
        Inventory.warehouse_id == warehouse_id,
        Warehouse.business_id == business.id,
    )

    if variation_id:
        query = query.where(Inventory.variation_id == variation_id)
    else:
        query = query.where(Inventory.variation_id.is_(None))

    if location_code:
        query = query.where(Inventory.location_code == location_code)

    result = await db.execute(query)
    inventory = result.scalar_one_or_none()

    if not inventory:
        # Create new inventory record
        inventory = Inventory(
            product_id=product_id,
            variation_id=variation_id,
            warehouse_id=warehouse_id,
            quantity=max(0, quantity_change),
            location_code=location_code,
        )
        db.add(inventory)
    else:
        new_quantity = inventory.quantity + quantity_change
        if new_quantity < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Insufficient inventory",
            )
        inventory.quantity = new_quantity

    await db.commit()
    await db.refresh(inventory)
    return inventory


@router.delete("/{inventory_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_inventory(
    inventory_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Inventory)
        .join(Warehouse)
        .where(Inventory.id == inventory_id, Warehouse.business_id == business.id)
    )
    inventory = result.scalar_one_or_none()
    if not inventory:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Inventory not found",
        )

    await db.delete(inventory)
    await db.commit()