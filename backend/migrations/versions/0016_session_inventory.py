"""Session inventory table.

Revision ID: 0016_session_inventory
Revises: 0015_regional_threat_mesh
Create Date: 2026-12-06
"""

from alembic import op
import sqlalchemy as sa


revision = "0016_session_inventory"
down_revision = "0015_regional_threat_mesh"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "session_inventory",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("session_id", sa.String(length=128), nullable=False),
        sa.Column("officer_badge", sa.String(length=64), nullable=False),
        sa.Column("region", sa.String(length=100), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_active_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="active"),
    )
    op.create_index(
        "ix_session_inventory_session_id",
        "session_inventory",
        ["session_id"],
    )


def downgrade():
    op.drop_index(
        "ix_session_inventory_session_id",
        table_name="session_inventory",
    )
    op.drop_table("session_inventory")
