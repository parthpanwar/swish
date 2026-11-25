"""Atlanta Hawks contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

ATL = 1610612737
OKC = 1610612760
WAS = 1610612764
CHA = 1610612766
MIN = 1610612750

S = {
    "johnson": "https://www.hoopsrumors.com/2024/10/hawks-jalen-johnson-agree-to-five-year-extension.html",
    "daniels": "https://www.hoopsrumors.com/2025/10/hawks-sign-dyson-daniels-to-four-year-extension.html",
    "okongwu": "https://www.hoopsrumors.com/2023/10/hawks-sign-onyeka-okongwu-to-four-year-extension.html",
    "mccollum": "https://www.hoopsrumors.com/2026/06/hawks-sign-cj-mccollum-to-one-year-extension.html",
    "wiggins": "https://www.hoopsrumors.com/2024/07/thunder-sign-aaron-wiggins-to-five-year-contract.html",
    "dort": "https://www.hoopsrumors.com/2022/07/thunder-sign-luguentz-dort-to-five-year-deal.html",
    "naw": "https://www.hoopsrumors.com/2025/07/hawks-acquire-nickeil-alexander-walker-via-sign-and-trade.html",
    "kispert": "https://www.hoopsrumors.com/2024/10/wizards-corey-kispert-agree-to-four-year-extension.html",
    "finney_smith": "https://www.hoopsrumors.com/2025/07/rockets-sign-dorian-finney-smith-to-four-year-contract.html",
    "landale": "https://www.hoopsrumors.com/2026/07/hawks-re-sign-jock-landale-to-one-year-deal.html",
    "gueye": "https://www.hoopsrumors.com/2023/07/hawks-sign-second-round-pick-mouhamed-gueye.html",
    "veesaar": "https://www.hoopsrumors.com/2026/07/hawks-sign-second-round-pick-henri-veesaar.html",
    "newell": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "flemings": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "ejiofor": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Jalen Johnson — 5-yr $150M rookie extension signed Oct 2024 (starts 2025-26).
    *contract(
        "johnson-2024-atl-ext",
        1630552,
        ATL,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=150_000_000,
        notes="Five-year $150M fully guaranteed rookie scale extension starting 2025-26.",
        seasons=veteran_years(2025, 5, S["johnson"], final_option="none"),
    ),
    # 2. Dyson Daniels — 4-yr $100M rookie extension signed Oct 2025 (starts 2026-27).
    *contract(
        "daniels-2025-atl-ext",
        1630700,
        ATL,
        signed="2025-10-20",
        ctype="extension",
        via="bird",
        total=100_000_000,
        notes="Four-year $100M fully guaranteed rookie scale extension starting 2026-27.",
        seasons=veteran_years(2026, 4, S["daniels"], final_option="none"),
    ),
    # 3. Onyeka Okongwu — 4-yr $62M extension signed Oct 2023 (starts 2024-25).
    *contract(
        "okongwu-2023-atl-ext",
        1630168,
        ATL,
        signed="2023-10-23",
        ctype="extension",
        via="bird",
        total=62_000_000,
        notes="Four-year $62M rookie scale extension starting 2024-25.",
        seasons=veteran_years(2024, 4, S["okongwu"], final_option="none"),
    ),
    # 4. CJ McCollum — 1-yr $21M extension signed June 2026 for 2026-27.
    *contract(
        "mccollum-2026-atl-ext",
        203468,
        ATL,
        signed="2026-06-21",
        ctype="extension",
        via="bird",
        total=21_000_000,
        notes="One-year $21M extension signed June 2026 for 2026-27.",
        seasons=veteran_years(
            2026, 1, S["mccollum"], final_option="none", salaries={2026: (21_000_000, "exact")}
        ),
    ),
    # 5. Aaron Wiggins — 5-yr $47M contract signed July 2024 with OKC (traded to ATL July 2026).
    *contract(
        "wiggins-2024-okc",
        1630598,
        OKC,
        signed="2024-07-07",
        ctype="veteran",
        via="bird",
        total=47_000_000,
        notes="Five-year $47M deal signed July 2024 with OKC. Traded to ATL July 2026.",
        seasons=veteran_years(2024, 5, S["wiggins"], final_option="team", final_decision="pending"),
    ),
    # 6. Luguentz Dort — 5-yr $82.5M contract signed July 2022 with OKC (traded to ATL July 2026).
    # 2026-27 is 5th year team option ($17.7M).
    *contract(
        "dort-2022-okc",
        1629652,
        OKC,
        signed="2022-07-06",
        ctype="veteran",
        via="bird",
        total=82_500_000,
        notes="Five-year $82.5M contract signed July 2022 with OKC. Traded to ATL July 2026.",
        seasons=veteran_years(
            2022,
            5,
            S["dort"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (17_720_000, "exact")},
        ),
    ),
    # 7. Nickeil Alexander-Walker — 4-yr $62M sign-and-trade signed July 2025.
    *contract(
        "alexander-walker-2025-atl",
        1629638,
        ATL,
        signed="2025-07-06",
        ctype="veteran",
        via="bird",
        total=62_000_000,
        notes="Four-year $62M sign-and-trade contract signed July 2025.",
        seasons=veteran_years(2025, 4, S["naw"], final_option="player", final_decision="pending"),
    ),
    # 8. Corey Kispert — 4-yr $54M extension signed Oct 2024 with WAS (starts 2025-26; traded to ATL Jan 2026).
    *contract(
        "kispert-2024-was-ext",
        1630557,
        WAS,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=54_000_000,
        notes="Four-year $54M extension starting 2025-26. Traded to ATL Jan 2026.",
        seasons=veteran_years(2025, 4, S["kispert"], final_option="team", final_decision="pending"),
    ),
    # 9. Dorian Finney-Smith — 4-yr $53M deal signed July 2025 (traded to ATL Sept 2026).
    *contract(
        "finney-smith-2025-hou",
        1627827,
        CHA,
        signed="2025-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=53_000_000,
        notes="Four-year $53M contract signed July 2025. Traded to ATL Sept 2026.",
        seasons=veteran_years(
            2025,
            4,
            S["finney_smith"],
            final_option="none",
            salaries={2026: (14_150_000, "exact")},
        ),
    ),
    # 10. Jock Landale — 1-yr $14.1M contract signed July 2026 with ATL.
    *contract(
        "landale-2026-atl",
        1629111,
        ATL,
        signed="2026-07-07",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=14_100_000,
        notes="One-year $14.1M deal signed July 2026.",
        seasons=veteran_years(
            2026, 1, S["landale"], final_option="none", salaries={2026: (14_100_000, "exact")}
        ),
    ),
    # 11. Mouhamed Gueye — 4-yr 2023 2nd round contract (pick 39). 2026-27 is 4th year team option.
    *contract(
        "gueye-2023-atl",
        1631243,
        ATL,
        signed="2023-07-03",
        ctype="veteran",
        via="minimum",
        total=7_640_000,
        notes="Four-year $7.64M contract (pick 39); fourth-year team option exercised for 2026-27.",
        seasons=veteran_years(2023, 4, S["gueye"], final_option="team", final_decision="exercised"),
    ),
    # 12. Henri Veesaar — 2026 Rd 2 Pick 52 minimum contract.
    *contract(
        "veesaar-2026-atl",
        1643539,
        ATL,
        signed="2026-07-05",
        ctype="minimum",
        via="minimum",
        notes="2026 Rd 2 Pick 52 minimum contract.",
        seasons=veteran_years(2026, 2, S["veesaar"], final_option="team", final_decision="pending"),
    ),
    # 13. Asa Newell — 2025 Rd 1 Pick 23 rookie scale contract
    *rookie(
        "newell-2025-atl-rookie",
        1642854,
        ATL,
        draft_year=2025,
        src=S["newell"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 14. Kingston Flemings — 2026 Rd 1 Pick 8 rookie scale contract
    *rookie(
        "flemings-2026-atl-rookie",
        1643412,
        ATL,
        draft_year=2026,
        src=S["flemings"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 15. Zuby Ejiofor — 2026 Rd 1 Pick 23 rookie scale contract
    *rookie(
        "ejiofor-2026-atl-rookie",
        1643544,
        ATL,
        draft_year=2026,
        src=S["ejiofor"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("atl_2026-27.csv", ROWS)
