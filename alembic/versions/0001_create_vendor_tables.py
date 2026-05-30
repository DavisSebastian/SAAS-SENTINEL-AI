"""create vendor tables

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "vendors",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("category", sa.String(100), nullable=True),
        sa.Column("website", sa.String(500), nullable=True),
        sa.Column("status_page_url", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    op.create_table(
        "vendor_criticality",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("gen_random_uuid()")),
        sa.Column("vendor_id", UUID(as_uuid=True), sa.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("level", sa.String(20), nullable=False),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("confidence", sa.Float, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("level IN ('critical', 'high', 'medium', 'low')", name="chk_level"),
        sa.CheckConstraint("source IN ('manual_override', 'observed_usage', 'heuristic')", name="chk_source"),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="chk_confidence"),
        sa.UniqueConstraint("vendor_id", name="uq_vendor_criticality"),
    )

    op.create_table(
        "vendor_dependencies",
        sa.Column("vendor_id", UUID(as_uuid=True), sa.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False),
        sa.Column("depends_on_id", UUID(as_uuid=True), sa.ForeignKey("vendors.id", ondelete="CASCADE"), nullable=False),
        sa.PrimaryKeyConstraint("vendor_id", "depends_on_id"),
        sa.CheckConstraint("vendor_id != depends_on_id", name="chk_no_self_dependency"),
    )


def downgrade() -> None:
    op.drop_table("vendor_dependencies")
    op.drop_table("vendor_criticality")
    op.drop_table("vendors")
