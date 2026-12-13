from datetime import datetime
from sqlalchemy import String, ForeignKey, Index, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.database import Base


class ProductImage(Base):
    __tablename__ = "product_images"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variation_id: Mapped[int | None] = mapped_column(
        ForeignKey("product_variations.id", ondelete="CASCADE"), nullable=True, index=True
    )
    image_path: Mapped[str] = mapped_column(String(500), nullable=False)
    image_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_primary: Mapped[bool] = mapped_column(default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(default=0, nullable=False)
    embedding: Mapped[list[float] | None] = mapped_column(Vector(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="images")
    variation: Mapped["ProductVariation | None"] = relationship(
        "ProductVariation", back_populates="images"
    )

    __table_args__ = (
        Index("ix_images_product_primary", "product_id", "is_primary"),
        Index("ix_images_variation_primary", "variation_id", "is_primary"),
    )

    def __repr__(self) -> str:
        return f"<ProductImage(id={self.id}, product_id={self.product_id}, path='{self.image_path}')>"