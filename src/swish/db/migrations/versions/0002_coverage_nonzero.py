"""metric_coverage.n_nonzero; coverage summary counts a season only when values are non-zero

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-25
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

VIEW = """
CREATE VIEW ref.metric_coverage_summary AS
SELECT metric_key, season_type,
       MIN(season_id) FILTER (WHERE {has}) AS first_season_id,
       MAX(season_id) FILTER (WHERE {has}) AS last_season_id,
       COUNT(*) FILTER (WHERE {has}) AS seasons_with_data,
       COUNT(*) AS seasons_probed
FROM ref.metric_coverage
GROUP BY metric_key, season_type
"""


def upgrade() -> None:
    op.add_column("metric_coverage", sa.Column("n_nonzero", sa.Integer()), schema="ref")
    op.execute("DROP VIEW ref.metric_coverage_summary")
    # Older rows without n_nonzero fall back to the non-null count.
    op.execute(VIEW.format(has="COALESCE(n_nonzero, n_nonnull) > 0"))


def downgrade() -> None:
    op.execute("DROP VIEW ref.metric_coverage_summary")
    op.execute(VIEW.format(has="n_nonnull > 0"))
    op.drop_column("metric_coverage", "n_nonzero", schema="ref")
