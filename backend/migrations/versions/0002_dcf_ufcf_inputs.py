"""Add explicit unlevered free cash flow inputs to financial snapshots.

Revision ID: 0002_dcf_ufcf_inputs
Revises: 0001_baseline
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_dcf_ufcf_inputs"
down_revision: Union[str, None] = "0001_baseline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "financial_snapshots",
        sa.Column("tax_rate", sa.Float(), nullable=False, server_default=sa.text("0.25")),
    )
    op.add_column(
        "financial_snapshots",
        sa.Column("annual_depreciation_amortization", sa.Float(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "financial_snapshots",
        sa.Column("annual_capex", sa.Float(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "financial_snapshots",
        sa.Column("annual_change_in_nwc", sa.Float(), nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_column("financial_snapshots", "annual_change_in_nwc")
    op.drop_column("financial_snapshots", "annual_capex")
    op.drop_column("financial_snapshots", "annual_depreciation_amortization")
    op.drop_column("financial_snapshots", "tax_rate")
