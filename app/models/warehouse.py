from datetime import datetime
from sqlalchemy import String, Text, ForeignKey, Index, Integer, DateTime, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_default: Mapped[bool] = mapped_column(default=False, nullable=False)

    # Relationships
    business: Mapped["Business"] = relationship("Business", back_populates="warehouses")
    inventory: Mapped[list["Inventory"]] = relationship(
        "Inventory", back_populates="warehouse", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_warehouses_business_code", "business_id", "code", unique=True),
        Index("ix_warehouses_business_default", "business_id", "is_default"),
    )

    def __repr__(self) -> str:
        return f"<Warehouse(id={self.id}, name='{self.name}', code='{self.code}')>"


class Inventory(Base):
    __tablename__ = "inventory"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variation_id: Mapped[int | None] = mapped_column(
        ForeignKey("product_variations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    warehouse_id: Mapped[int] = mapped_column(
        ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    location_code: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    last_counted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="inventory")
    variation: Mapped["ProductVariation | None"] = relationship(
        "ProductVariation", back_populates="inventory"
    )
    warehouse: Mapped["Warehouse"] = relationship("Warehouse", back_populates="inventory")

    __table_args__ = (
        UniqueConstraint(
            "product_id", "variation_id", "warehouse_id", "location_code",
            name="uq_inventory_location"
        ),
        Index("ix_inventory_product_warehouse", "product_id", "warehouse_id"),
        Index("ix_inventory_variation_warehouse", "variation_id", "warehouse_id"),
    )

    @property
    def available_quantity(self) -> int:
        return self.quantity - self.reserved_quantity

    def __repr__(self) -> str:
        return f"<Inventory(product_id={self.product_id}, warehouse_id={self.warehouse_id}, qty={self.quantity})>"