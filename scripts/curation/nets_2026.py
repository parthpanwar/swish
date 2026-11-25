"""Build data/curated/contracts/bkn_2026-27.csv: Brooklyn Nets contracts on the 2026-27 roster.

Every value below was read on the cited page (pages fetched and checked on 2026-11-26).
Anything those pages did not state is left blank, with a note. No estimates: in particular the
"120% of the rookie scale" figures in some reports are assumptions and are excluded.
Kept as a script so the ledger can be regenerated and every choice is reviewable.
"""

from __future__ import annotations

import csv
from pathlib import Path

from swish.ingest.sources.curated.contracts import COLUMNS

BKN, MIN, LAC, DEN = 1610612751, 1610612750, 1610612746, 1610612743

SRC = {
    "randle": "https://www.nba.com/news/julius-randle-timberwolves-contract-extension-2025",
    "mpj_ext": "https://hoopsrumors.com/2021/09/nuggets-michael-porter-jr-agree-to-five-year-max-extension.html",
    "mpj_si": "https://www.si.com/nba/nets/onsi/news/michael-porter-jr-s-first-season-in-brooklyn-could-determine-his-future-with-nets",
    "mann": "https://www.hoopsrumors.com/2024/09/clippers-mann-agree-to-three-year-extension.html",
    "ellis": "https://www.hoopsrumors.com/2026/06/contract-details-ellis-porzingis-r-williams.html",
    "ellis_nba": "https://www.nba.com/news/reports-keon-ellis-nets-deal",
    "wagner": "https://www.nba.com/news/moritz-wagner-nets-free-agency-2026",
    "sharpe_minott": "https://www.nba.com/news/dayron-sharpe-josh-minott-free-agency-2026",
    "clowney_y4": "https://www.hoopsrumors.com/2025/10/nets-pick-up-noah-clowneys-2026-27-option.html",
    "clowney_y3": "https://www.si.com/nba/nets/news/brooklyn-nets-exercise-third-year-team-options-on-noah-clowney-dariq-whitehead",
    "r25_dsw": "https://www.hoopsrumors.com/2025/07/nets-sign-demin-saraf-wolf-to-rookie-scale-contracts.html",
    "r25_traore": "https://www.hoopsrumors.com/2025/07/nets-sign-nolan-traore-to-rookie-contract.html",
    "r25_powell": "https://www.hoopsrumors.com/2025/07/nets-sign-drake-powell-to-rookie-scale-contract.html",
    "r25_options": "https://clutchpoints.com/nba/brooklyn-nets/nets-news-brooklyn-picks-up-third-year-options-5-2025-1st-round-picks",
    "brown_bilodeau": "https://yesnetwork.com/brooklyn-nets-sign-mikel-brown-jr-and-tyler-bilodeau/",
    "jefferson": "https://www.yesnetwork.com/brooklyn-nets-sign-joshua-jefferson/",
    "johnson": "https://www.hoopsrumors.com/2025/12/nets-sign-chaney-johnson-to-two-way-contract.html",
    "nelson": "https://gleague.nba.com/news/brooklyn-nets-sign-grant-nelson-to-two-way-contract",
}
ROOKIE_NOTE = (
    "Four-year rookie scale: two guaranteed seasons, then third- and fourth-year team options. "
    "Salaries not reported (published figures assume 120% of scale and are excluded)."
)


def contract(
    key,
    person,
    team,
    *,
    signed=None,
    ctype,
    via="unknown",
    total=None,
    term_known=True,
    recorded=None,
    notes="",
    seasons,
):
    """seasons: list of dicts with season, src and optional salary/option fields."""
    rows = []
    for s in seasons:
        rows.append(
            {
                "contract_key": key,
                "nba_person_id": person,
                "nba_team_id": team,
                "signed_date": signed or "",
                "contract_type": ctype,
                "signed_via": via,
                "reported_total_value": total or "",
                "term_known": str(term_known).lower(),
                "season": s["season"],
                "base_salary": s.get("salary", ""),
                "salary_precision": s.get("precision", ""),
                "cap_hit": "",
                "guaranteed_amount": s.get("guaranteed", ""),
                "guarantee_date": "",
                "option_type": s.get("option", "none"),
                "option_decision": s.get("decision", ""),
                "trade_kicker_pct": "",
                "recorded_on": recorded or "",
                "source_url": s["src"],
                "notes": notes,
            }
        )
    return rows


def rookie(key, person, signed, first_season, src, decisions=("", ""), options_src=None):
    y = first_season
    lab = lambda n: f"{n}-{(n + 1) % 100:02d}"  # noqa: E731
    return contract(key, person, BKN, signed=signed, ctype="rookie_scale", via="rookie_scale",
                    notes=ROOKIE_NOTE, seasons=[
        {"season": lab(y), "src": src},
        {"season": lab(y + 1), "src": src},
        {"season": lab(y + 2), "src": options_src or src, "option": "team", "decision": decisions[0] or "pending"},
        {"season": lab(y + 3), "src": src, "option": "team", "decision": decisions[1] or "pending"},
    ])  # fmt: skip


ROWS = [
    *contract(
        "randle-2025-min",
        203944,
        MIN,
        ctype="veteran",
        total=100000000,
        recorded="2025-06-29",
        notes="Signed with Minnesota; acquired by Brooklyn by trade (NBA roster: 'Traded from MIN on 07/10/26'). "
        "Reported $100M total assumes the final-year player option is exercised. Official signing date not stated.",
        seasons=[
            {"season": "2025-26", "src": SRC["randle"]},
            {"season": "2026-27", "src": SRC["randle"]},
            {"season": "2027-28", "src": SRC["randle"], "option": "player", "decision": "pending"},
        ],
    ),
    *contract(
        "porter-2021-den-ext",
        1629008,
        DEN,
        signed="2021-09-29",
        ctype="extension",
        notes="Five-year Denver extension; seasons 2022-23 to 2026-27 (follows his four-year 2018 rookie deal). "
        "Headline $172.5M/$207M figures were 2021 projections and are not recorded. Final-year salary was "
        "reported as only partly guaranteed unless award triggers were met; current guarantee not stated. "
        "Acquired by Brooklyn by trade (NBA roster: 'Traded from DEN on 07/08/25').",
        seasons=[
            {"season": "2022-23", "src": SRC["mpj_ext"]},
            {"season": "2023-24", "src": SRC["mpj_ext"]},
            {"season": "2024-25", "src": SRC["mpj_ext"]},
            {"season": "2025-26", "src": SRC["mpj_si"], "salary": 38300000, "precision": "rounded"},
            {
                "season": "2026-27",
                "src": SRC["mpj_si"],
                "salary": 40800000,
                "precision": "rounded",
                "option": "unknown",
            },
        ],
    ),
    *contract(
        "mann-2024-lac-ext",
        1629611,
        LAC,
        signed="2024-10-02",
        ctype="extension",
        total=47000000,
        recorded="2024-09-27",
        notes="Three-year, fully guaranteed extension running through 2027-28. Acquired by Brooklyn by trade "
        "(NBA roster: 'Traded from ATL on 07/07/25').",
        seasons=[
            {
                "season": "2025-26",
                "src": SRC["mann"],
                "salary": 15500000,
                "precision": "rounded",
                "guaranteed": 15500000,
            },
            {"season": "2026-27", "src": SRC["mann"]},
            {"season": "2027-28", "src": SRC["mann"], "option": "unknown"},
        ],
    ),
    *contract(
        "ellis-2026-bkn",
        1631165,
        BKN,
        signed="2026-07-06",
        ctype="veteran",
        total=18000000,
        recorded="2026-06-30",
        notes="2027-28 reported as both a player option and an identical team option ('mutual option' per NBA.com); "
        "reports said the league might not permit it. Figures from a pre-signing report.",
        seasons=[
            {"season": "2026-27", "src": SRC["ellis"], "salary": 9000000, "precision": "rounded"},
            {
                "season": "2027-28",
                "src": SRC["ellis"],
                "salary": 9000000,
                "precision": "rounded",
                "option": "player_or_team",
                "decision": "pending",
            },
        ],
    ),
    *contract(
        "wagner-2026-bkn",
        1629021,
        BKN,
        signed="2026-07-31",
        ctype="veteran",
        total=19000000,
        recorded="2026-07-01",
        notes="'Mutual option' for 2027-28 per NBA.com. Team release: terms not released. "
        "One outlet reported $18.45M; NBA.com and most reports say $19M.",
        seasons=[
            {"season": "2026-27", "src": SRC["wagner"]},
            {
                "season": "2027-28",
                "src": SRC["wagner"],
                "option": "player_or_team",
                "decision": "pending",
            },
        ],
    ),
    *contract(
        "sharpe-2026-bkn",
        1630549,
        BKN,
        signed="2026-07-06",
        ctype="veteran",
        total=20000000,
        notes="Two-year, $20M per report; Nets declined his prior option to sign it. Option terms of the new deal not reported.",
        seasons=[
            {"season": "2026-27", "src": SRC["sharpe_minott"]},
            {"season": "2027-28", "src": SRC["sharpe_minott"], "option": "unknown"},
        ],
    ),
    *contract(
        "minott-2026-bkn",
        1631169,
        BKN,
        signed="2026-07-06",
        ctype="veteran",
        total=9000000,
        notes="Two-year, $9M per report. Some outlets list a 2027-28 team option; not stated in the cited source.",
        seasons=[
            {"season": "2026-27", "src": SRC["sharpe_minott"]},
            {"season": "2027-28", "src": SRC["sharpe_minott"], "option": "unknown"},
        ],
    ),
    *contract(
        "clowney-2023-bkn-rookie",
        1641730,
        BKN,
        ctype="rookie_scale",
        via="rookie_scale",
        notes="No. 21 pick in 2023. Four-year rookie scale. Signing date not stated. "
        "2026-27 salary is exact and guaranteed per Hoops Rumors.",
        seasons=[
            {"season": "2023-24", "src": SRC["clowney_y4"]},
            {"season": "2024-25", "src": SRC["clowney_y4"]},
            {
                "season": "2025-26",
                "src": SRC["clowney_y3"],
                "option": "team",
                "decision": "exercised",
            },
            {
                "season": "2026-27",
                "src": SRC["clowney_y4"],
                "option": "team",
                "decision": "exercised",
                "salary": 5414034,
                "precision": "exact",
                "guaranteed": 5414034,
            },
        ],
    ),
    *rookie(
        "demin-2025-bkn-rookie",
        1642856,
        "2025-07-03",
        2025,
        SRC["r25_dsw"],
        ("exercised", ""),
        SRC["r25_options"],
    ),
    *rookie(
        "saraf-2025-bkn-rookie",
        1642879,
        "2025-07-03",
        2025,
        SRC["r25_dsw"],
        ("exercised", ""),
        SRC["r25_options"],
    ),
    *rookie(
        "wolf-2025-bkn-rookie",
        1642874,
        "2025-07-03",
        2025,
        SRC["r25_dsw"],
        ("exercised", ""),
        SRC["r25_options"],
    ),
    *rookie(
        "traore-2025-bkn-rookie",
        1642849,
        "2025-07-04",
        2025,
        SRC["r25_traore"],
        ("exercised", ""),
        SRC["r25_options"],
    ),
    *rookie(
        "powell-2025-bkn-rookie",
        1642962,
        "2025-07-08",
        2025,
        SRC["r25_powell"],
        ("exercised", ""),
        SRC["r25_options"],
    ),
    *rookie("brown-2026-bkn-rookie", 1643414, "2026-07-02", 2026, SRC["brown_bilodeau"]),
    *rookie("jefferson-2026-bkn-rookie", 1643538, "2026-07-10", 2026, SRC["jefferson"]),
    *contract(
        "johnson-2025-bkn-twoway",
        1643052,
        BKN,
        signed="2025-12-26",
        ctype="two_way",
        via="two_way",
        term_known=False,
        notes="Two-way; length not reported. Still on a two-way with Brooklyn in 2026-27, but whether under this "
        "contract or a new one is not reported, so only the signing season is listed.",
        seasons=[{"season": "2025-26", "src": SRC["johnson"]}],
    ),
    *contract(
        "nelson-2026-bkn-twoway",
        1641761,
        BKN,
        signed="2026-09-04",
        ctype="two_way",
        via="two_way",
        term_known=False,
        notes="Two-way; length not reported (team release: terms not released).",
        seasons=[{"season": "2026-27", "src": SRC["nelson"]}],
    ),
    *contract(
        "bilodeau-2026-bkn-twoway",
        1643548,
        BKN,
        signed="2026-07-02",
        ctype="two_way",
        via="two_way",
        term_known=False,
        notes="No. 43 pick in 2026; two-way; length not reported.",
        seasons=[{"season": "2026-27", "src": SRC["brown_bilodeau"]}],
    ),
]

if __name__ == "__main__":
    out = Path(__file__).resolve().parents[2] / "data/curated/contracts/bkn_2026-27.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(ROWS)
    print(f"wrote {len(ROWS)} rows, {len({r['contract_key'] for r in ROWS})} contracts -> {out}")
