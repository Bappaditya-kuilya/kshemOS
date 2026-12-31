"""Fraud graph occurrence table.

Revision ID: 0013_fraud_graph_occ
Revises: 0012_dpdp_retention_ledger
Create Date: 2026-12-03
"""

from alembic import op
import sqlalchemy as sa


revision = "0013_fraud_graph_occ"
down_revision = "0012_dpdp_retention_ledger"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "fraud_graph_occ",
        sa.Column("id", sa.String(length=64), primary_key=True),
        sa.Column("occurrence_id", sa.String(length=128), nullable=False),
        sa.Column("node_a", sa.String(length=128), nullable=False),
        sa.Column("node_b", sa.String(length=128), nullable=False),
        sa.Column("risk_score", sa.Float(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=64), nullable=True),
    )
    op.create_index(
        "ix_fraud_graph_occ_occurrence_id",
        "fraud_graph_occ",
        ["occurrence_id"],
    )


def downgrade():
    op.drop_index(
        "ix_fraud_graph_occ_occurrence_id",
        table_name="fraud_graph_occ",
    )
    op.drop_table("fraud_graph_occ")
