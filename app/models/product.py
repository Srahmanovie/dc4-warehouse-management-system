from datetime import datetime
from sqlalchemy import (
    String,
    Text,
    ForeignKey,
    Index,
    JSON,
    DECIMAL,
    ARRAY,
    DateTime,
    func,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_id: Mapped[int | None] = mapped_column(
        ForeignKey("sources.id", ondelete="SET NULL"), nullable=True, index=True
    )
    type_id: Mapped[int | None] = mapped_column(
        ForeignKey("product_types.id", ondelete="SET NULL"), nullable=True, index=True
    )
    barcode: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    brand: Mapped[str | None] = mapped_column(String(255), nullable=True)
    unit_of_measure: Mapped[str | None] = mapped_column(String(50), nullable=True)
    weight: Mapped[float | None] = mapped_column(DECIMAL(10, 3), nullable=True)
    dimensions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    cost_price: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    sale_price: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), default="USD", nullable=False)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, index=True
    )
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    attributes: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    business: Mapped["Business"] = relationship("Business", back_populates="products")
    category: Mapped["Category | None"] = relationship("Category", back_populates="products")
    source: Mapped["Source | None"] = relationship("Source", back_populates="products")
    type: Mapped["ProductType | None"] = relationship("ProductType", back_populates="products")
    variations: Mapped[list["ProductVariation"]] = relationship(
        "ProductVariation", back_populates="product", cascade="all, delete-orphan"
    )
    images: Mapped[list["ProductImage"]] = relationship(
        "ProductImage", back_populates="product", cascade="all, delete-orphan"
    )
    inventory: Mapped[list["Inventory"]] = relationship(
        "Inventory", back_populates="product", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_products_business_status", "business_id", "status"),
        Index("ix_products_business_category", "business_id", "category_id"),
        Index("ix_products_business_source", "business_id", "source_id"),
        Index("ix_products_business_type", "business_id", "type_id"),
    )

    def __repr__(self) -> str:
        return f"<Product(id={self.id}, sku='{self.sku}', name='{self.name}')>"


class ProductVariation(Base):
    __tablename__ = "product_variations"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    name: Mapped[str | None] = mapped_column(String(500), nullable=True)
    attributes: Mapped[dict] = mapped_column(JSON, nullable=False)
    barcode: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    cost_price: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    sale_price: Mapped[float | None] = mapped_column(DECIMAL(12, 2), nullable=True)
    weight: Mapped[float | None] = mapped_column(DECIMAL(10, 3), nullable=True)
    dimensions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="variations")
    images: Mapped[list["ProductImage"]] = relationship(
        "ProductImage", back_populates="variation", cascade="all, delete-orphan"
    )
    inventory: Mapped[list["Inventory"]] = relationship(
        "Inventory", back_populates="variation", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("ix_variations_product_status", "product_id", "status"),
    )

    def __repr__(self) -> str:
        return f"<ProductVariation(id={self.id}, sku='{self.sku}', attributes={self.attributes})>"