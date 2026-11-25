"""Detroit Pistons contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

DET = 1610612765
MIA = 1610612748
OKC = 1610612760
LAC = 1610612746
MIL = 1610612749

S = {
    "cunningham": "https://www.hoopsrumors.com/2024/07/pistons-sign-cade-cunningham-to-five-year-max-extension.html",
    "duren": "https://www.hoopsrumors.com/2025/10/pistons-sign-jalen-duren-to-five-year-extension.html",
    "collins": "https://www.hoopsrumors.com/2026/07/pistons-acquire-john-collins-via-sign-and-trade.html",
    "robinson": "https://www.hoopsrumors.com/2025/07/pistons-acquire-duncan-robinson-via-sign-and-trade.html",
    "joe": "https://www.hoopsrumors.com/2024/07/thunder-sign-isaiah-joe-to-four-year-deal.html",
    "thompson": "https://www.hoopsrumors.com/2025/10/pistons-exercise-2026-27-option-on-ausar-thompson.html",
    "huerter": "https://www.hoopsrumors.com/2026/06/pistons-re-sign-kevin-huerter-to-three-year-contract.html",
    "reed": "https://www.hoopsrumors.com/2025/07/pistons-re-sign-paul-reed-to-two-year-contract.html",
    "prince": "https://www.hoopsrumors.com/2025/07/bucks-re-sign-taurean-prince-to-two-year-deal.html",
    "green": "https://www.hoopsrumors.com/2025/08/pistons-sign-javonte-green.html",
    "jenkins": "https://www.hoopsrumors.com/2026/07/pistons-sign-daniss-jenkins.html",
    "lanier": "https://www.hoopsrumors.com/2025/07/pistons-sign-second-round-pick-chaz-lanier.html",
    "smith": "https://www.hoopsrumors.com/2026/07/pistons-sign-tolu-smith.html",
    "holland": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "okorie": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Cade Cunningham — 5-yr max rookie extension signed July 2024 (starts 2025-26).
    *contract(
        "cunningham-2024-det-ext",
        1630595,
        DET,
        signed="2024-07-10",
        ctype="extension",
        via="bird",
        total=224_000_000,
        notes="Five-year designated rookie max extension starting 2025-26.",
        seasons=veteran_years(2025, 5, S["cunningham"], final_option="none"),
    ),
    # 2. Jalen Duren — 5-yr $200M extension signed Oct 2025 (starts 2026-27).
    *contract(
        "duren-2025-det-ext",
        1631105,
        DET,
        signed="2025-10-20",
        ctype="extension",
        via="bird",
        total=200_000_000,
        notes="Five-year $200M fully guaranteed rookie scale extension starting 2026-27.",
        seasons=veteran_years(2026, 5, S["duren"], final_option="none"),
    ),
    # 3. John Collins — 3-yr $51M sign-and-trade signed July 2026 with DET.
    *contract(
        "collins-2026-det",
        1628381,
        DET,
        signed="2026-07-08",
        ctype="veteran",
        via="bird",
        total=51_000_000,
        notes="Three-year $51M sign-and-trade contract signed July 2026.",
        seasons=veteran_years(2026, 3, S["collins"], final_option="none"),
    ),
    # 4. Duncan Robinson — 3-yr $48M contract signed July 2025 with DET.
    *contract(
        "robinson-2025-det",
        1629130,
        DET,
        signed="2025-07-07",
        ctype="veteran",
        via="bird",
        total=48_000_000,
        notes="Three-year $48M deal signed July 2025.",
        seasons=veteran_years(2025, 3, S["robinson"], final_option="none"),
    ),
    # 5. Isaiah Joe — 4-yr $48M contract signed July 2024 with OKC (traded to DET July 2026).
    *contract(
        "joe-2024-okc",
        1630198,
        OKC,
        signed="2024-07-07",
        ctype="veteran",
        via="early_bird",
        total=48_000_000,
        notes="Four-year $48M deal signed July 2024 with OKC. Traded to DET July 2026.",
        seasons=veteran_years(2024, 4, S["joe"], final_option="none"),
    ),
    # 6. Ausar Thompson — 2023 Rd 1 Pick 5 rookie scale contract (2026-27 fourth-year option exercised).
    *contract(
        "thompson-2023-det-rookie",
        1641709,
        DET,
        signed="2023-07-02",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 5 rookie contract; fourth-year option exercised for 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["thompson"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (11_117_925, "exact")},
        ),
    ),
    # 7. Kevin Huerter — 3-yr $27M contract signed June 2026 with DET (2028-29 team option).
    *contract(
        "huerter-2026-det",
        1628989,
        DET,
        signed="2026-06-30",
        ctype="veteran",
        via="early_bird",
        total=27_000_000,
        notes="Three-year $27M deal signed June 2026 with 2028-29 team option.",
        seasons=veteran_years(2026, 3, S["huerter"], final_option="team", final_decision="pending"),
    ),
    # 8. Paul Reed — 2-yr $11M contract signed July 2025; 2026-27 salary fully guaranteed ($5.6M).
    *contract(
        "reed-2025-det",
        1630194,
        DET,
        signed="2025-07-08",
        ctype="veteran",
        via="room_mle",
        total=11_000_000,
        notes="Two-year $11M contract signed July 2025; 2026-27 guaranteed ($5.6M).",
        seasons=veteran_years(
            2025, 2, S["reed"], final_option="none", salaries={2026: (5_602_689, "exact")}
        ),
    ),
    # 9. Taurean Prince — 2-yr contract signed July 2025 with MIL; 2026-27 player option exercised ($3.8M).
    *contract(
        "prince-2025-mil",
        1627752,
        MIL,
        signed="2025-07-07",
        ctype="minimum",
        via="minimum",
        notes="Two-year minimum deal signed July 2025; player option exercised for 2026-27. Traded to DET July 2026.",
        seasons=veteran_years(
            2025,
            2,
            S["prince"],
            final_option="player",
            final_decision="exercised",
            salaries={2026: (3_815_861, "exact")},
        ),
    ),
    # 10. Javonte Green — 2-yr minimum deal signed Aug 2025 with DET.
    *contract(
        "green-2025-det",
        1629750,
        DET,
        signed="2025-08-14",
        ctype="minimum",
        via="minimum",
        notes="Two-year minimum deal signed Aug 2025.",
        seasons=veteran_years(2025, 2, S["green"], final_option="none"),
    ),
    # 11. Daniss Jenkins — minimum contract signed July 2026.
    *contract(
        "jenkins-2026-det",
        1642450,
        DET,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["jenkins"], final_option="team", final_decision="pending"),
    ),
    # 12. Chaz Lanier — 2025 2nd round contract (pick 37).
    *contract(
        "lanier-2025-det",
        1642404,
        DET,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        notes="2025 Rd 2 Pick 37 minimum contract.",
        seasons=veteran_years(2025, 3, S["lanier"], final_option="team", final_decision="pending"),
    ),
    # 13. Tolu Smith — minimum contract signed July 2026.
    *contract(
        "smith-2026-det",
        1642449,
        DET,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["smith"], final_option="team", final_decision="pending"),
    ),
    # 14. Ronald Holland II — 2024 Rd 1 Pick 5 rookie scale contract
    *rookie(
        "holland-2024-det-rookie",
        1641842,
        DET,
        draft_year=2024,
        src=S["holland"],
        signed="2024-07-06",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
    # 15. Ebuka Okorie — 2026 Rd 1 Pick 17 rookie scale contract
    *rookie(
        "okorie-2026-det-rookie",
        1643536,
        DET,
        draft_year=2026,
        src=S["okorie"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("det_2026-27.csv", ROWS)
