"""assets: roster snapshots

Revision ID: 0009
Revises: 0008
Create Date: 2026-11-26 00:35:42.981277
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS assets")
    op.create_table(
        "roster_snapshots",
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("franchise_id", sa.Integer(), nullable=False),
        sa.Column("roster_status", sa.Text(), nullable=False),
        sa.Column("how_acquired", sa.Text(), nullable=True),
        sa.Column("jersey", sa.Text(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_roster_snapshots_quality_flag"),
        ),
        sa.CheckConstraint(
            "roster_status IN ('standard', 'two_way')",
            name=op.f("ck_roster_snapshots_roster_status"),
        ),
        sa.ForeignKeyConstraint(
            ["franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_roster_snapshots_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_roster_snapshots_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_roster_snapshots_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_roster_snapshots_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_roster_snapshots_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("as_of", "player_id", name=op.f("pk_roster_snapshots")),
        schema="assets",
    )
    op.create_index(
        "ix_roster_snapshots_team",
        "roster_snapshots",
        ["as_of", "franchise_id"],
        unique=False,
        schema="assets",
    )


def downgrade() -> None:
    op.drop_index("ix_roster_snapshots_team", table_name="roster_snapshots", schema="assets")
    op.drop_table("roster_snapshots", schema="assets")
    op.execute("DROP SCHEMA IF EXISTS assets CASCADE")
