"""ref and raw_meta schemas

Revision ID: 0001
Revises:
Create Date: 2026-11-25 22:54:10.182455
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SOURCES = [
    (1, "nba_stats", "NBA Stats (via nba_api)", "https://www.nba.com/stats/"),
    (2, "sportsdataverse", "SportsDataverse data releases", "https://github.com/sportsdataverse"),
    (3, "pbpstats_local", "pbpstats package, run locally on stored play-by-play", None),
    (4, "curated", "Hand-curated files in data/curated with per-row citations", None),
    (5, "swish_derived", "Deterministic SWISH transforms", None),
]


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS ref")
    op.execute("CREATE SCHEMA IF NOT EXISTS raw_meta")
    # Needed for exclusion constraints that mix equality on scalars with range overlap.
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "franchises",
        sa.Column("franchise_id", sa.Integer(), nullable=False),
        sa.Column("nba_team_id", sa.BigInteger(), nullable=True),
        sa.Column("canonical_name", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("franchise_id", name=op.f("pk_franchises")),
        sa.UniqueConstraint("nba_team_id", name=op.f("uq_franchises_nba_team_id")),
        schema="ref",
    )
    op.create_table(
        "seasons",
        sa.Column("season_id", sa.SmallInteger(), autoincrement=False, nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=True),
        sa.Column("end_date", sa.Date(), nullable=True),
        sa.Column("regular_season_games", sa.SmallInteger(), nullable=True),
        sa.Column("cba_version", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("season_id", name=op.f("pk_seasons")),
        sa.UniqueConstraint("label", name=op.f("uq_seasons_label")),
        schema="ref",
    )
    op.create_table(
        "sources",
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("source_key", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("homepage", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("source_id", name=op.f("pk_sources")),
        sa.UniqueConstraint("source_key", name=op.f("uq_sources_source_key")),
        schema="ref",
    )
    op.create_table(
        "ingestion_runs",
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("job", sa.Text(), nullable=False),
        sa.Column("partition_key", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column(
            "params", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column("code_version", sa.Text(), nullable=True),
        sa.Column("n_requests", sa.Integer(), server_default="0", nullable=False),
        sa.Column("n_rows", sa.Integer(), server_default="0", nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_ingestion_runs_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_ingestion_runs")),
        schema="raw_meta",
    )
    op.create_table(
        "watermarks",
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False),
        sa.Column("partition_key", sa.Text(), nullable=False),
        sa.Column("last_success_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_event_date", sa.Date(), nullable=True),
        sa.Column("finalized", sa.Boolean(), server_default="false", nullable=False),
        sa.ForeignKeyConstraint(
            ["source_id"], ["ref.sources.source_id"], name=op.f("fk_watermarks_source_id_sources")
        ),
        sa.PrimaryKeyConstraint(
            "source_id", "endpoint", "partition_key", name=op.f("pk_watermarks")
        ),
        schema="raw_meta",
    )
    op.create_table(
        "metric_catalog",
        sa.Column("metric_key", sa.Text(), nullable=False),
        sa.Column("family", sa.Text(), nullable=False),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("definition", sa.Text(), nullable=True),
        sa.Column("unit", sa.Text(), nullable=True),
        sa.Column("formula_ref", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_metric_catalog_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("metric_key", name=op.f("pk_metric_catalog")),
        schema="ref",
    )
    op.create_table(
        "data_quality_results",
        sa.Column("result_id", sa.BigInteger(), nullable=False),
        sa.Column("run_id", sa.BigInteger(), nullable=True),
        sa.Column("check_name", sa.Text(), nullable=False),
        sa.Column("table_name", sa.Text(), nullable=False),
        sa.Column("severity", sa.Text(), nullable=False),
        sa.Column("passed", sa.Boolean(), nullable=False),
        sa.Column(
            "details", postgresql.JSONB(astext_type=sa.Text()), server_default="{}", nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_data_quality_results_run_id_ingestion_runs"),
        ),
        sa.PrimaryKeyConstraint("result_id", name=op.f("pk_data_quality_results")),
        schema="raw_meta",
    )
    op.create_table(
        "raw_payloads",
        sa.Column("payload_id", sa.BigInteger(), nullable=False),
        sa.Column("run_id", sa.BigInteger(), nullable=False),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("endpoint", sa.Text(), nullable=False),
        sa.Column("request_fingerprint", sa.Text(), nullable=False),
        sa.Column("params", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("http_status", sa.SmallInteger(), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=True),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("schema_hash", sa.Text(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_raw_payloads_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["ref.sources.source_id"], name=op.f("fk_raw_payloads_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("payload_id", name=op.f("pk_raw_payloads")),
        schema="raw_meta",
    )
    op.create_index(
        "ix_raw_payloads_fingerprint",
        "raw_payloads",
        ["request_fingerprint"],
        unique=False,
        schema="raw_meta",
    )
    op.create_table(
        "metric_coverage",
        sa.Column("metric_key", sa.Text(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("n_rows", sa.Integer(), nullable=False),
        sa.Column("n_nonnull", sa.Integer(), nullable=False),
        sa.Column("pct_nonnull", sa.Numeric(precision=6, scale=5), nullable=False),
        sa.Column("probed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_metric_coverage_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["metric_key"],
            ["ref.metric_catalog.metric_key"],
            name=op.f("fk_metric_coverage_metric_key_metric_catalog"),
        ),
        sa.PrimaryKeyConstraint(
            "metric_key", "season_id", "season_type", name=op.f("pk_metric_coverage")
        ),
        schema="ref",
    )
    op.create_table(
        "players",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("name_normalized", sa.Text(), nullable=False),
        sa.Column("birth_date", sa.Date(), nullable=True),
        sa.Column("height_in", sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column("weight_lb", sa.SmallInteger(), nullable=True),
        sa.Column("draft_year", sa.SmallInteger(), nullable=True),
        sa.Column("draft_round", sa.SmallInteger(), nullable=True),
        sa.Column("draft_number", sa.SmallInteger(), nullable=True),
        sa.Column("from_year", sa.SmallInteger(), nullable=True),
        sa.Column("to_year", sa.SmallInteger(), nullable=True),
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
            name=op.f("ck_players_quality_flag"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_players_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["ref.sources.source_id"], name=op.f("fk_players_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("player_id", name=op.f("pk_players")),
        schema="ref",
    )
    op.create_index(
        "ix_players_name_normalized", "players", ["name_normalized"], unique=False, schema="ref"
    )
    op.create_table(
        "teams",
        sa.Column("team_id", sa.Integer(), nullable=False),
        sa.Column("franchise_id", sa.Integer(), nullable=False),
        sa.Column("city", sa.Text(), nullable=False),
        sa.Column("nickname", sa.Text(), nullable=False),
        sa.Column("abbreviation", sa.Text(), nullable=False),
        sa.Column("valid_during", postgresql.DATERANGE(), nullable=False),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        postgresql.ExcludeConstraint(
            (sa.column("franchise_id"), "="),
            (sa.column("valid_during"), "&&"),
            using="gist",
            name="teams_no_overlap",
        ),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_teams_quality_flag"),
        ),
        sa.ForeignKeyConstraint(
            ["franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_teams_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_teams_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["ref.sources.source_id"], name=op.f("fk_teams_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("team_id", name=op.f("pk_teams")),
        schema="ref",
    )
    op.create_table(
        "id_match_queue",
        sa.Column("queue_id", sa.BigInteger(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_key", sa.Text(), nullable=False),
        sa.Column("candidate_player_id", sa.Integer(), nullable=True),
        sa.Column("score", sa.Numeric(precision=4, scale=3), nullable=True),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.Text(), server_default="pending", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["candidate_player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_id_match_queue_candidate_player_id_players"),
        ),
        sa.PrimaryKeyConstraint("queue_id", name=op.f("pk_id_match_queue")),
        schema="ref",
    )
    op.create_table(
        "player_id_map",
        sa.Column("map_id", sa.BigInteger(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_key", sa.Text(), nullable=False),
        sa.Column("match_method", sa.Text(), nullable=False),
        sa.Column("match_confidence", sa.Numeric(precision=4, scale=3), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_id_map_player_id_players"),
        ),
        sa.PrimaryKeyConstraint("map_id", name=op.f("pk_player_id_map")),
        sa.UniqueConstraint("provider", "provider_key", name="uq_player_id_map_key"),
        schema="ref",
    )
    op.create_index(
        "ix_player_id_map_player", "player_id_map", ["player_id"], unique=False, schema="ref"
    )
    op.create_table(
        "team_id_map",
        sa.Column("map_id", sa.BigInteger(), nullable=False),
        sa.Column("team_id", sa.Integer(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("provider_key", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["team_id"], ["ref.teams.team_id"], name=op.f("fk_team_id_map_team_id_teams")
        ),
        sa.PrimaryKeyConstraint("map_id", name=op.f("pk_team_id_map")),
        sa.UniqueConstraint("provider", "provider_key", "team_id", name="uq_team_id_map_key"),
        schema="ref",
    )

    op.execute(
        """
        CREATE VIEW ref.metric_coverage_summary AS
        SELECT metric_key, season_type,
               MIN(season_id) FILTER (WHERE n_nonnull > 0) AS first_season_id,
               MAX(season_id) FILTER (WHERE n_nonnull > 0) AS last_season_id,
               COUNT(*) FILTER (WHERE n_nonnull > 0) AS seasons_with_data,
               COUNT(*) AS seasons_probed
        FROM ref.metric_coverage
        GROUP BY metric_key, season_type
        """
    )

    sources = sa.table(
        "sources",
        sa.column("source_id", sa.SmallInteger),
        sa.column("source_key", sa.Text),
        sa.column("name", sa.Text),
        sa.column("homepage", sa.Text),
        schema="ref",
    )
    op.bulk_insert(
        sources,
        [
            dict(zip(("source_id", "source_key", "name", "homepage"), row, strict=True))
            for row in SOURCES
        ],
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS ref.metric_coverage_summary")
    op.drop_table("team_id_map", schema="ref")
    op.drop_index("ix_player_id_map_player", table_name="player_id_map", schema="ref")
    op.drop_table("player_id_map", schema="ref")
    op.drop_table("id_match_queue", schema="ref")
    op.drop_table("teams", schema="ref")
    op.drop_index("ix_players_name_normalized", table_name="players", schema="ref")
    op.drop_table("players", schema="ref")
    op.drop_table("metric_coverage", schema="ref")
    op.drop_index("ix_raw_payloads_fingerprint", table_name="raw_payloads", schema="raw_meta")
    op.drop_table("raw_payloads", schema="raw_meta")
    op.drop_table("data_quality_results", schema="raw_meta")
    op.drop_table("metric_catalog", schema="ref")
    op.drop_table("watermarks", schema="raw_meta")
    op.drop_table("ingestion_runs", schema="raw_meta")
    op.drop_table("sources", schema="ref")
    op.drop_table("seasons", schema="ref")
    op.drop_table("franchises", schema="ref")
    op.execute("DROP SCHEMA IF EXISTS raw_meta CASCADE")
    op.execute("DROP SCHEMA IF EXISTS ref CASCADE")
