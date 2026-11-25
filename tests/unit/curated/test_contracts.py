"""Ledger validation on synthetic rows (not real contracts)."""

from pathlib import Path

from swish.ingest.sources.curated import contracts
from swish.ingest.sources.curated.common import blocking

HEADER = ",".join(contracts.COLUMNS)
SRC = "https://example.test/release"


def row(key: str = "k1", season: str = "2025-26", **over: str) -> str:
    vals = {
        "contract_key": key,
        "nba_person_id": "9000001",
        "nba_team_id": "1610612737",
        "signed_date": "2025-07-06",
        "contract_type": "veteran",
        "signed_via": "bird",
        "reported_total_value": "",
        "term_known": "true",
        "season": season,
        "base_salary": "10000000",
        "salary_precision": "exact",
        "cap_hit": "10000000",
        "guaranteed_amount": "",
        "guarantee_date": "",
        "option_type": "none",
        "option_decision": "",
        "trade_kicker_pct": "",
        "recorded_on": "",
        "source_url": SRC,
        "notes": "",
    }
    vals.update(over)
    return ",".join(vals[c] for c in contracts.COLUMNS)


def ledger(tmp_path: Path, *rows: str, header: str = HEADER) -> list[Path]:
    p = tmp_path / "l.csv"
    p.write_text("\n".join([header, *rows]) + "\n")
    return [p]


def test_valid_multi_year_contract(tmp_path: Path) -> None:
    recs, issues = contracts.read(
        ledger(tmp_path, row(), row(season="2026-27", option_type="player"))
    )
    assert issues == []
    assert [y.season_id for y in recs[0].years] == [2025, 2026]
    assert recs[0].years[1].option_type == "player"


def test_template_header_is_the_expected_format() -> None:
    template = Path(__file__).resolve().parents[3] / "data/curated/contracts/_template.csv"
    assert template.read_text().strip() == HEADER


def test_wrong_header_blocks(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(), header="contract_key,player_name"))
    assert blocking(issues)


def test_missing_source_url_blocks(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(source_url="")))
    assert any("missing" in i.message for i in blocking(issues))


def test_non_consecutive_seasons_block(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(), row(season="2027-28")))
    assert any("consecutive" in i.message for i in blocking(issues))


def test_contract_fields_must_agree_across_rows(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(), row(season="2026-27", nba_team_id="1")))
    assert any("differs" in i.message for i in blocking(issues))


def test_guarantee_above_salary_blocks(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(guaranteed_amount="20000000")))
    assert any("guaranteed_amount" in i.message for i in blocking(issues))


def test_bad_enum_blocks(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(signed_via="vibes")))
    assert any("signed_via" in i.message for i in blocking(issues))


def test_option_then_plain_year_is_flagged(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(option_type="team"), row(season="2026-27")))
    assert [i.severity for i in issues] == ["flag"]


def test_unreported_salary_is_allowed_but_must_drop_precision(tmp_path: Path) -> None:
    recs, issues = contracts.read(
        ledger(tmp_path, row(base_salary="", salary_precision="", cap_hit=""))
    )
    assert issues == [] and recs[0].years[0].base_salary is None
    _, issues = contracts.read(ledger(tmp_path, row(base_salary="", cap_hit="")))
    assert any("go together" in i.message for i in blocking(issues))


def test_option_decision_needs_an_option(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(option_decision="exercised")))
    assert any("no option" in i.message for i in blocking(issues))


def test_reported_total_mismatch_is_flagged(tmp_path: Path) -> None:
    _, issues = contracts.read(
        ledger(
            tmp_path,
            row(reported_total_value="30000000"),
            row(season="2026-27", reported_total_value="30000000"),
        )
    )
    assert [i.severity for i in issues] == ["flag"]
    assert "reported total" in issues[0].message


def test_rounded_total_within_tolerance_is_fine(tmp_path: Path) -> None:
    _, issues = contracts.read(
        ledger(
            tmp_path,
            row(reported_total_value="20500000", salary_precision="rounded"),
            row(season="2026-27", reported_total_value="20500000", salary_precision="rounded"),
        )
    )
    assert issues == []


def test_missing_dates_are_flagged_not_blocked(tmp_path: Path) -> None:
    _, issues = contracts.read(ledger(tmp_path, row(signed_date="")))
    assert [i.severity for i in issues] == ["flag"]
