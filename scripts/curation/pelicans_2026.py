"""New Orleans Pelicans contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

NOP = 1610612740
ATL = 1610612737
GSW = 1610612744
WAS = 1610612764
MIL = 1610612749

S = {
    "zion": "https://www.hoopsrumors.com/2022/07/pelicans-zion-williamson-nearing-five-year-extension.html",
    "murray": "https://www.hoopsrumors.com/2023/07/hawks-dejounte-murray-agree-to-four-year-extension.html",
    "poole": "https://www.hoopsrumors.com/2022/10/warriors-jordan-poole-finalizing-four-year-extension.html",
    "jones": "https://www.hoopsrumors.com/2023/06/pelicans-re-signing-herbert-jones-to-four-year-contract.html",
    "murphy": "https://www.hoopsrumors.com/2024/10/pelicans-trey-murphy-agree-to-four-year-extension.html",
    "bey": "https://www.hoopsrumors.com/2024/07/wizards-saddiq-bey-agree-to-three-year-deal.html",
    "mathurin": "https://www.hoopsrumors.com/2026/09/bennedict-mathurin-signs-two-year-contract-with-pelicans.html",
    "mcgowens": "https://www.hoopsrumors.com/2026/02/pelicans-to-sign-bryce-mcgowens-to-three-year-deal.html",
    "matkovic": "https://www.hoopsrumors.com/2024/07/contract-details-mobley-k-johnson-bona-matkovic.html",
    "watford": "https://www.hoopsrumors.com/2026/08/contract-details-highsmith-watford-beal-pedulla-smith.html",
    "jordan": "https://www.hoopsrumors.com/2026/07/deandre-jordan-to-re-sign-with-pelicans.html",
    "rookie_2024": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "rookie_2025": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
}

ROWS = [
    # 1. Zion Williamson — 5-yr max rookie extension signed July 2022 (starts 2023-24).
    *contract(
        "williamson-2022-nop-ext",
        1629627,
        NOP,
        signed="2022-07-06",
        ctype="extension",
        via="bird",
        total=197_230_450,
        notes="Five-year designated rookie max extension starting 2023-24. No option.",
        seasons=veteran_years(2023, 5, S["zion"], final_option="none"),
    ),
    # 2. Dejounte Murray — 4-yr $114M extension signed July 2023 with ATL (starts 2024-25; traded to NOP June 2024).
    *contract(
        "murray-2023-atl-ext",
        1627749,
        ATL,
        signed="2023-07-09",
        ctype="extension",
        via="bird",
        total=114_000_000,
        notes="Four-year veteran extension starting 2024-25. 2027-28 is a player option. Traded to NOP June 2024.",
        seasons=veteran_years(2024, 4, S["murray"], final_option="player"),
    ),
    # 3. Jordan Poole — 4-yr $128M extension signed Oct 2022 with GSW (starts 2023-24; traded to WAS, then NOP).
    *contract(
        "poole-2022-gsw-ext",
        1629673,
        GSW,
        signed="2022-10-15",
        ctype="extension",
        via="bird",
        total=128_000_000,
        notes="Four-year rookie extension starting 2023-24. No option.",
        seasons=veteran_years(2023, 4, S["poole"], final_option="none"),
    ),
    # 4. Herbert Jones — 4-yr $54M contract signed June 2023 with NOP.
    *contract(
        "jones-2023-nop",
        1630529,
        NOP,
        signed="2023-06-30",
        ctype="veteran",
        via="early_bird",
        total=54_000_000,
        notes="Four-year deal signed June 2023.",
        seasons=veteran_years(2023, 4, S["jones"], final_option="none"),
    ),
    # 5. Trey Murphy III — 4-yr $112M extension signed Oct 2024 with NOP (starts 2025-26).
    *contract(
        "murphy-2024-nop-ext",
        1630530,
        NOP,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=112_000_000,
        notes="Four-year rookie extension starting 2025-26. No option.",
        seasons=veteran_years(2025, 4, S["murphy"], final_option="none"),
    ),
    # 6. Saddiq Bey — 3-yr $20M contract signed July 2024 with WAS (starts 2024-25; traded to NOP; 2026-27 salary $6.56M).
    *contract(
        "bey-2024-was",
        1630180,
        WAS,
        signed="2024-07-12",
        ctype="veteran",
        via="room_mle",
        total=20_000_000,
        notes="Three-year contract signed with WAS, traded to NOP. 2026-27 salary is $6,560,000.",
        seasons=veteran_years(
            2024, 3, S["bey"], final_option="none", salaries={2026: (6_560_000, "exact")}
        ),
    ),
    # 7. Bennedict Mathurin — 2-yr $16M contract signed Sept 2026 with NOP (starts 2026-27).
    *contract(
        "mathurin-2026-nop",
        1631097,
        NOP,
        signed="2026-09-08",
        ctype="veteran",
        via="cap_room",
        total=16_000_000,
        notes="Two-year $16M contract signed Sept 2026. 2027-28 is player option.",
        seasons=veteran_years(2026, 2, S["mathurin"], final_option="player"),
    ),
    # 8. Bryce McGowens — 3-yr standard conversion signed Feb 2026 with NOP.
    *contract(
        "mcgowens-2026-nop",
        1631121,
        NOP,
        signed="2026-02-12",
        ctype="veteran",
        via="minimum",
        notes="Three-year standard contract converting two-way deal.",
        seasons=veteran_years(2025, 3, S["mcgowens"], final_option="unknown"),
    ),
    # 9. Karlo Matković — 3-yr $5.65M contract signed July 2024 with NOP.
    *contract(
        "matkovic-2024-nop",
        1631255,
        NOP,
        signed="2024-07-14",
        ctype="veteran",
        via="minimum",
        total=5_650_000,
        notes="Three-year deal. Third year 2026-27 is team option.",
        seasons=veteran_years(
            2024, 3, S["matkovic"], final_option="team", final_decision="exercised"
        ),
    ),
    # 10. Trendon Watford — 1-yr minimum-salary deal signed Aug 2026 with NOP.
    *contract(
        "watford-2026-nop",
        1630570,
        NOP,
        signed="2026-08-08",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum-salary contract signed August 2026.",
        seasons=veteran_years(2026, 1, S["watford"], final_option="none"),
    ),
    # 11. DeAndre Jordan — 1-yr minimum-salary contract signed July 2026 with NOP.
    *contract(
        "jordan-2026-nop",
        201599,
        NOP,
        signed="2026-07-11",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum-salary contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["jordan"], final_option="none"),
    ),
    # 12. Yves Missi — 2024 Round 1 Pick 21.
    *rookie(
        "missi-2024-nop",
        1642274,
        NOP,
        2024,
        S["rookie_2024"],
        signed="2024-07-06",
        y3=("exercised", S["rookie_2024"]),
    ),
    # 13. AJ Johnson — 2024 Round 1 Pick 23 (signed with MIL, traded to NOP).
    *rookie(
        "johnson-2024-mil",
        1642358,
        MIL,
        2024,
        S["rookie_2024"],
        signed="2024-07-05",
        y3=("exercised", S["rookie_2024"]),
    ),
    # 14. Derik Queen — 2025 Round 1 Pick 13.
    *rookie(
        "queen-2025-nop",
        1642852,
        NOP,
        2025,
        S["rookie_2025"],
        signed="2025-07-04",
    ),
    # 15. Jeremiah Fears — 2025 Round 1 Pick 7.
    *rookie(
        "fears-2025-nop",
        1642847,
        NOP,
        2025,
        S["rookie_2025"],
        signed="2025-07-04",
    ),
]

if __name__ == "__main__":
    write("nop_2026-27.csv", ROWS)
