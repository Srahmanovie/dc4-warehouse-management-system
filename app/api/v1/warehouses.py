from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.api.deps import get_current_business, get_db
from app.models.warehouse import Warehouse
from app.schemas.warehouse import WarehouseCreate, WarehouseUpdate, WarehouseResponse

router = APIRouter(prefix="/warehouses", tags=["Warehouses"])


@router.post("", response_model=WarehouseResponse, status_code=status.HTTP_201_CREATED)
async def create_warehouse(
    data: WarehouseCreate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    if data.code:
        result = await db.execute(
            select(Warehouse).where(Warehouse.code == data.code, Warehouse.business_id == business.id)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Warehouse with code '{data.code}' already exists",
            )

    # If setting as default, unset other defaults
    if data.is_default:
        await db.execute(
            Warehouse.__table__.update()
            .where(Warehouse.business_id == business.id, Warehouse.is_default == True)
            .values(is_default=False)
        )

    warehouse = Warehouse(**data.model_dump(), business_id=business.id)
    db.add(warehouse)
    await db.commit()
    await db.refresh(warehouse)
    return warehouse


@router.get("", response_model=list[WarehouseResponse])
async def list_warehouses(
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
):
    result = await db.execute(
        select(Warehouse)
        .where(Warehouse.business_id == business.id)
        .offset(skip)
        .limit(limit)
        .order_by(Warehouse.name)
    )
    return result.scalars().all()


@router.get("/{warehouse_id}", response_model=WarehouseResponse)
async def get_warehouse(
    warehouse_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Warehouse).where(Warehouse.id == warehouse_id, Warehouse.business_id == business.id)
    )
    warehouse = result.scalar_one_or_none()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )
    return warehouse


@router.patch("/{warehouse_id}", response_model=WarehouseResponse)
async def update_warehouse(
    warehouse_id: int,
    data: WarehouseUpdate,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Warehouse).where(Warehouse.id == warehouse_id, Warehouse.business_id == business.id)
    )
    warehouse = result.scalar_one_or_none()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    update_data = data.model_dump(exclude_unset=True)

    if "code" in update_data and update_data["code"]:
        result = await db.execute(
            select(Warehouse).where(
                Warehouse.code == update_data["code"],
                Warehouse.business_id == business.id,
                Warehouse.id != warehouse_id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Warehouse with code '{update_data['code']}' already exists",
            )

    if "is_default" in update_data and update_data["is_default"]:
        await db.execute(
            Warehouse.__table__.update()
            .where(Warehouse.business_id == business.id, Warehouse.is_default == True, Warehouse.id != warehouse_id)
            .values(is_default=False)
        )

    for field, value in update_data.items():
        setattr(warehouse, field, value)

    await db.commit()
    await db.refresh(warehouse)
    return warehouse


@router.delete("/{warehouse_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_warehouse(
    warehouse_id: int,
    business: Business = Depends(get_current_business),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Warehouse).where(Warehouse.id == warehouse_id, Warehouse.business_id == business.id)
    )
    warehouse = result.scalar_one_or_none()
    if not warehouse:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Warehouse not found",
        )

    await db.delete(warehouse)
    await db.commit()