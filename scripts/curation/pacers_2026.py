"""Indiana Pacers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, veteran_years, write

IND = 1610612754
LAC = 1610612746

S = {
    "haliburton": "https://www.hoopsrumors.com/2023/07/pacers-tyrese-haliburton-agree-to-five-year-max-extension.html",
    "siakam": "https://www.hoopsrumors.com/2024/07/pacers-re-sign-pascal-siakam-to-four-year-deal.html",
    "zubac": "https://www.hoopsrumors.com/2024/08/clippers-sign-ivica-zubac-to-three-year-extension.html",
    "nembhard": "https://www.hoopsrumors.com/2024/07/pacers-sign-andrew-nembhard-to-three-year-extension.html",
    "toppin": "https://www.hoopsrumors.com/2024/06/pacers-re-sign-obi-toppin-to-four-year-deal.html",
    "nesmith": "https://www.hoopsrumors.com/2023/10/pacers-sign-aaron-nesmith-to-three-year-extension.html",
    "mcconnell": "https://www.hoopsrumors.com/2024/08/pacers-sign-tj-mcconnell-to-four-year-extension.html",
    "oubre": "https://www.hoopsrumors.com/2026/07/pacers-sign-kelly-oubre-to-two-year-deal.html",
    "walker": "https://www.hoopsrumors.com/2025/10/pacers-exercise-2026-27-option-on-jarace-walker.html",
    "sheppard": "https://www.hoopsrumors.com/2025/10/pacers-exercise-2026-27-option-on-ben-sheppard.html",
    "furphy": "https://www.hoopsrumors.com/2024/07/pacers-sign-second-round-pick-johnny-furphy.html",
    "nance": "https://www.hoopsrumors.com/2026/07/pacers-sign-larry-nance-jr.html",
    "huff": "https://www.hoopsrumors.com/2025/07/pacers-sign-jay-huff.html",
    "jackson": "https://www.hoopsrumors.com/2024/03/pacers-sign-quenton-jackson.html",
}

ROWS = [
    # 1. Tyrese Haliburton — 5-yr max rookie extension signed July 2023 (starts 2024-25).
    *contract(
        "haliburton-2023-ind-ext",
        1630169,
        IND,
        signed="2023-07-06",
        ctype="extension",
        via="bird",
        total=207_000_000,
        notes="Five-year designated rookie max extension starting 2024-25.",
        seasons=veteran_years(2024, 5, S["haliburton"], final_option="none"),
    ),
    # 2. Pascal Siakam — 4-yr $189.5M max deal signed July 2024 with IND.
    *contract(
        "siakam-2024-ind",
        1627783,
        IND,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=189_500_000,
        notes="Four-year maximum contract signed July 2024.",
        seasons=veteran_years(2024, 4, S["siakam"], final_option="none"),
    ),
    # 3. Ivica Zubac — 3-yr $58.6M extension signed Aug 2024 with LAC (starts 2025-26; traded to IND Feb 2026).
    *contract(
        "zubac-2024-lac-ext",
        1627826,
        LAC,
        signed="2024-08-30",
        ctype="extension",
        via="bird",
        total=58_600_000,
        notes="Three-year extension starting 2025-26. Traded to IND Feb 2026.",
        seasons=veteran_years(
            2025,
            3,
            S["zubac"],
            final_option="none",
            salaries={2026: (19_500_000, "exact")},
        ),
    ),
    # 4. Andrew Nembhard — 3-yr $58.65M extension signed July 2024 (starts 2025-26).
    *contract(
        "nembhard-2024-ind-ext",
        1629614,
        IND,
        signed="2024-07-26",
        ctype="extension",
        via="bird",
        total=58_650_000,
        notes="Three-year extension starting 2025-26.",
        seasons=veteran_years(2025, 3, S["nembhard"], final_option="none"),
    ),
    # 5. Obi Toppin — 4-yr $60M contract signed July 2024 with IND.
    *contract(
        "toppin-2024-ind",
        1630167,
        IND,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=60_000_000,
        notes="Four-year $60M deal signed July 2024.",
        seasons=veteran_years(2024, 4, S["toppin"], final_option="none"),
    ),
    # 6. Aaron Nesmith — 3-yr $33M extension signed Oct 2023 (starts 2024-25).
    *contract(
        "nesmith-2023-ind-ext",
        1630174,
        IND,
        signed="2023-10-23",
        ctype="extension",
        via="bird",
        total=33_000_000,
        notes="Three-year $33M extension starting 2024-25.",
        seasons=veteran_years(2024, 3, S["nesmith"], final_option="none"),
    ),
    # 7. T.J. McConnell — 4-yr $45M extension signed Aug 2024 (starts 2025-26).
    *contract(
        "mcconnell-2024-ind-ext",
        204456,
        IND,
        signed="2024-08-30",
        ctype="extension",
        via="bird",
        total=45_000_000,
        notes="Four-year $45M extension starting 2025-26.",
        seasons=veteran_years(2025, 4, S["mcconnell"], final_option="none"),
    ),
    # 8. Kelly Oubre Jr. — 2-yr $17M deal signed July 2026 with IND.
    *contract(
        "oubre-2026-ind",
        1626162,
        IND,
        signed="2026-07-07",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=17_000_000,
        notes="Two-year $17M contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["oubre"], final_option="none"),
    ),
    # 9. Jarace Walker — 2023 Rd 1 Pick 8 rookie scale contract (2026-27 fourth-year option exercised).
    *contract(
        "walker-2023-ind-rookie",
        1641716,
        IND,
        signed="2023-07-01",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 8 rookie contract; fourth-year option exercised for 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["walker"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (8_478_542, "exact")},
        ),
    ),
    # 10. Ben Sheppard — 2023 Rd 1 Pick 26 rookie scale contract (2026-27 fourth-year option exercised).
    *contract(
        "sheppard-2023-ind-rookie",
        1641767,
        IND,
        signed="2023-07-01",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 26 rookie contract; fourth-year option exercised for 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["sheppard"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (5_031_669, "exact")},
        ),
    ),
    # 11. Johnny Furphy — 4-yr $8.59M contract signed July 2024 (pick 35).
    *contract(
        "furphy-2024-ind",
        1642277,
        IND,
        signed="2024-07-06",
        ctype="veteran",
        via="minimum",
        total=8_590_000,
        notes="Four-year $8.59M contract (pick 35); 2027-28 team option.",
        seasons=veteran_years(2024, 4, S["furphy"], final_option="team", final_decision="pending"),
    ),
    # 12. Larry Nance Jr. — 1-yr minimum deal signed July 2026.
    *contract(
        "nance-2026-ind",
        1626204,
        IND,
        signed="2026-07-09",
        ctype="minimum",
        via="minimum",
        notes="One-year veteran minimum deal signed July 2026.",
        seasons=veteran_years(2026, 1, S["nance"], final_option="none"),
    ),
    # 13. Jay Huff — minimum contract signed July 2025.
    *contract(
        "huff-2025-ind",
        1630643,
        IND,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2025.",
        seasons=veteran_years(2025, 2, S["huff"], final_option="none"),
    ),
    # 14. Quenton Jackson — minimum contract signed March 2024.
    *contract(
        "jackson-2024-ind",
        1631245,
        IND,
        signed="2024-03-04",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed March 2024.",
        seasons=veteran_years(2024, 3, S["jackson"], final_option="none"),
    ),
]

if __name__ == "__main__":
    write("ind_2026-27.csv", ROWS)
