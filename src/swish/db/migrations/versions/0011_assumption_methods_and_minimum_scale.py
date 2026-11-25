"""assumption layer: minimum salary scale and new assumption methods

Revision ID: 0011
Revises: 0010
Create Date: 2026-11-26 01:54:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0011"
down_revision: str | None = "0010"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "minimum_scale",
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("years_of_service", sa.SmallInteger(), nullable=False),
        sa.Column("salary_usd", sa.BigInteger(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "years_of_service BETWEEN 0 AND 10",
            name=op.f("ck_minimum_scale_years_of_service"),
        ),
        sa.CheckConstraint("salary_usd > 0", name=op.f("ck_minimum_scale_positive_salary")),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_minimum_scale_season_id_seasons"),
        ),
        sa.PrimaryKeyConstraint("season_id", "years_of_service", name=op.f("pk_minimum_scale")),
        schema="finance",
    )
    op.drop_constraint(
        op.f("ck_salary_estimates_method"),
        "salary_estimates",
        schema="finance",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_salary_estimates_method"),
        "salary_estimates",
        "method IN ('observed_exact', 'observed_rounded', 'rookie_scale', "
        "'reported_total_split', 'two_way_excluded', 'max_salary', "
        "'minimum_scale', 'incentive_split')",
        schema="finance",
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_salary_estimates_method"),
        "salary_estimates",
        schema="finance",
        type_="check",
    )
    op.create_check_constraint(
        op.f("ck_salary_estimates_method"),
        "salary_estimates",
        "method IN ('observed_exact', 'observed_rounded', 'rookie_scale', 'reported_total_split', 'two_way_excluded')",
        schema="finance",
    )
    op.drop_table("minimum_scale", schema="finance")
