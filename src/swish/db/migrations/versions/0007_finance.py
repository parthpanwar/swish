"""finance: cba parameters and contracts

Revision ID: 0007
Revises: 0006
Create Date: 2026-11-26 00:13:14.962172
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS finance")
    op.create_table(
        "cba_parameters",
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("parameter", sa.Text(), nullable=False),
        sa.Column("value_usd", sa.BigInteger(), nullable=False),
        sa.Column("cba_version", sa.Text(), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("source_kind", sa.Text(), nullable=False),
        sa.Column("verified_on", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.CheckConstraint(
            "parameter IN ('salary_cap', 'tax_level', 'first_apron', 'second_apron', 'minimum_team_salary', 'non_taxpayer_mle', 'taxpayer_mle', 'room_mle', 'bi_annual_exception')",
            name=op.f("ck_cba_parameters_parameter"),
        ),
        sa.CheckConstraint(
            "source_kind IN ('official', 'secondary')", name=op.f("ck_cba_parameters_source_kind")
        ),
        sa.CheckConstraint("value_usd > 0", name=op.f("ck_cba_parameters_positive")),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_cba_parameters_season_id_seasons"),
        ),
        sa.PrimaryKeyConstraint("season_id", "parameter", name=op.f("pk_cba_parameters")),
        schema="finance",
    )
    op.create_table(
        "player_contracts",
        sa.Column("contract_id", sa.Integer(), nullable=False),
        sa.Column("contract_key", sa.Text(), nullable=False),
        sa.Column("player_id", sa.Integer(), nullable=False),
        sa.Column("signing_franchise_id", sa.Integer(), nullable=False),
        sa.Column("signed_date", sa.Date(), nullable=False),
        sa.Column("contract_type", sa.Text(), nullable=False),
        sa.Column("signed_via", sa.Text(), nullable=False),
        sa.Column("trade_eligible_date", sa.Date(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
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
            "contract_type IN ('rookie_scale', 'veteran', 'minimum', 'two_way', 'ten_day', 'extension', 'rfa_offer_sheet', 'exhibit_10', 'other')",
            name=op.f("ck_player_contracts_contract_type"),
        ),
        sa.CheckConstraint(
            "quality_flag IN ('ok', 'imputed', 'conflicting', 'suspect')",
            name=op.f("ck_player_contracts_quality_flag"),
        ),
        sa.CheckConstraint(
            "signed_via IN ('bird', 'early_bird', 'non_bird', 'non_taxpayer_mle', 'taxpayer_mle', 'room_mle', 'bi_annual', 'cap_room', 'minimum', 'rookie_scale', 'two_way', 'unknown')",
            name=op.f("ck_player_contracts_signed_via"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["raw_meta.ingestion_runs.run_id"],
            name=op.f("fk_player_contracts_ingestion_run_id_ingestion_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["player_id"],
            ["ref.players.player_id"],
            name=op.f("fk_player_contracts_player_id_players"),
        ),
        sa.ForeignKeyConstraint(
            ["signing_franchise_id"],
            ["ref.franchises.franchise_id"],
            name=op.f("fk_player_contracts_signing_franchise_id_franchises"),
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["ref.sources.source_id"],
            name=op.f("fk_player_contracts_source_id_sources"),
        ),
        sa.PrimaryKeyConstraint("contract_id", name=op.f("pk_player_contracts")),
        sa.UniqueConstraint("contract_key", name=op.f("uq_player_contracts_contract_key")),
        schema="finance",
    )
    op.create_index(
        "ix_player_contracts_player",
        "player_contracts",
        ["player_id"],
        unique=False,
        schema="finance",
    )
    op.create_table(
        "contract_years",
        sa.Column("contract_year_id", sa.Integer(), nullable=False),
        sa.Column("contract_id", sa.Integer(), nullable=False),
        sa.Column("season_id", sa.SmallInteger(), nullable=False),
        sa.Column("base_salary", sa.BigInteger(), nullable=False),
        sa.Column("cap_hit", sa.BigInteger(), nullable=False),
        sa.Column("guaranteed_amount", sa.BigInteger(), nullable=True),
        sa.Column("guarantee_date", sa.Date(), nullable=True),
        sa.Column("option_type", sa.Text(), server_default="none", nullable=False),
        sa.Column("likely_bonus", sa.BigInteger(), nullable=True),
        sa.Column("unlikely_bonus", sa.BigInteger(), nullable=True),
        sa.Column("trade_kicker_pct", sa.Numeric(precision=5, scale=2), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "option_type IN ('none', 'player', 'team', 'early_termination')",
            name=op.f("ck_contract_years_option_type"),
        ),
        sa.CheckConstraint(
            "cap_hit >= 0 AND base_salary >= 0", name=op.f("ck_contract_years_non_negative")
        ),
        sa.CheckConstraint(
            "guaranteed_amount IS NULL OR (guaranteed_amount >= 0 AND guaranteed_amount <= base_salary)",
            name=op.f("ck_contract_years_guarantee_within_salary"),
        ),
        sa.ForeignKeyConstraint(
            ["contract_id"],
            ["finance.player_contracts.contract_id"],
            name=op.f("fk_contract_years_contract_id_player_contracts"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["season_id"],
            ["ref.seasons.season_id"],
            name=op.f("fk_contract_years_season_id_seasons"),
        ),
        sa.PrimaryKeyConstraint("contract_year_id", name=op.f("pk_contract_years")),
        sa.UniqueConstraint("contract_id", "season_id", name="uq_contract_years_season"),
        schema="finance",
    )
    op.execute(
        """
        CREATE VIEW finance.cba_seasons AS
        SELECT season_id, MAX(cba_version) AS cba_version,
               MAX(value_usd) FILTER (WHERE parameter = 'salary_cap') AS salary_cap,
               MAX(value_usd) FILTER (WHERE parameter = 'tax_level') AS tax_level,
               MAX(value_usd) FILTER (WHERE parameter = 'first_apron') AS first_apron,
               MAX(value_usd) FILTER (WHERE parameter = 'second_apron') AS second_apron,
               MAX(value_usd) FILTER (WHERE parameter = 'minimum_team_salary') AS minimum_team_salary,
               MAX(value_usd) FILTER (WHERE parameter = 'non_taxpayer_mle') AS non_taxpayer_mle,
               MAX(value_usd) FILTER (WHERE parameter = 'taxpayer_mle') AS taxpayer_mle,
               MAX(value_usd) FILTER (WHERE parameter = 'room_mle') AS room_mle,
               MAX(value_usd) FILTER (WHERE parameter = 'bi_annual_exception') AS bi_annual_exception,
               BOOL_AND(source_kind = 'official') AS all_official
        FROM finance.cba_parameters
        GROUP BY season_id
        """
    )


def downgrade() -> None:
    op.execute("DROP VIEW IF EXISTS finance.cba_seasons")
    op.drop_table("contract_years", schema="finance")
    op.drop_index("ix_player_contracts_player", table_name="player_contracts", schema="finance")
    op.drop_table("player_contracts", schema="finance")
    op.drop_table("cba_parameters", schema="finance")
    op.execute("DROP SCHEMA IF EXISTS finance CASCADE")
