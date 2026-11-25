from datetime import date

from swish.cli import default_current_season


def test_default_current_season() -> None:
    assert default_current_season(date(2026, 11, 25)) == 2026
    assert default_current_season(date(2026, 6, 10)) == 2025
