"""San Antonio Spurs contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import ROOKIE_NOTE, contract, rookie, veteran_years, write

SAS = 1610612759

S = {
    "fox": "https://www.hoopsrumors.com/2025/08/spurs-deaaron-fox-agree-to-four-year-max-extension.html",
    "barnes": "https://www.hoopsrumors.com/2026/08/nba-2026-offseason-check-in-san-antonio-spurs.html",
    "harris": "https://www.hoopsrumors.com/2026/07/spurs-to-sign-tobias-harris-to-two-year-contract.html",
    "vassell": "https://www.hoopsrumors.com/2023/10/spurs-devin-vassell-agree-to-five-year-146mm-extension.html",
    "champagnie": "https://www.hoopsrumors.com/2026/06/spurs-to-sign-julian-champagnie-to-three-year-contract.html",
    "johnson": "https://www.hoopsrumors.com/2022/07/keldon-johnson-to-sign-four-year-extension-with-spurs.html",
    "kornet": "https://www.hoopsrumors.com/2026/07/spurs-to-sign-luke-kornet.html",
    "mclaughlin": "https://www.hoopsrumors.com/2026/07/spurs-sign-jordan-mclaughlin.html",
    "wemby": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "castle": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "harper": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "bryant": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "quaintance": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "reed": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. De'Aaron Fox — 4-yr max extension starting 2026-27.
    *contract(
        "fox-2025-sas-ext",
        1628368,
        SAS,
        signed="2025-08-04",
        ctype="extension",
        via="bird",
        total=229_000_000,
        notes="Four-year maximum veteran extension starting 2026-27. No options.",
        seasons=veteran_years(2026, 4, S["fox"], final_option="none"),
    ),
    # 2. Devin Vassell — 5-yr $135M rookie extension signed Oct 2023 with SAS (starts 2024-25).
    *contract(
        "vassell-2023-sas-ext",
        1630170,
        SAS,
        signed="2023-10-02",
        ctype="extension",
        via="bird",
        total=135_000_000,
        notes="Five-year rookie scale extension starting 2024-25. No options.",
        seasons=veteran_years(2024, 5, S["vassell"], final_option="none"),
    ),
    # 3. Keldon Johnson — 4-yr $74M extension signed July 2022 with SAS (starts 2023-24).
    *contract(
        "johnson-2022-sas-ext",
        1629640,
        SAS,
        signed="2022-07-18",
        ctype="extension",
        via="bird",
        total=74_000_000,
        notes="Four-year rookie extension starting 2023-24. Final season 2026-27.",
        seasons=veteran_years(2023, 4, S["johnson"], final_option="none"),
    ),
    # 4. Tobias Harris — 2-yr $31M deal signed July 2026 with SAS (starts 2026-27).
    *contract(
        "harris-2026-sas",
        202699,
        SAS,
        signed="2026-07-06",
        ctype="veteran",
        via="cap_room",
        total=31_000_000,
        notes="Two-year contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["harris"], final_option="unknown"),
    ),
    # 5. Harrison Barnes — 1-yr $8M deal signed August 2026 with SAS.
    *contract(
        "barnes-2026-sas",
        203084,
        SAS,
        signed="2026-08-01",
        ctype="veteran",
        via="bird",
        total=8_000_000,
        notes="One-year contract signed August 2026.",
        seasons=veteran_years(2026, 1, S["barnes"], final_option="none"),
    ),
    # 6. Julian Champagnie — 3-yr $9M deal signed June 2026 with SAS.
    *contract(
        "champagnie-2026-sas",
        1630577,
        SAS,
        signed="2026-06-30",
        ctype="veteran",
        via="minimum",
        total=9_000_000,
        notes="Three-year contract signed June 2026.",
        seasons=veteran_years(2026, 3, S["champagnie"], final_option="unknown"),
    ),
    # 7. Luke Kornet — 1-yr minimum deal signed July 2026 with SAS.
    *contract(
        "kornet-2026-sas",
        1628436,
        SAS,
        signed="2026-07-12",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["kornet"], final_option="none"),
    ),
    # 8. Jordan McLaughlin — 1-yr minimum deal signed July 2026 with SAS.
    *contract(
        "mclaughlin-2026-sas",
        1629162,
        SAS,
        signed="2026-07-15",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["mclaughlin"], final_option="none"),
    ),
    # 9. Victor Wembanyama — 2023 R1 P1 rookie scale.
    *rookie(
        "wembanyama-2023-sas",
        1641705,
        SAS,
        2023,
        S["wemby"],
        signed="2023-07-01",
        y3=("exercised", S["wemby"]),
        y4=("exercised", S["wemby"]),
        notes=ROOKIE_NOTE,
    ),
    # 10. Stephon Castle — 2024 R1 P4 rookie scale.
    *rookie(
        "castle-2024-sas",
        1642264,
        SAS,
        2024,
        S["castle"],
        signed="2024-07-02",
        y3=("exercised", S["castle"]),
        notes=ROOKIE_NOTE,
    ),
    # 11. Dylan Harper — 2025 R1 P2 rookie scale.
    *rookie(
        "harper-2025-sas",
        1642844,
        SAS,
        2025,
        S["harper"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 12. Carter Bryant — 2025 R1 P14 rookie scale.
    *rookie(
        "bryant-2025-sas",
        1642868,
        SAS,
        2025,
        S["bryant"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 13. Jayden Quaintance — 2026 R1 P20 rookie scale.
    *rookie(
        "quaintance-2026-sas",
        1643519,
        SAS,
        2026,
        S["quaintance"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
    # 14. Tarris Reed Jr. — 2026 R1 P26 rookie scale.
    *rookie(
        "reed-2026-sas",
        1643542,
        SAS,
        2026,
        S["reed"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
]

if __name__ == "__main__":
    write("sas_2026-27.csv", ROWS)
