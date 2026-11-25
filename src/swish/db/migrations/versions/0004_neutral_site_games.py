"""neutral-site games

Revision ID: 0004
Revises: 0003
Create Date: 2026-11-25 23:51:53.147512
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "games",
        sa.Column("is_neutral_site", sa.Boolean(), server_default="false", nullable=False),
        schema="stats",
    )
    op.alter_column(
        "games", "home_franchise_id", existing_type=sa.INTEGER(), nullable=True, schema="stats"
    )
    op.alter_column(
        "games", "away_franchise_id", existing_type=sa.INTEGER(), nullable=True, schema="stats"
    )
    op.create_check_constraint(
        "home_known_unless_neutral",
        "games",
        "is_neutral_site OR (home_franchise_id IS NOT NULL AND away_franchise_id IS NOT NULL)",
        schema="stats",
    )


def downgrade() -> None:
    op.drop_constraint("ck_games_home_known_unless_neutral", "games", schema="stats")
    op.execute("DELETE FROM stats.games WHERE is_neutral_site")
    op.alter_column(
        "games", "away_franchise_id", existing_type=sa.INTEGER(), nullable=False, schema="stats"
    )
    op.alter_column(
        "games", "home_franchise_id", existing_type=sa.INTEGER(), nullable=False, schema="stats"
    )
    op.drop_column("games", "is_neutral_site", schema="stats")
