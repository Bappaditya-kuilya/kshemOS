"""API key inventory table.

Revision ID: 0011_api_key_inventory
Revises: 0010_impersonation_cases
Create Date: 2026-12-01
"""

from alembic import op
import sqlalchemy as sa


revision = "0011_api_key_inventory"
down_revision = "0010_impersonation_cases"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "api_key_inventory",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("key_name", sa.String(length=128), nullable=False),
        sa.Column("key_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="1"),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade():
    op.drop_table("api_key_inventory")
