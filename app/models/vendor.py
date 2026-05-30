import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Vendor(Base):
    __tablename__ = "vendors"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status_page_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    criticality: Mapped["VendorCriticality"] = relationship(  # noqa: F821
        "VendorCriticality",
        back_populates="vendor",
        cascade="all, delete-orphan",
        uselist=False,
    )
    dependencies: Mapped[list["VendorDependency"]] = relationship(  # noqa: F821
        "VendorDependency",
        foreign_keys="VendorDependency.vendor_id",
        back_populates="vendor",
        cascade="all, delete-orphan",
    )
    dependents: Mapped[list["VendorDependency"]] = relationship(  # noqa: F821
        "VendorDependency",
        foreign_keys="VendorDependency.depends_on_id",
        back_populates="depends_on",
        cascade="all, delete-orphan",
    )
