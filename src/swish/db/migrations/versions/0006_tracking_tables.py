"""tracking, hustle and shot-zone tables

Revision ID: 0006
Revises: 0005
Create Date: 2026-11-25 23:59:12.700386
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "player_hustle",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("contested_shots", sa.Numeric(), nullable=True),
        sa.Column("contested_shots_2pt", sa.Numeric(), nullable=True),
        sa.Column("contested_shots_3pt", sa.Numeric(), nullable=True),
        sa.Column("deflections", sa.Numeric(), nullable=True),
        sa.Column("charges_drawn", sa.Numeric(), nullable=True),
        sa.Column("screen_assists", sa.Numeric(), nullable=True),
        sa.Column("screen_ast_pts", sa.Numeric(), nullable=True),
        sa.Column("off_loose_balls_recovered", sa.Numeric(), nullable=True),
        sa.Column("def_loose_balls_recovered", sa.Numeric(), nullable=True),
        sa.Column("loose_balls_recovered", sa.Numeric(), nullable=True),
        sa.Column("pct_loose_balls_recovered_off", sa.Numeric(), nullable=True),
        sa.Column("pct_loose_balls_recovered_def", sa.Numeric(), nullable=True),
        sa.Column("off_boxouts", sa.Numeric(), nullable=True),
        sa.Column("def_boxouts", sa.Numeric(), nullable=True),
        sa.Column("box_out_player_team_rebs", sa.Numeric(), nullable=True),
        sa.Column("box_out_player_rebs", sa.Numeric(), nullable=True),
        sa.Column("box_outs", sa.Numeric(), nullable=True),
        sa.Column("pct_box_outs_off", sa.Numeric(), nullable=True),
        sa.Column("pct_box_outs_def", sa.Numeric(), nullable=True),
        sa.Column("pct_box_outs_team_reb", sa.Numeric(), nullable=True),
        sa.Column("pct_box_outs_reb", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_hustle_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')", name=op.f("ck_player_hustle_season_type")
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_hustle_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_hustle_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_hustle_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_hustle_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_hustle")
        ),
        schema="stats",
    )
    op.create_table(
        "player_shot_zones",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("restricted_area__fgm", sa.Numeric(), nullable=True),
        sa.Column("restricted_area__fga", sa.Numeric(), nullable=True),
        sa.Column("restricted_area__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("in_the_paint_non_ra__fgm", sa.Numeric(), nullable=True),
        sa.Column("in_the_paint_non_ra__fga", sa.Numeric(), nullable=True),
        sa.Column("in_the_paint_non_ra__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("mid_range__fgm", sa.Numeric(), nullable=True),
        sa.Column("mid_range__fga", sa.Numeric(), nullable=True),
        sa.Column("mid_range__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("left_corner_3__fgm", sa.Numeric(), nullable=True),
        sa.Column("left_corner_3__fga", sa.Numeric(), nullable=True),
        sa.Column("left_corner_3__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("right_corner_3__fgm", sa.Numeric(), nullable=True),
        sa.Column("right_corner_3__fga", sa.Numeric(), nullable=True),
        sa.Column("right_corner_3__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("corner_3__fgm", sa.Numeric(), nullable=True),
        sa.Column("corner_3__fga", sa.Numeric(), nullable=True),
        sa.Column("corner_3__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("above_the_break_3__fgm", sa.Numeric(), nullable=True),
        sa.Column("above_the_break_3__fga", sa.Numeric(), nullable=True),
        sa.Column("above_the_break_3__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("backcourt__fgm", sa.Numeric(), nullable=True),
        sa.Column("backcourt__fga", sa.Numeric(), nullable=True),
        sa.Column("backcourt__fg_pct", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_shot_zones_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')", name=op.f("ck_player_shot_zones_season_type")
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_shot_zones_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_shot_zones_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_shot_zones_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_shot_zones_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_shot_zones")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_catch_shoot",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("catch_shoot_fgm", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_fga", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_fg_pct", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_pts", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_fg3m", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_fg3a", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_fg3_pct", sa.Numeric(), nullable=True),
        sa.Column("catch_shoot_efg_pct", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_catch_shoot_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_catch_shoot_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_catch_shoot_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_catch_shoot_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_catch_shoot_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_catch_shoot_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_catch_shoot")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_drives",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("drives", sa.Numeric(), nullable=True),
        sa.Column("drive_fgm", sa.Numeric(), nullable=True),
        sa.Column("drive_fga", sa.Numeric(), nullable=True),
        sa.Column("drive_fg_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_ftm", sa.Numeric(), nullable=True),
        sa.Column("drive_fta", sa.Numeric(), nullable=True),
        sa.Column("drive_ft_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_pts", sa.Numeric(), nullable=True),
        sa.Column("drive_pts_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_passes", sa.Numeric(), nullable=True),
        sa.Column("drive_passes_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_ast", sa.Numeric(), nullable=True),
        sa.Column("drive_ast_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_tov", sa.Numeric(), nullable=True),
        sa.Column("drive_tov_pct", sa.Numeric(), nullable=True),
        sa.Column("drive_pf", sa.Numeric(), nullable=True),
        sa.Column("drive_pf_pct", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_drives_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_drives_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_drives_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_drives_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_drives_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_drives_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_drives")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_passing",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("passes_made", sa.Numeric(), nullable=True),
        sa.Column("passes_received", sa.Numeric(), nullable=True),
        sa.Column("ast", sa.Numeric(), nullable=True),
        sa.Column("ft_ast", sa.Numeric(), nullable=True),
        sa.Column("secondary_ast", sa.Numeric(), nullable=True),
        sa.Column("potential_ast", sa.Numeric(), nullable=True),
        sa.Column("ast_pts_created", sa.Numeric(), nullable=True),
        sa.Column("ast_adj", sa.Numeric(), nullable=True),
        sa.Column("ast_to_pass_pct", sa.Numeric(), nullable=True),
        sa.Column("ast_to_pass_pct_adj", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_passing_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_passing_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_passing_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_passing_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_passing_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_passing_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_passing")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_possessions",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("points", sa.Numeric(), nullable=True),
        sa.Column("touches", sa.Numeric(), nullable=True),
        sa.Column("front_ct_touches", sa.Numeric(), nullable=True),
        sa.Column("time_of_poss", sa.Numeric(), nullable=True),
        sa.Column("avg_sec_per_touch", sa.Numeric(), nullable=True),
        sa.Column("avg_drib_per_touch", sa.Numeric(), nullable=True),
        sa.Column("pts_per_touch", sa.Numeric(), nullable=True),
        sa.Column("elbow_touches", sa.Numeric(), nullable=True),
        sa.Column("post_touches", sa.Numeric(), nullable=True),
        sa.Column("paint_touches", sa.Numeric(), nullable=True),
        sa.Column("pts_per_elbow_touch", sa.Numeric(), nullable=True),
        sa.Column("pts_per_post_touch", sa.Numeric(), nullable=True),
        sa.Column("pts_per_paint_touch", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_possessions_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_possessions_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_possessions_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_possessions_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_possessions_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_possessions_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_possessions")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_pull_up",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("pull_up_fgm", sa.Numeric(), nullable=True),
        sa.Column("pull_up_fga", sa.Numeric(), nullable=True),
        sa.Column("pull_up_fg_pct", sa.Numeric(), nullable=True),
        sa.Column("pull_up_pts", sa.Numeric(), nullable=True),
        sa.Column("pull_up_fg3m", sa.Numeric(), nullable=True),
        sa.Column("pull_up_fg3a", sa.Numeric(), nullable=True),
        sa.Column("pull_up_fg3_pct", sa.Numeric(), nullable=True),
        sa.Column("pull_up_efg_pct", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_pull_up_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_pull_up_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_pull_up_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_pull_up_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_pull_up_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_pull_up_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_pull_up")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_rebounding",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("oreb", sa.Numeric(), nullable=True),
        sa.Column("oreb_contest", sa.Numeric(), nullable=True),
        sa.Column("oreb_uncontest", sa.Numeric(), nullable=True),
        sa.Column("oreb_contest_pct", sa.Numeric(), nullable=True),
        sa.Column("oreb_chances", sa.Numeric(), nullable=True),
        sa.Column("oreb_chance_pct", sa.Numeric(), nullable=True),
        sa.Column("oreb_chance_defer", sa.Numeric(), nullable=True),
        sa.Column("oreb_chance_pct_adj", sa.Numeric(), nullable=True),
        sa.Column("avg_oreb_dist", sa.Numeric(), nullable=True),
        sa.Column("dreb", sa.Numeric(), nullable=True),
        sa.Column("dreb_contest", sa.Numeric(), nullable=True),
        sa.Column("dreb_uncontest", sa.Numeric(), nullable=True),
        sa.Column("dreb_contest_pct", sa.Numeric(), nullable=True),
        sa.Column("dreb_chances", sa.Numeric(), nullable=True),
        sa.Column("dreb_chance_pct", sa.Numeric(), nullable=True),
        sa.Column("dreb_chance_defer", sa.Numeric(), nullable=True),
        sa.Column("dreb_chance_pct_adj", sa.Numeric(), nullable=True),
        sa.Column("avg_dreb_dist", sa.Numeric(), nullable=True),
        sa.Column("reb", sa.Numeric(), nullable=True),
        sa.Column("reb_contest", sa.Numeric(), nullable=True),
        sa.Column("reb_uncontest", sa.Numeric(), nullable=True),
        sa.Column("reb_contest_pct", sa.Numeric(), nullable=True),
        sa.Column("reb_chances", sa.Numeric(), nullable=True),
        sa.Column("reb_chance_pct", sa.Numeric(), nullable=True),
        sa.Column("reb_chance_defer", sa.Numeric(), nullable=True),
        sa.Column("reb_chance_pct_adj", sa.Numeric(), nullable=True),
        sa.Column("avg_reb_dist", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_rebounding_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_rebounding_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_rebounding_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_rebounding_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_rebounding_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_rebounding_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_rebounding")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_rim_defense",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("def_rim_fgm", sa.Numeric(), nullable=True),
        sa.Column("def_rim_fga", sa.Numeric(), nullable=True),
        sa.Column("def_rim_fg_pct", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_rim_defense_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_rim_defense_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_rim_defense_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_rim_defense_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_rim_defense_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_rim_defense_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_rim_defense")
        ),
        schema="stats",
    )
    op.create_table(
        "player_tracking_speed_distance",
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("season_type", sa.Text(), nullable=False),
        sa.Column("dist_feet", sa.Numeric(), nullable=True),
        sa.Column("dist_miles", sa.Numeric(), nullable=True),
        sa.Column("dist_miles_off", sa.Numeric(), nullable=True),
        sa.Column("dist_miles_def", sa.Numeric(), nullable=True),
        sa.Column("avg_speed", sa.Numeric(), nullable=True),
        sa.Column("avg_speed_off", sa.Numeric(), nullable=True),
        sa.Column("avg_speed_def", sa.Numeric(), nullable=True),
        sa.Column("source_id", sa.SmallInteger(), nullable=False),
        sa.Column("ingestion_run_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "ingested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("quality_flag", sa.Text(), server_default="ok", nullable=False),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_tracking_speed_distance_quality_flag"),
        ),
        sa.CheckConstraint(
            "season_type IN ('regular', 'playoffs')",
            name=op.f("ck_player_tracking_speed_distance_season_type"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_tracking_speed_distance_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_tracking_speed_distance_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_player_tracking_speed_distance_season_id_seasons"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_tracking_speed_distance_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint(
            "player_id", "season_id", "season_type", name=op.f("pk_player_tracking_speed_distance")
        ),
        schema="stats",
    )


def downgrade() -> None:
    op.drop_table("player_tracking_speed_distance", schema="stats")
    op.drop_table("player_tracking_rim_defense", schema="stats")
    op.drop_table("player_tracking_rebounding", schema="stats")
    op.drop_table("player_tracking_pull_up", schema="stats")
    op.drop_table("player_tracking_possessions", schema="stats")
    op.drop_table("player_tracking_passing", schema="stats")
    op.drop_table("player_tracking_drives", schema="stats")
    op.drop_table("player_tracking_catch_shoot", schema="stats")
    op.drop_table("player_shot_zones", schema="stats")
    op.drop_table("player_hustle", schema="stats")
