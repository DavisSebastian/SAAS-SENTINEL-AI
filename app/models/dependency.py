import uuid

from sqlalchemy import ForeignKey, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class VendorDependency(Base):
    __tablename__ = "vendor_dependencies"
    __table_args__ = (
        CheckConstraint("vendor_id != depends_on_id", name="chk_no_self_dependency"),
    )

    vendor_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), primary_key=True)
    depends_on_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("vendors.id", ondelete="CASCADE"), primary_key=True)

    vendor: Mapped["Vendor"] = relationship("Vendor", foreign_keys=[vendor_id], back_populates="dependencies")  # noqa: F821
    depends_on: Mapped["Vendor"] = relationship("Vendor", foreign_keys=[depends_on_id], back_populates="dependents")  # noqa: F821
