"""DPDP retention ledger table.

Revision ID: 0012_dpdp_retention_ledger
Revises: 0011_api_key_inventory
Create Date: 2026-12-02
"""

from alembic import op
import sqlalchemy as sa


revision = "0012_dpdp_retention_ledger"
down_revision = "0011_api_key_inventory"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "dpdp_retention_ledger",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("record_id", sa.String(length=128), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("scheduled_purge_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("purged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="retained"),
    )
    op.create_index(
        "ix_dpdp_retention_ledger_record_id",
        "dpdp_retention_ledger",
        ["record_id"],
    )


def downgrade():
    op.drop_index(
        "ix_dpdp_retention_ledger_record_id",
        table_name="dpdp_retention_ledger",
    )
    op.drop_table("dpdp_retention_ledger")
