"""LA Clippers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

LAC = 1610612746
CLE = 1610612739
TOR = 1610612761
IND = 1610612754

S = {
    "garland": "https://www.hoopsrumors.com/2022/07/cavaliers-darius-garland-agree-to-five-year-max-extension.html",
    "ingram": "https://www.hoopsrumors.com/2025/02/raptors-sign-brandon-ingram-to-three-year-extension.html",
    "hachimura": "https://www.hoopsrumors.com/2026/07/clippers-sign-rui-hachimura-to-two-year-deal.html",
    "strus": "https://www.hoopsrumors.com/2023/07/cavaliers-acquire-max-strus-via-sign-and-trade.html",
    "beal": "https://www.hoopsrumors.com/2026/08/clippers-re-sign-bradley-beal-to-two-year-contract.html",
    "jones": "https://www.hoopsrumors.com/2024/06/clippers-sign-derrick-jones-to-three-year-deal.html",
    "lopez": "https://www.hoopsrumors.com/2025/07/clippers-sign-brook-lopez-to-two-year-contract.html",
    "jackson": "https://www.hoopsrumors.com/2025/07/pacers-re-sign-isaiah-jackson-to-three-year-deal.html",
    "dick": "https://www.hoopsrumors.com/2025/10/raptors-exercise-2026-27-option-on-gradey-dick.html",
    "dunn": "https://www.hoopsrumors.com/2024/07/clippers-sign-kris-dunn-to-three-year-contract.html",
    "jmiller": "https://www.hoopsrumors.com/2023/07/clippers-sign-second-round-pick-jordan-miller.html",
    "bmiller": "https://www.hoopsrumors.com/2026/07/clippers-sign-second-round-pick-baba-miller.html",
    "sanders": "https://www.hoopsrumors.com/2025/07/clippers-sign-kobe-sanders.html",
    "wagler": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "niederhauser": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
}

ROWS = [
    # 1. Darius Garland — 5-yr max rookie extension signed July 2022 with CLE (starts 2023-24; traded to LAC Feb 2026).
    *contract(
        "garland-2022-cle-ext",
        1629636,
        CLE,
        signed="2022-07-08",
        ctype="extension",
        via="bird",
        total=197_230_450,
        notes="Five-year designated rookie max extension starting 2023-24. Traded to LAC Feb 2026.",
        seasons=veteran_years(2023, 5, S["garland"], final_option="none"),
    ),
    # 2. Brandon Ingram — 3-yr $120M extension signed Feb 2025 with TOR (starts 2025-26; 2027-28 player option; traded to LAC Sept 2026).
    *contract(
        "ingram-2025-tor-ext",
        1627742,
        TOR,
        signed="2025-02-10",
        ctype="extension",
        via="bird",
        total=120_000_000,
        notes="Three-year $120M extension starting 2025-26 with 2027-28 player option ($40M in 2026-27). Traded to LAC Sept 2026.",
        seasons=veteran_years(
            2025,
            3,
            S["ingram"],
            final_option="player",
            final_decision="pending",
            salaries={2026: (40_000_000, "exact")},
        ),
    ),
    # 3. Rui Hachimura — 2-yr $28M contract signed July 2026 with LAC (2027-28 team option).
    *contract(
        "hachimura-2026-lac",
        1629060,
        LAC,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=28_000_000,
        notes="Two-year $28M contract signed July 2026 with 2027-28 team option.",
        seasons=veteran_years(
            2026, 2, S["hachimura"], final_option="team", final_decision="pending"
        ),
    ),
    # 4. Max Strus — 4-yr $63M sign-and-trade signed July 2023 with CLE (traded to LAC Aug 2026).
    *contract(
        "strus-2023-cle",
        1629622,
        CLE,
        signed="2023-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=63_000_000,
        notes="Four-year $63M sign-and-trade deal signed July 2023. Traded to LAC Aug 2026.",
        seasons=veteran_years(2023, 4, S["strus"], final_option="none"),
    ),
    # 5. Bradley Beal — 2-yr $13.2M deal signed Aug 2026 with LAC (2027-28 player option).
    *contract(
        "beal-2026-lac",
        203078,
        LAC,
        signed="2026-08-05",
        ctype="veteran",
        via="non_bird",
        total=13_200_000,
        notes="Two-year $13.2M contract signed Aug 2026 with 2027-28 player option.",
        seasons=veteran_years(2026, 2, S["beal"], final_option="player", final_decision="pending"),
    ),
    # 6. Derrick Jones Jr. — 3-yr $30M fully guaranteed contract signed June 2024 with LAC.
    *contract(
        "jones-2024-lac",
        1627884,
        LAC,
        signed="2024-06-30",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=30_000_000,
        notes="Three-year $30M fully guaranteed deal signed June 2024 ($10M/yr).",
        seasons=veteran_years(
            2024, 3, S["jones"], final_option="none", salaries={2026: (10_000_000, "exact")}
        ),
    ),
    # 7. Brook Lopez — 2-yr $18M contract signed July 2025 with LAC; 2026-27 team option exercised ($9.2M).
    *contract(
        "lopez-2025-lac",
        201572,
        LAC,
        signed="2025-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=18_000_000,
        notes="Two-year $18M deal signed July 2025; team option exercised for 2026-27 ($9.2M).",
        seasons=veteran_years(
            2025,
            2,
            S["lopez"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (9_200_000, "exact")},
        ),
    ),
    # 8. Isaiah Jackson — 3-yr $21M contract signed July 2025 with IND (traded to LAC Feb 2026).
    *contract(
        "jackson-2025-ind",
        1630543,
        IND,
        signed="2025-07-06",
        ctype="veteran",
        via="bird",
        total=21_000_000,
        notes="Three-year $21M contract signed July 2025 with IND. Traded to LAC Feb 2026.",
        seasons=veteran_years(2025, 3, S["jackson"], final_option="none"),
    ),
    # 9. Gradey Dick — 2023 Rd 1 Pick 13 rookie scale contract (2026-27 option exercised; traded to LAC Sept 2026).
    *contract(
        "dick-2023-tor-rookie",
        1641711,
        TOR,
        signed="2023-07-03",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 13 rookie contract; fourth-year option exercised for 2026-27 ($7.13M). Traded to LAC Sept 2026.",
        seasons=veteran_years(
            2023,
            4,
            S["dick"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (7_131_511, "exact")},
        ),
    ),
    # 10. Kris Dunn — 3-yr $16.3M contract signed July 2024 with LAC.
    *contract(
        "dunn-2024-lac",
        1627739,
        LAC,
        signed="2024-07-18",
        ctype="veteran",
        via="early_bird",
        total=16_279_200,
        notes="Three-year $16.3M contract signed July 2024 ($5.7M in 2026-27).",
        seasons=veteran_years(
            2024,
            3,
            S["dunn"],
            final_option="none",
            salaries={2026: (5_700_000, "exact")},
        ),
    ),
    # 11. Jordan Miller — 4-yr contract signed July 2023 with LAC.
    *contract(
        "miller-2023-lac",
        1641757,
        LAC,
        signed="2023-07-07",
        ctype="minimum",
        via="minimum",
        notes="Four-year contract signed July 2023; team option for 2026-27.",
        seasons=veteran_years(
            2023, 4, S["jmiller"], final_option="team", final_decision="exercised"
        ),
    ),
    # 12. Kobe Sanders — minimum contract signed July 2025.
    *contract(
        "sanders-2025-lac",
        1642920,
        LAC,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2025.",
        seasons=veteran_years(2025, 2, S["sanders"], final_option="team", final_decision="pending"),
    ),
    # 13. Baba Miller — 2026 2nd round contract (pick 36).
    *contract(
        "miller-2026-lac",
        1642394,
        LAC,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="2026 Rd 2 Pick 36 minimum contract.",
        seasons=veteran_years(2026, 3, S["bmiller"], final_option="team", final_decision="pending"),
    ),
    # 14. Keaton Wagler — 2026 Rd 1 Pick 5 rookie scale contract
    *rookie(
        "wagler-2026-lac-rookie",
        1643413,
        LAC,
        draft_year=2026,
        src=S["wagler"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 15. Yanic Konan Niederhäuser — 2025 Rd 1 Pick 30 rookie scale contract
    *rookie(
        "niederhauser-2025-lac-rookie",
        1642949,
        LAC,
        draft_year=2025,
        src=S["niederhauser"],
        signed="2025-07-04",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("lac_2026-27.csv", ROWS)
