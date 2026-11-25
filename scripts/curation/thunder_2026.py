"""Oklahoma City Thunder contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

OKC = 1610612760
CHI = 1610612741
PHI = 1610612755
SAC = 1610612758

S = {
    "sga": "https://www.hoopsrumors.com/2021/08/shai-gilgeous-alexander-signs-max-rookie-scale-extension-with-thunder.html",
    "hartenstein": "https://www.hoopsrumors.com/2024/07/thunder-sign-isaiah-hartenstein-to-three-year-contract.html",
    "caruso": "https://www.hoopsrumors.com/2024/12/alex-caruso-signs-four-year-extension-with-thunder.html",
    "holmgren": "https://www.hoopsrumors.com/2025/07/thunder-sign-chet-holmgren-to-five-year-max-extension.html",
    "williams_j": "https://www.hoopsrumors.com/2025/07/thunder-sign-jalen-williams-to-five-year-max-extension.html",
    "williams_k": "https://www.hoopsrumors.com/2022/07/kenrich-williams-signs-four-year-extension-with-thunder.html",
    "williams_jay": "https://www.hoopsrumors.com/2025/06/thunder-sign-jaylin-williams-to-three-year-extension.html",
    "mitchell": "https://www.hoopsrumors.com/2025/07/thunder-re-sign-ajay-mitchell-to-three-year-deal.html",
    "wallace": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "topic": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "mccain": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "sorber": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "clifford": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "mara": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "stirtz": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Shai Gilgeous-Alexander — 5-yr max rookie extension signed August 2021. 2026-27 is final season.
    # Total $179.3M (~$35.86M/yr average; 2026-27 is Year 5).
    *contract(
        "gilgeous-alexander-2021-okc-ext",
        1628983,
        OKC,
        signed="2021-08-06",
        ctype="extension",
        via="bird",
        total=179_300_000,
        notes="Five-year designated rookie max extension signed August 2021 (2022-23 to 2026-27).",
        seasons=veteran_years(2022, 5, S["sga"], final_option="none"),
    ),
    # 2. Isaiah Hartenstein — 3-yr $87M contract signed July 2024 with OKC (team option in 2026-27).
    # 2026-27 option salary is $28,500,000.
    *contract(
        "hartenstein-2024-okc",
        1628392,
        OKC,
        signed="2024-07-06",
        ctype="veteran",
        via="cap_room",
        total=87_000_000,
        notes="Three-year $87M deal signed July 2024; third-year team option for 2026-27.",
        seasons=veteran_years(
            2024,
            3,
            S["hartenstein"],
            final_option="team",
            final_decision="pending",
            salaries={2026: (28_500_000, "exact")},
        ),
    ),
    # 3. Alex Caruso — 4-yr $81M veteran extension signed Dec 2024 (starts 2025-26).
    # 2025-26: $18,102,000; 2026-27: $19,550,160 (8% raise).
    *contract(
        "caruso-2024-okc-ext",
        1627936,
        OKC,
        signed="2024-12-22",
        ctype="extension",
        via="bird",
        total=81_000_000,
        notes="Four-year veteran extension signed Dec 2024 starting 2025-26.",
        seasons=veteran_years(
            2025,
            4,
            S["caruso"],
            final_option="none",
            salaries={2025: (18_102_000, "exact"), 2026: (19_550_160, "exact")},
        ),
    ),
    # 4. Chet Holmgren — 5-yr max rookie scale extension signed July 2025 (starts 2026-27).
    # 25% max designated rookie extension ($240M total baseline).
    *contract(
        "holmgren-2025-okc-ext",
        1631096,
        OKC,
        signed="2025-07-13",
        ctype="extension",
        via="bird",
        total=240_000_000,
        notes="Five-year designated rookie max extension signed July 2025 starting 2026-27.",
        seasons=veteran_years(2026, 5, S["holmgren"], final_option="none"),
    ),
    # 5. Jalen Williams — 5-yr max rookie scale extension signed July 2025 (starts 2026-27).
    # 25% max designated rookie extension ($240M total baseline).
    *contract(
        "williams-2025-okc-ext",
        1631114,
        OKC,
        signed="2025-07-13",
        ctype="extension",
        via="bird",
        total=240_000_000,
        notes="Five-year designated rookie max extension signed July 2025 starting 2026-27.",
        seasons=veteran_years(2026, 5, S["williams_j"], final_option="none"),
    ),
    # 6. Kenrich Williams — 4-yr $27.2M extension signed July 2022 (2023-24 to 2026-27).
    # 2026-27 is team option for $7,163,000.
    *contract(
        "williams-2022-okc-ext",
        1629026,
        OKC,
        signed="2022-07-20",
        ctype="extension",
        via="bird",
        total=27_200_000,
        notes="Four-year extension signed July 2022 starting 2023-24 with 2026-27 team option.",
        seasons=veteran_years(
            2023,
            4,
            S["williams_k"],
            final_option="team",
            final_decision="pending",
            salaries={2026: (7_163_000, "exact")},
        ),
    ),
    # 7. Jaylin Williams — 3-yr $24M contract extension signed June 2025 (starts 2025-26).
    # 2026-27 salary ~$7.77M.
    *contract(
        "williams-2025-okc",
        1631119,
        OKC,
        signed="2025-06-29",
        ctype="extension",
        via="early_bird",
        total=24_000_000,
        notes="Three-year $24M veteran extension starting 2025-26 with 2027-28 team option.",
        seasons=veteran_years(
            2025,
            3,
            S["williams_jay"],
            final_option="team",
            final_decision="pending",
            salaries={2026: (7_770_000, "exact")},
        ),
    ),
    # 8. Ajay Mitchell — 3-yr $8.7M contract signed July 2025 (starts 2025-26).
    # 2026-27 salary is $2,850,000.
    *contract(
        "mitchell-2025-okc",
        1642349,
        OKC,
        signed="2025-07-06",
        ctype="veteran",
        via="minimum",
        total=8_700_000,
        notes="Three-year $8.7M deal signed July 2025; 2027-28 team option.",
        seasons=veteran_years(
            2025,
            3,
            S["mitchell"],
            final_option="team",
            final_decision="pending",
            salaries={2026: (2_850_000, "exact")},
        ),
    ),
    # 9. Cason Wallace — 4-yr 2023 Rd 1 Pick 10 rookie scale contract (2026-27 team option exercised).
    # 2026-27 salary is $7,420,806.
    *contract(
        "wallace-2023-okc-rookie",
        1641717,
        OKC,
        signed="2023-07-06",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 10 rookie scale contract; fourth-year option exercised for 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["wallace"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (7_420_806, "exact")},
        ),
    ),
    # 10. Nikola Topić — 2024 Rd 1 Pick 12 rookie scale contract
    *rookie(
        "topic-2024-okc-rookie",
        1642260,
        OKC,
        draft_year=2024,
        src=S["topic"],
        signed="2024-07-06",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
    # 11. Jared McCain — 2024 Rd 1 Pick 16 rookie scale contract (traded to OKC Feb 2026).
    *rookie(
        "mccain-2024-phi-rookie",
        1642272,
        PHI,
        draft_year=2024,
        src=S["mccain"],
        signed="2024-07-04",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
    # 12. Thomas Sorber — 2025 Rd 1 Pick 15 rookie scale contract
    *rookie(
        "sorber-2025-okc-rookie",
        1642850,
        OKC,
        draft_year=2025,
        src=S["sorber"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 13. Nique Clifford — 2025 Rd 1 Pick 24 rookie scale contract (traded from SAC Nov 2026).
    *rookie(
        "clifford-2025-sac-rookie",
        1642363,
        SAC,
        draft_year=2025,
        src=S["clifford"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 14. Aday Mara — 2026 Rd 1 Pick 12 rookie scale contract
    *rookie(
        "mara-2026-okc-rookie",
        1643530,
        OKC,
        draft_year=2026,
        src=S["mara"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 15. Bennett Stirtz — 2026 Rd 1 Pick 16 rookie scale contract
    *rookie(
        "stirtz-2026-okc-rookie",
        1642892,
        OKC,
        draft_year=2026,
        src=S["stirtz"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("okc_2026-27.csv", ROWS)
