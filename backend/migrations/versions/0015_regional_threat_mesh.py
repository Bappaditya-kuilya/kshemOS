"""Regional threat mesh table.

Revision ID: 0015_regional_threat_mesh
Revises: 0014_money_trail_cases
Create Date: 2026-12-05
"""

from alembic import op
import sqlalchemy as sa


revision = "0015_regional_threat_mesh"
down_revision = "0014_money_trail_cases"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "regional_threat_mesh",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("region", sa.String(length=100), nullable=False),
        sa.Column("threat_level", sa.String(length=32), nullable=False),
        sa.Column("indicator_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sources", sa.JSON(), nullable=True),
    )
    op.create_index(
        "ix_regional_threat_mesh_region",
        "regional_threat_mesh",
        ["region"],
    )


def downgrade():
    op.drop_index(
        "ix_regional_threat_mesh_region",
        table_name="regional_threat_mesh",
    )
    op.drop_table("regional_threat_mesh")
