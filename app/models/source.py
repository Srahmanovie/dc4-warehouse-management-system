from sqlalchemy import String, Text, ForeignKey, Index, JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.database import Base


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    code: Mapped[str | None] = mapped_column(String(50), nullable=True, index=True)
    contact_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # Relationships
    business: Mapped["Business"] = relationship("Business", back_populates="sources")
    products: Mapped[list["Product"]] = relationship("Product", back_populates="source")

    __table_args__ = (
        Index("ix_sources_business_code", "business_id", "code", unique=True),
    )

    def __repr__(self) -> str:
        return f"<Source(id={self.id}, name='{self.name}', code='{self.code}')>"