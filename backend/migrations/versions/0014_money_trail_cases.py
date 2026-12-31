"""Money trail cases table.

Revision ID: 0014_money_trail_cases
Revises: 0013_fraud_graph_occ
Create Date: 2026-12-04
"""

from alembic import op
import sqlalchemy as sa


revision = "0014_money_trail_cases"
down_revision = "0013_fraud_graph_occ"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "money_trail_cases",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("case_id", sa.String(length=128), nullable=False),
        sa.Column("report_id", sa.String(length=128), nullable=True),
        sa.Column("mule_account", sa.String(length=64), nullable=False),
        sa.Column("amount", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="open"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_money_trail_cases_case_id",
        "money_trail_cases",
        ["case_id"],
    )


def downgrade():
    op.drop_index(
        "ix_money_trail_cases_case_id",
        table_name="money_trail_cases",
    )
    op.drop_table("money_trail_cases")
