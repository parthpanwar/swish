"""Houston Rockets contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

HOU = 1610612745
PHX = 1610612756

S = {
    "sengun": "https://www.hoopsrumors.com/2024/10/rockets-alperen-sengun-agree-to-five-year-extension.html",
    "durant": "https://www.hoopsrumors.com/2025/10/rockets-kevin-durant-agree-to-two-year-extension.html",
    "smith": "https://www.hoopsrumors.com/2025/06/rockets-sign-jabari-smith-jr-to-five-year-extension.html",
    "thompson": "https://www.hoopsrumors.com/2026/09/rockets-sign-amen-thompson-to-five-year-extension.html",
    "eason": "https://www.hoopsrumors.com/2026/07/rockets-re-sign-tari-eason-to-five-year-contract.html",
    "vanvleet": "https://www.hoopsrumors.com/2025/06/rockets-re-sign-fred-vanvleet-to-two-year-contract.html",
    "adams": "https://www.hoopsrumors.com/2025/06/rockets-sign-steven-adams-to-three-year-extension.html",
    "capela": "https://www.hoopsrumors.com/2025/06/rockets-acquire-clint-capela-via-sign-and-trade.html",
    "smart": "https://www.hoopsrumors.com/2026/07/rockets-sign-marcus-smart-to-two-year-contract.html",
    "bogdanovic": "https://www.hoopsrumors.com/2026/07/rockets-sign-bogdan-bogdanovic.html",
    "tate": "https://www.hoopsrumors.com/2025/07/rockets-re-sign-jaesean-tate.html",
    "crawford": "https://www.hoopsrumors.com/2025/07/rockets-sign-isaiah-crawford.html",
    "thornton": "https://www.hoopsrumors.com/2026/07/rockets-sign-second-round-pick-bruce-thornton.html",
    "sheppard": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
}

ROWS = [
    # 1. Alperen Sengun — 5-yr $185M rookie extension signed Oct 2024 (starts 2025-26; 2029-30 player option).
    *contract(
        "sengun-2024-hou-ext",
        1630578,
        HOU,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=185_000_000,
        notes="Five-year $185M rookie extension starting 2025-26 with 2029-30 player option.",
        seasons=veteran_years(
            2025, 5, S["sengun"], final_option="player", final_decision="pending"
        ),
    ),
    # 2. Kevin Durant — 2-yr $90M extension signed Oct 2025 (starts 2026-27; 2027-28 player option).
    *contract(
        "durant-2025-hou-ext",
        201142,
        HOU,
        signed="2025-10-19",
        ctype="extension",
        via="bird",
        total=90_000_000,
        notes="Two-year $90M extension starting 2026-27 with 2027-28 player option.",
        seasons=veteran_years(
            2026, 2, S["durant"], final_option="player", final_decision="pending"
        ),
    ),
    # 3. Jabari Smith Jr. — 5-yr $122M rookie extension signed June 2025 (starts 2026-27).
    *contract(
        "smith-2025-hou-ext",
        1631095,
        HOU,
        signed="2025-06-30",
        ctype="extension",
        via="bird",
        total=122_000_000,
        notes="Five-year $122M fully guaranteed rookie scale extension starting 2026-27.",
        seasons=veteran_years(2026, 5, S["smith"], final_option="none"),
    ),
    # 4. Amen Thompson — 5-yr $208M rookie extension signed Sept 2026 (starts 2027-28).
    # 2026-27 is 4th year rookie scale ($11,993,426).
    *contract(
        "thompson-2023-hou-rookie",
        1641708,
        HOU,
        signed="2023-07-03",
        ctype="rookie_scale",
        via="rookie_scale",
        notes="2023 Rd 1 Pick 4 rookie contract; fourth-year option exercised for 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["thompson"],
            final_option="team",
            final_decision="exercised",
            salaries={2026: (11_993_426, "exact")},
        ),
    ),
    # 5. Tari Eason — 5-yr $81.5M contract signed July 2026 (2030-31 player option).
    *contract(
        "eason-2026-hou",
        1631106,
        HOU,
        signed="2026-07-06",
        ctype="veteran",
        via="bird",
        total=81_500_000,
        notes="Five-year $81.5M contract signed July 2026 with 2030-31 player option.",
        seasons=veteran_years(2026, 5, S["eason"], final_option="player", final_decision="pending"),
    ),
    # 6. Fred VanVleet — 2-yr $50M deal signed June 2025; 2026-27 player option exercised ($25M).
    *contract(
        "vanvleet-2025-hou",
        1627832,
        HOU,
        signed="2025-06-30",
        ctype="veteran",
        via="bird",
        total=50_000_000,
        notes="Two-year $50M deal signed June 2025; player option exercised for 2026-27 ($25M).",
        seasons=veteran_years(
            2025,
            2,
            S["vanvleet"],
            final_option="player",
            final_decision="exercised",
            salaries={2026: (25_000_000, "exact")},
        ),
    ),
    # 7. Steven Adams — 3-yr $39M extension signed June 2025 (starts 2025-26).
    *contract(
        "adams-2025-hou-ext",
        203500,
        HOU,
        signed="2025-06-28",
        ctype="extension",
        via="bird",
        total=39_000_000,
        notes="Three-year $39M fully guaranteed extension starting 2025-26 ($13M/yr).",
        seasons=veteran_years(
            2025, 3, S["adams"], final_option="none", salaries={2026: (13_000_000, "exact")}
        ),
    ),
    # 8. Clint Capela — 3-yr $21.5M sign-and-trade signed June 2025.
    *contract(
        "capela-2025-hou",
        203991,
        HOU,
        signed="2025-06-30",
        ctype="veteran",
        via="bird",
        total=21_500_000,
        notes="Three-year $21.5M fully guaranteed sign-and-trade contract signed June 2025.",
        seasons=veteran_years(2025, 3, S["capela"], final_option="none"),
    ),
    # 9. Marcus Smart — 2-yr $12.5M contract signed July 2026 (2027-28 player option).
    *contract(
        "smart-2026-hou",
        203935,
        HOU,
        signed="2026-07-10",
        ctype="veteran",
        via="taxpayer_mle",
        total=12_500_000,
        notes="Two-year $12.5M contract signed July 2026 with 2027-28 player option.",
        seasons=veteran_years(2026, 2, S["smart"], final_option="player", final_decision="pending"),
    ),
    # 10. Bogdan Bogdanović — 1-yr minimum deal signed July 2026.
    *contract(
        "bogdanovic-2026-hou",
        203992,
        HOU,
        signed="2026-07-08",
        ctype="minimum",
        via="minimum",
        notes="One-year veteran minimum deal signed July 2026.",
        seasons=veteran_years(2026, 1, S["bogdanovic"], final_option="none"),
    ),
    # 11. Jae'Sean Tate — 2-yr minimum deal signed July 2025.
    *contract(
        "tate-2025-hou",
        1630256,
        HOU,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        notes="Two-year minimum contract signed July 2025.",
        seasons=veteran_years(2025, 2, S["tate"], final_option="none"),
    ),
    # 12. Isaiah Crawford — minimum contract signed July 2025.
    *contract(
        "crawford-2025-hou",
        1642384,
        HOU,
        signed="2025-07-26",
        ctype="minimum",
        via="minimum",
        notes="Two-year minimum contract signed July 2025.",
        seasons=veteran_years(
            2025, 2, S["crawford"], final_option="team", final_decision="pending"
        ),
    ),
    # 13. Bruce Thornton — 2026 2nd round contract (pick 31).
    *contract(
        "thornton-2026-hou",
        1643570,
        HOU,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="2026 Rd 2 Pick 31 minimum contract.",
        seasons=veteran_years(
            2026, 3, S["thornton"], final_option="team", final_decision="pending"
        ),
    ),
    # 14. Reed Sheppard — 2024 Rd 1 Pick 3 rookie scale contract
    *rookie(
        "sheppard-2024-hou-rookie",
        1642263,
        HOU,
        draft_year=2024,
        src=S["sheppard"],
        signed="2024-07-02",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("hou_2026-27.csv", ROWS)
