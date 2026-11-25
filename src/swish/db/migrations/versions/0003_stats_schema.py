"""stats schema: games, game logs, season stats; team eras by name

Revision ID: 0003
Revises: 0002
Create Date: 2026-11-25 23:40:12.790308
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS stats")
    op.create_table(
        "games",
        sa.Column("game_id", sa.Text(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("game_date", sa.Date(), nullable=False),
        sa.Column("home_franchise_id", sa.Integer(), nullable=False),
        sa.Column("away_franchise_id", sa.Integer(), nullable=False),
        sa.Column("home_pts", sa.Integer(), nullable=True),
        sa.Column("away_pts", sa.Integer(), nullable=True),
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
            name=op.f("ck_games_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')", name=op.f("ck_games_season_type")
        ),
        sa.CheckConstraint(
            "home_franchise_id <> away_franchise_id", name=op.f("ck_games_distinct_teams")
        ),
        sa.ForeignKeyConstraint(
            ["away_franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_games_away_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["home_franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_games_home_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_games_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"], ["ref.seasons.season_id"], name=op.f("fk_games_season_id_seasons")
        ),
        sa.ForeignKeyConstraint(
            ["source_id"], ["ref.sources.source_id"], name=op.f("fk_games_source_id_sources")
        ),
        sa.PrimaryKeyConstraint("game_id", name=op.f("pk_games")),
        schema="stats",
    )
    op.create_index("ix_games_date", "games", ["game_date"], unique=False, schema="stats")
    op.create_table(
        "player_advanced_metrics",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("off_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("def_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("net_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("e_off_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("e_def_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("e_net_rating", sa.Numeric(precision=6, scale=1), nullable=True),
        sa.Column("ast_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("ast_to", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("ast_ratio", sa.Numeric(precision=5, scale=1), nullable=True),
        sa.Column("oreb_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("dreb_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("reb_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("tm_tov_pct", sa.Numeric(precision=5, scale=1), nullable=True),
        sa.Column("efg_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("ts_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("usg_pct", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("pace", sa.Numeric(precision=6, scale=2), nullable=True),
        sa.Column("pie", sa.Numeric(precision=5, scale=3), nullable=True),
        sa.Column("poss", sa.Integer(), nullable=True),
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
            name=op.f("ck_player_advanced_metrics_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_advanced_metrics_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_advanced_metrics_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_advanced_metrics_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_advanced_metrics_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_advanced_metrics_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_advanced_metrics")
        ),
        schema="stats",
    )
    op.create_table(
        "player_game_logs",
        sa.Column("game_id", sa.Text(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("franchise_id", sa.Integer(), nullable=False),
        sa.Column("min", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("fgm", sa.Integer(), nullable=True),
        sa.Column("fga", sa.Integer(), nullable=True),
        sa.Column("fg3m", sa.Integer(), nullable=True),
        sa.Column("fg3a", sa.Integer(), nullable=True),
        sa.Column("ftm", sa.Integer(), nullable=True),
        sa.Column("fta", sa.Integer(), nullable=True),
        sa.Column("oreb", sa.Integer(), nullable=True),
        sa.Column("dreb", sa.Integer(), nullable=True),
        sa.Column("reb", sa.Integer(), nullable=True),
        sa.Column("ast", sa.Integer(), nullable=True),
        sa.Column("stl", sa.Integer(), nullable=True),
        sa.Column("blk", sa.Integer(), nullable=True),
        sa.Column("tov", sa.Integer(), nullable=True),
        sa.Column("pf", sa.Integer(), nullable=True),
        sa.Column("pts", sa.Integer(), nullable=True),
        sa.Column("plus_minus", sa.Numeric(precision=7, scale=1), nullable=True),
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
            name=op.f("ck_player_game_logs_quality_flag"),
        ),
        sa.CheckConstraint(
            "fg3m <= fgm AND fg3a <= fga", name=op.f("ck_player_game_logs_pgl_threes")
        ),
        sa.CheckConstraint(
            "fgm <= fga AND fg3m <= fg3a AND ftm <= fta", name=op.f("ck_player_game_logs_pgl_makes")
        ),
        sa.CheckConstraint("min >= 0", name=op.f("ck_player_game_logs_pgl_min")),
        sa.ForeignKeyConstraint(
            ["franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_player_game_logs_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["game_id"], ["stats.games.game_id"], name=op.f("fk_player_game_logs_game_id_games")
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_game_logs_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_game_logs_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_game_logs_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("game_id", "player_id", name=op.f("pk_player_game_logs")),
        schema="stats",
    )
    op.create_index(
        "ix_player_game_logs_player",
        "player_game_logs",
        ["player_id"],
        unique=False,
        schema="stats",
    )
    op.create_table(
        "player_season_stats",
        sa.Column("stat_id", sa.Integer(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("franchise_id", sa.Integer(), nullable=True),
        sa.Column("is_multi_team_total", sa.Boolean(), nullable=False),
        sa.Column("age", sa.Numeric(precision=4, scale=1), nullable=True),
        sa.Column("gp", sa.SmallInteger(), nullable=True),
        sa.Column("w", sa.SmallInteger(), nullable=True),
        sa.Column("l", sa.SmallInteger(), nullable=True),
        sa.Column("blka", sa.Integer(), nullable=True),
        sa.Column("pfd", sa.Integer(), nullable=True),
        sa.Column("dd2", sa.SmallInteger(), nullable=True),
        sa.Column("td3", sa.SmallInteger(), nullable=True),
        sa.Column("min", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("fgm", sa.Integer(), nullable=True),
        sa.Column("fga", sa.Integer(), nullable=True),
        sa.Column("fg3m", sa.Integer(), nullable=True),
        sa.Column("fg3a", sa.Integer(), nullable=True),
        sa.Column("ftm", sa.Integer(), nullable=True),
        sa.Column("fta", sa.Integer(), nullable=True),
        sa.Column("oreb", sa.Integer(), nullable=True),
        sa.Column("dreb", sa.Integer(), nullable=True),
        sa.Column("reb", sa.Integer(), nullable=True),
        sa.Column("ast", sa.Integer(), nullable=True),
        sa.Column("stl", sa.Integer(), nullable=True),
        sa.Column("blk", sa.Integer(), nullable=True),
        sa.Column("tov", sa.Integer(), nullable=True),
        sa.Column("pf", sa.Integer(), nullable=True),
        sa.Column("pts", sa.Integer(), nullable=True),
        sa.Column("plus_minus", sa.Numeric(precision=7, scale=1), nullable=True),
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
            name=op.f("ck_player_season_stats_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_season_stats_season_type"),
        ),
        sa.CheckConstraint(
            "fg3m <= fgm AND fg3a <= fga", name=op.f("ck_player_season_stats_pss_threes")
        ),
        sa.CheckConstraint(
            "fgm <= fga AND fg3m <= fg3a AND ftm <= fta",
            name=op.f("ck_player_season_stats_pss_makes"),
        ),
        sa.CheckConstraint("min >= 0", name=op.f("ck_player_season_stats_pss_min")),
        sa.ForeignKeyConstraint(
            ["franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_player_season_stats_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_season_stats_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_season_stats_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_season_stats_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_season_stats_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("stat_id", name=op.f("pk_player_season_stats")),
        schema="stats",
    )
    op.create_index(
        "ix_player_season_stats_season",
        "player_season_stats",
        ["season_id", "player_id"],
        unique=False,
        schema="stats",
    )
    op.create_index(
        "uq_player_season_stats_scope",
        "player_season_stats",
        ["player_id", "season_id", "season_type", sa.literal_column("COALESCE(franchise_id, 0)")],
        unique=True,
        schema="stats",
    )
    op.create_table(
        "team_game_logs",
        sa.Column("game_id", sa.Text(), nullable=False),
        sa.Column("franchise_id", sa.Integer(), nullable=False),
        sa.Column("is_home", sa.Boolean(), nullable=False),
        sa.Column("won", sa.Boolean(), nullable=True),
        sa.Column("min", sa.Numeric(precision=7, scale=2), nullable=True),
        sa.Column("fgm", sa.Integer(), nullable=True),
        sa.Column("fga", sa.Integer(), nullable=True),
        sa.Column("fg3m", sa.Integer(), nullable=True),
        sa.Column("fg3a", sa.Integer(), nullable=True),
        sa.Column("ftm", sa.Integer(), nullable=True),
        sa.Column("fta", sa.Integer(), nullable=True),
        sa.Column("oreb", sa.Integer(), nullable=True),
        sa.Column("dreb", sa.Integer(), nullable=True),
        sa.Column("reb", sa.Integer(), nullable=True),
        sa.Column("ast", sa.Integer(), nullable=True),
        sa.Column("stl", sa.Integer(), nullable=True),
        sa.Column("blk", sa.Integer(), nullable=True),
        sa.Column("tov", sa.Integer(), nullable=True),
        sa.Column("pf", sa.Integer(), nullable=True),
        sa.Column("pts", sa.Integer(), nullable=True),
        sa.Column("plus_minus", sa.Numeric(precision=7, scale=1), nullable=True),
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
            name=op.f("ck_team_game_logs_quality_flag"),
        ),
        sa.CheckConstraint(
            "fg3m <= fgm AND fg3a <= fga", name=op.f("ck_team_game_logs_tgl_threes")
        ),
        sa.CheckConstraint(
            "fgm <= fga AND fg3m <= fg3a AND ftm <= fta", name=op.f("ck_team_game_logs_tgl_makes")
        ),
        sa.CheckConstraint("min >= 0", name=op.f("ck_team_game_logs_tgl_min")),
        sa.ForeignKeyConstraint(
            ["franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_team_game_logs_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["game_id"], ["stats.games.game_id"], name=op.f("fk_team_game_logs_game_id_games")
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_team_game_logs_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_team_game_logs_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("game_id", "franchise_id", name=op.f("pk_team_game_logs")),
        schema="stats",
    )
    op.add_column("teams", sa.Column("name", sa.Text(), nullable=False), schema="ref")
    op.add_column(
        "teams", sa.Column("first_season_id", sa.SmallInteger(), nullable=False), schema="ref"
    )
    op.add_column(
        "teams", sa.Column("last_season_id", sa.SmallInteger(), nullable=False), schema="ref"
    )
    op.drop_column("teams", "nickname", schema="ref")
    op.drop_column("teams", "city", schema="ref")


def downgrade() -> None:
    op.add_column(
        "teams", sa.Column("city", sa.TEXT(), autoincrement=False, nullable=False), schema="ref"
    )
    op.add_column(
        "teams", sa.Column("nickname", sa.TEXT(), autoincrement=False, nullable=False), schema="ref"
    )
    op.drop_column("teams", "last_season_id", schema="ref")
    op.drop_column("teams", "first_season_id", schema="ref")
    op.drop_column("teams", "name", schema="ref")
    op.drop_table("team_game_logs", schema="stats")
    op.drop_index("uq_player_season_stats_scope", table_name="player_season_stats", schema="stats")
    op.drop_index("ix_player_season_stats_season", table_name="player_season_stats", schema="stats")
    op.drop_table("player_season_stats", schema="stats")
    op.drop_index("ix_player_game_logs_player", table_name="player_game_logs", schema="stats")
    op.drop_table("player_game_logs", schema="stats")
    op.drop_table("player_advanced_metrics", schema="stats")
    op.drop_index("ix_games_date", table_name="games", schema="stats")
    op.drop_table("games", schema="stats")
    op.execute("DROP SCHEMA IF EXISTS stats CASCADE")
