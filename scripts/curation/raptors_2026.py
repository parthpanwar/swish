"""Toronto Raptors contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import ROOKIE_NOTE, contract, rookie, veteran_years, write

TOR = 1610612761
LAC = 1610612746
NYK = 1610612752
MIN = 1610612750

S = {
    "barnes": "https://www.hoopsrumors.com/2024/07/scottie-barnes-signs-max-extension-with-raptors.html",
    "quickley": "https://www.hoopsrumors.com/2024/07/immanuel-quickley-signs-five-year-deal-with-raptors.html",
    "poeltl": "https://www.hoopsrumors.com/2023/07/raptors-sign-jakob-poeltl-to-four-year-deal.html",
    "leonard": "https://www.hoopsrumors.com/2024/01/kawhi-leonard-signs-three-year-extension-with-clippers.html",
    "barrett": "https://www.hoopsrumors.com/2022/09/rj-barrett-signs-four-year-extension-with-knicks.html",
    "anderson": "https://www.hoopsrumors.com/2024/07/kyle-anderson-agrees-to-sign-and-trade-with-warriors.html",
    "tjd": "https://www.hoopsrumors.com/2023/07/warriors-sign-trayce-jackson-davis-to-four-year-deal.html",
    "shead": "https://www.hoopsrumors.com/2024/07/raptors-sign-jamal-shead-to-three-year-contract.html",
    "battle": "https://www.hoopsrumors.com/2025/02/raptors-convert-jamison-battle-to-three-year-standard-contract.html",
    "martin": "https://www.hoopsrumors.com/2025/07/raptors-sign-alijah-martin-to-two-year-deal.html",
    "bradley": "https://www.hoopsrumors.com/2026/07/raptors-sign-jaden-bradley-to-four-year-deal.html",
    "walter": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "murray_boyles": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "graves": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Scottie Barnes — 5-yr max rookie extension signed July 2024 with TOR (starts 2025-26).
    *contract(
        "barnes-2024-tor-ext",
        1630567,
        TOR,
        signed="2024-07-08",
        ctype="extension",
        via="bird",
        total=225_000_000,
        notes="Five-year rookie max extension starting 2025-26. No options.",
        seasons=veteran_years(2025, 5, S["barnes"], final_option="none"),
    ),
    # 2. Immanuel Quickley — 5-yr $175M contract signed July 2024 with TOR (starts 2024-25).
    *contract(
        "quickley-2024-tor",
        1630193,
        TOR,
        signed="2024-07-08",
        ctype="veteran",
        via="bird",
        total=175_000_000,
        notes="Five-year contract signed July 2024. No options.",
        seasons=veteran_years(2024, 5, S["quickley"], final_option="none"),
    ),
    # 3. Jakob Poeltl — 4-yr $80M contract signed July 2023 with TOR (starts 2023-24; 2026-27 player option).
    *contract(
        "poeltl-2023-tor",
        1627751,
        TOR,
        signed="2023-07-06",
        ctype="veteran",
        via="bird",
        total=80_000_000,
        notes="Four-year contract signed July 2023 with 2026-27 player option.",
        seasons=veteran_years(2023, 4, S["poeltl"], final_option="player"),
    ),
    # 4. Kawhi Leonard — 3-yr $152.4M extension signed Jan 2024 with LAC (starts 2024-25; traded to TOR).
    *contract(
        "leonard-2024-lac-ext",
        202695,
        LAC,
        signed="2024-01-10",
        ctype="extension",
        via="bird",
        total=152_400_000,
        notes="Three-year veteran extension starting 2024-25 with no options. Traded to TOR.",
        seasons=veteran_years(2024, 3, S["leonard"], final_option="none"),
    ),
    # 5. RJ Barrett — 4-yr $107M extension signed Sept 2022 with NYK (starts 2023-24; traded to TOR).
    *contract(
        "barrett-2022-nyk-ext",
        1629628,
        NYK,
        signed="2022-09-01",
        ctype="extension",
        via="bird",
        total=107_000_000,
        notes="Four-year rookie extension starting 2023-24. Traded to TOR.",
        seasons=veteran_years(2023, 4, S["barrett"], final_option="none"),
    ),
    # 6. Kyle Anderson — 3-yr $27M contract signed July 2024 (starts 2024-25; traded to TOR).
    *contract(
        "anderson-2024-gsw",
        203937,
        MIN,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=27_000_000,
        notes="Three-year contract signed July 2024. Final year non-guaranteed. Traded to TOR.",
        seasons=veteran_years(2024, 3, S["anderson"], final_option="none"),
    ),
    # 7. Trayce Jackson-Davis — 4-yr rookie deal signed July 2023 (starts 2023-24; 2026-27 team option exercised).
    *contract(
        "jackson-davis-2023-gsw",
        1631218,
        TOR,
        signed="2023-07-06",
        ctype="minimum",
        via="minimum",
        total=7_639_302,
        notes="Four-year second-round pick contract starting 2023-24. 2026-27 team option exercised.",
        seasons=[
            {"season": "2023-24", "src": S["tjd"], "option": "none"},
            {"season": "2024-25", "src": S["tjd"], "option": "none"},
            {"season": "2025-26", "src": S["tjd"], "option": "team", "decision": "exercised"},
            {"season": "2026-27", "src": S["tjd"], "option": "team", "decision": "exercised"},
        ],
    ),
    # 8. Jamal Shead — 3-yr deal signed July 2024 with TOR (starts 2024-25; 2026-27 team option exercised).
    *contract(
        "shead-2024-tor",
        1642347,
        TOR,
        signed="2024-07-08",
        ctype="minimum",
        via="minimum",
        total=6_110_000,
        notes="Three-year second-round contract starting 2024-25 with 2026-27 team option exercised.",
        seasons=[
            {"season": "2024-25", "src": S["shead"], "option": "none"},
            {"season": "2025-26", "src": S["shead"], "option": "none"},
            {"season": "2026-27", "src": S["shead"], "option": "team", "decision": "exercised"},
        ],
    ),
    # 9. Jamison Battle — 3-yr $5.25M conversion signed Feb 2025 with TOR (starts 2024-25).
    *contract(
        "battle-2025-tor",
        1642419,
        TOR,
        signed="2025-02-07",
        ctype="veteran",
        via="room_mle",
        total=5_250_000,
        notes="Three-year standard contract converted Feb 2025.",
        seasons=veteran_years(2024, 3, S["battle"], final_option="none"),
    ),
    # 10. Alijah Martin — 2-yr $4.8M deal signed July 2025 with TOR (starts 2025-26).
    *contract(
        "martin-2025-tor",
        1642918,
        TOR,
        signed="2025-07-06",
        ctype="veteran",
        via="minimum",
        total=4_800_000,
        notes="Two-year contract signed July 2025.",
        seasons=veteran_years(2025, 2, S["martin"], final_option="none"),
    ),
    # 11. Jaden Bradley — 4-yr $9.26M deal signed July 2026 with TOR (starts 2026-27).
    *contract(
        "bradley-2026-tor",
        1643558,
        TOR,
        signed="2026-07-08",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=9_264_648,
        notes="Four-year contract signed July 2026.",
        seasons=veteran_years(2026, 4, S["bradley"], final_option="unknown"),
    ),
    # 12. Ja'Kobe Walter — 2024 R1 P19 rookie scale.
    *rookie(
        "walter-2024-tor",
        1642266,
        TOR,
        2024,
        S["walter"],
        signed="2024-07-04",
        y3=("exercised", S["walter"]),
        notes=ROOKIE_NOTE,
    ),
    # 13. Collin Murray-Boyles — 2025 R1 P9 rookie scale.
    *rookie(
        "murray-boyles-2025-tor",
        1642867,
        TOR,
        2025,
        S["murray_boyles"],
        signed="2025-07-04",
        notes=ROOKIE_NOTE,
    ),
    # 14. Allen Graves — 2026 R1 P19 rookie scale.
    *rookie(
        "graves-2026-tor",
        1643512,
        TOR,
        2026,
        S["graves"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
]

if __name__ == "__main__":
    write("tor_2026-27.csv", ROWS)
