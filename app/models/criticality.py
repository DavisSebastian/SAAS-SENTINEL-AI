import uuid
from datetime import datetime

from sqlalchemy import String, Float, DateTime, ForeignKey, func, CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class VendorCriticality(Base):
    __tablename__ = "vendor_criticality"
    __table_args__ = (
        CheckConstraint("level IN ('critical', 'high', 'medium', 'low')", name="chk_level"),
        CheckConstraint("source IN ('manual_override', 'observed_usage', 'heuristic')", name="chk_source"),
        CheckConstraint("confidence BETWEEN 0 AND 1", name="chk_confidence"),
        UniqueConstraint("vendor_id", name="uq_vendor_criticality"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False)
    level: Mapped[str] = mapped_column(String(20), nullable=False)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    vendor: Mapped["Vendor"] = relationship("Vendor", back_populates="criticality")  # noqa: F821
