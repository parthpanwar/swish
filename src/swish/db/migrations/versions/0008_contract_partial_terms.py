"""contracts: partly-known terms

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-26 00:27:52.677010
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0008"
down_revision: str | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "contract_years", sa.Column("salary_precision", sa.Text(), nullable=True), schema="finance"
    )
    op.add_column(
        "contract_years", sa.Column("option_decision", sa.Text(), nullable=True), schema="finance"
    )
    op.alter_column(
        "contract_years", "base_salary", existing_type=sa.BIGINT(), nullable=True, schema="finance"
    )
    op.alter_column(
        "contract_years", "cap_hit", existing_type=sa.BIGINT(), nullable=True, schema="finance"
    )
    op.add_column(
        "player_contracts",
        sa.Column("reported_total_value", sa.BigInteger(), nullable=True),
        schema="finance",
    )
    op.add_column(
        "player_contracts",
        sa.Column("term_known", sa.Boolean(), server_default="true", nullable=False),
        schema="finance",
    )
    op.alter_column(
        "player_contracts", "signed_date", existing_type=sa.DATE(), nullable=True, schema="finance"
    )
    op.alter_column(
        "player_contracts",
        "recorded_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        nullable=True,
        schema="finance",
    )
    op.drop_constraint("ck_contract_years_option_type", "contract_years", schema="finance")
    op.create_check_constraint(
        "option_type",
        "contract_years",
        "option_type IN ('none', 'unknown', 'player', 'team', 'early_termination', 'player_or_team')",
        schema="finance",
    )
    op.create_check_constraint(
        "option_decision",
        "contract_years",
        "option_decision IS NULL OR option_decision IN ('exercised', 'declined', 'pending')",
        schema="finance",
    )
    op.create_check_constraint(
        "precision_with_salary",
        "contract_years",
        "(base_salary IS NULL) = (salary_precision IS NULL)",
        schema="finance",
    )
    op.create_check_constraint(
        "salary_precision",
        "contract_years",
        "salary_precision IS NULL OR salary_precision IN ('exact', 'rounded')",
        schema="finance",
    )


def downgrade() -> None:
    op.execute("DELETE FROM finance.contract_years WHERE base_salary IS NULL OR cap_hit IS NULL")
    op.execute(
        "DELETE FROM finance.player_contracts WHERE signed_date IS NULL OR recorded_at IS NULL"
    )
    for name in ("salary_precision", "precision_with_salary", "option_decision", "option_type"):
        op.drop_constraint(f"ck_contract_years_{name}", "contract_years", schema="finance")
    op.create_check_constraint(
        "option_type",
        "contract_years",
        "option_type IN ('none', 'player', 'team', 'early_termination')",
        schema="finance",
    )
    op.alter_column(
        "player_contracts",
        "recorded_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        nullable=False,
        schema="finance",
    )
    op.alter_column(
        "player_contracts", "signed_date", existing_type=sa.DATE(), nullable=False, schema="finance"
    )
    op.drop_column("player_contracts", "term_known", schema="finance")
    op.drop_column("player_contracts", "reported_total_value", schema="finance")
    op.alter_column(
        "contract_years", "cap_hit", existing_type=sa.BIGINT(), nullable=False, schema="finance"
    )
    op.alter_column(
        "contract_years", "base_salary", existing_type=sa.BIGINT(), nullable=False, schema="finance"
    )
    op.drop_column("contract_years", "option_decision", schema="finance")
    op.drop_column("contract_years", "salary_precision", schema="finance")
