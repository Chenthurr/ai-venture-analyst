"""Baseline for the schema that was previously created at application startup.

Existing tables are adopted without destructive changes; missing tables are
created. This does not reconcile column-level drift in an existing database.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _tables() -> set[str]:
    return set(sa.inspect(op.get_bind()).get_table_names())


def upgrade() -> None:
    if "users" not in _tables():
        op.create_table(
            "users",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("email", sa.String(), nullable=False),
            sa.Column("hashed_password", sa.String(), nullable=False),
            sa.Column("full_name", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("email"),
        )
    user_indexes = {item["name"] for item in sa.inspect(op.get_bind()).get_indexes("users")}
    if "ix_users_email" not in user_indexes:
        op.create_index("ix_users_email", "users", ["email"], unique=False)

    if "projects" not in _tables():
        op.create_table(
            "projects",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("owner_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("company_name", sa.String(), nullable=False),
            sa.Column("industry", sa.String(), nullable=True),
            sa.Column("country", sa.String(), nullable=True),
            sa.Column("stage", sa.String(), nullable=True),
            sa.Column("founders", sa.String(), nullable=True),
            sa.Column("one_liner", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.Column("updated_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["owner_id"], ["users.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    if "documents" not in _tables():
        op.create_table(
            "documents",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("filename", sa.String(), nullable=False),
            sa.Column("file_path", sa.String(), nullable=False),
            sa.Column("file_type", sa.String(), nullable=False),
            sa.Column("doc_category", sa.String(), nullable=True),
            sa.Column("extracted_text", sa.Text(), nullable=True),
            sa.Column("extracted_tables", sa.JSON(), nullable=True),
            sa.Column("summary", sa.Text(), nullable=True),
            sa.Column("status", sa.String(), nullable=True),
            sa.Column("error_message", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    if "document_chunks" not in _tables():
        op.create_table(
            "document_chunks",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("document_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("chunk_index", sa.Integer(), nullable=False),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("embedding", sa.JSON(), nullable=True),
            sa.ForeignKeyConstraint(["document_id"], ["documents.id"]),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    if "financial_snapshots" not in _tables():
        op.create_table(
            "financial_snapshots",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("label", sa.String(), nullable=True),
            sa.Column("monthly_revenue", sa.Float(), nullable=True),
            sa.Column("monthly_cogs", sa.Float(), nullable=True),
            sa.Column("monthly_operating_expenses", sa.Float(), nullable=True),
            sa.Column("cash_balance", sa.Float(), nullable=True),
            sa.Column("new_customers_this_month", sa.Integer(), nullable=True),
            sa.Column("total_customers", sa.Integer(), nullable=True),
            sa.Column("churned_customers_this_month", sa.Integer(), nullable=True),
            sa.Column("sales_marketing_spend", sa.Float(), nullable=True),
            sa.Column("avg_revenue_per_account", sa.Float(), nullable=True),
            sa.Column("avg_price_per_unit", sa.Float(), nullable=True),
            sa.Column("avg_variable_cost_per_unit", sa.Float(), nullable=True),
            sa.Column("fixed_costs_monthly", sa.Float(), nullable=True),
            sa.Column("projected_annual_growth_rate", sa.Float(), nullable=True),
            sa.Column("discount_rate", sa.Float(), nullable=True),
            sa.Column("exit_multiple_revenue", sa.Float(), nullable=True),
            sa.Column("years_to_exit", sa.Integer(), nullable=True),
            sa.Column("anticipated_roi", sa.Float(), nullable=True),
            sa.Column("investment_amount_requested", sa.Float(), nullable=True),
            sa.Column("industry_revenue_multiple", sa.Float(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
            sa.PrimaryKeyConstraint("id"),
        )
    if "analysis_reports" not in _tables():
        op.create_table(
            "analysis_reports",
            sa.Column("id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("project_id", postgresql.UUID(as_uuid=False), nullable=False),
            sa.Column("executive_summary", sa.Text(), nullable=True),
            sa.Column("swot", sa.JSON(), nullable=True),
            sa.Column("scores", sa.JSON(), nullable=True),
            sa.Column("risk_scores", sa.JSON(), nullable=True),
            sa.Column("investment_memo", sa.Text(), nullable=True),
            sa.Column("citations", sa.JSON(), nullable=True),
            sa.Column("financial_metrics", sa.JSON(), nullable=True),
            sa.Column("valuation", sa.JSON(), nullable=True),
            sa.Column("model_used", sa.String(), nullable=True),
            sa.Column("created_at", sa.DateTime(), nullable=True),
            sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
            sa.PrimaryKeyConstraint("id"),
        )


def downgrade() -> None:
    # The baseline may adopt pre-existing user tables. Never drop them here.
    pass
