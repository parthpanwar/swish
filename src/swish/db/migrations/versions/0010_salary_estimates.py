"""assumption layer: rookie scale, salary estimates

Revision ID: 0010
Revises: 0009
Create Date: 2026-11-26 00:40:22.605456
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "rookie_scale",
        sa.Column("draft_year", sa.SmallInteger(), nullable=False),
        sa.Column("pick", sa.SmallInteger(), nullable=False),
        sa.Column("contract_year", sa.SmallInteger(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("salary_120pct", sa.BigInteger(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "contract_year BETWEEN 1 AND 4", name=op.f("ck_rookie_scale_contract_year")
        ),
        sa.CheckConstraint("pick BETWEEN 1 AND 30", name=op.f("ck_rookie_scale_pick")),
        sa.ForeignKeyConstraint(
            ["season_id"], ["ref.seasons.season_id"], name=op.f("fk_rookie_scale_season_id_seasons")
        ),
        sa.PrimaryKeyConstraint(
            "draft_year", "pick", "contract_year", name=op.f("pk_rookie_scale")
        ),
        schema="finance",
    )
    op.create_table(
        "salary_estimates",
        sa.Column("contract_year_id", sa.Integer(), nullable=False),
        sa.Column("method", sa.Text(), nullable=False),
        sa.Column("estimate_usd", sa.BigInteger(), nullable=False),
        sa.Column("low_usd", sa.BigInteger(), nullable=False),
        sa.Column("high_usd", sa.BigInteger(), nullable=False),
        sa.Column("basis", sa.Text(), nullable=False),
        sa.Column("assumption_version", sa.Text(), nullable=False),
        sa.Column(
            "built_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint(
            "method IN ('observed_exact', 'observed_rounded', 'rookie_scale', 'reported_total_split', 'two_way_excluded')",
            name=op.f("ck_salary_estimates_method"),
        ),
        sa.CheckConstraint(
            "low_usd <= estimate_usd AND estimate_usd <= high_usd",
            name=op.f("ck_salary_estimates_ordered"),
        ),
        sa.ForeignKeyConstraint(
            ["contract_year_id"],
            ["finance.contract_years.contract_year_id"],
            name=op.f("fk_salary_estimates_contract_year_id_contract_years"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("contract_year_id", name=op.f("pk_salary_estimates")),
        schema="finance",
    )


def downgrade() -> None:
    op.drop_table("salary_estimates", schema="finance")
    op.drop_table("rookie_scale", schema="finance")
