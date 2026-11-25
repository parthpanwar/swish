"""Phoenix Suns contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

PHX = 1610612756
HOU = 1610612745
CHA = 1610612766

S = {
    "booker": "https://www.hoopsrumors.com/2022/07/devin-booker-signs-super-max-extension-with-suns.html",
    "green": "https://www.hoopsrumors.com/2024/10/rockets-jalen-green-agree-to-three-year-extension.html",
    "brooks": "https://www.hoopsrumors.com/2023/07/dillon-brooks-sign-and-trade-to-rockets-finalized.html",
    "bridges": "https://www.hoopsrumors.com/2024/07/hornets-re-sign-miles-bridges-to-three-year-deal.html",
    "gillespie": "https://www.hoopsrumors.com/2026/07/suns-re-sign-collin-gillespie-to-four-year-deal.html",
    "williams": "https://www.hoopsrumors.com/2026/07/suns-re-sign-mark-williams-to-three-year-contract.html",
    "goodwin": "https://www.hoopsrumors.com/2026/07/suns-re-sign-jordan-goodwin-to-three-year-deal.html",
    "kennard": "https://www.hoopsrumors.com/2026/07/suns-sign-luke-kennard-to-two-year-contract.html",
    "maluach": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "dunn": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "peat": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "fleming": "https://www.hoopsrumors.com/2025/07/suns-sign-rasheer-fleming-to-four-year-deal.html",
    "ighodaro": "https://www.hoopsrumors.com/2024/07/suns-sign-oso-ighodaro-to-four-year-contract.html",
    "bouyea": "https://www.hoopsrumors.com/2026/03/suns-sign-jamaree-bouyea-to-two-year-contract.html",
}

ROWS = [
    # Devin Booker — 4-yr Designated Veteran supermax extension signed July 2022. Starts 2024-25.
    *contract(
        "booker-2022-phx-ext",
        1626164,
        PHX,
        signed="2022-07-07",
        ctype="extension",
        via="bird",
        total=224_000_000,
        notes="Four-year supermax extension starting 2024-25.",
        seasons=veteran_years(2024, 4, S["booker"], final_option="none"),
    ),
    # Jalen Green — 3-yr $106M rookie extension signed Oct 2024 starting 2025-26. 2027-28 player option.
    *contract(
        "green-2024-hou-ext",
        1630224,
        HOU,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=106_000_000,
        notes="Three-year rookie scale extension with 2027-28 player option. Traded to PHX July 2025.",
        seasons=veteran_years(2025, 3, S["green"], final_option="player", final_decision="pending"),
    ),
    # Dillon Brooks — 4-yr $86M contract signed July 2023 with HOU. Traded to PHX July 2025.
    *contract(
        "brooks-2023-hou",
        1628415,
        HOU,
        signed="2023-07-08",
        ctype="veteran",
        via="bird",
        total=86_000_000,
        notes="Four-year $86M sign-and-trade deal. Traded to PHX July 2025.",
        seasons=veteran_years(
            2023, 4, S["brooks"], final_option="none", salaries={2026: (20_000_000, "exact")}
        ),
    ),
    # Miles Bridges — 3-yr $75M fully guaranteed contract signed July 2024 with CHA. Traded to PHX July 2026.
    *contract(
        "bridges-2024-cha",
        1628970,
        CHA,
        signed="2024-07-14",
        ctype="veteran",
        via="bird",
        total=75_000_000,
        notes="Three-year $75M fully guaranteed deal. Traded to PHX July 2026.",
        seasons=veteran_years(2024, 3, S["bridges"], final_option="none"),
    ),
    # Collin Gillespie — 4-yr $48M fully guaranteed contract signed July 2026 with PHX.
    *contract(
        "gillespie-2026-phx",
        1631221,
        PHX,
        signed="2026-07-06",
        ctype="veteran",
        via="early_bird",
        total=48_000_000,
        notes="Four-year $48M fully guaranteed contract signed July 2026.",
        seasons=veteran_years(2026, 4, S["gillespie"], final_option="none"),
    ),
    # Mark Williams — 3-yr $38M fully guaranteed contract signed July 2026 with PHX.
    *contract(
        "williams-2026-phx",
        1631109,
        PHX,
        signed="2026-07-06",
        ctype="veteran",
        via="bird",
        total=38_000_000,
        notes="Three-year $38M fully guaranteed contract signed July 2026.",
        seasons=veteran_years(2026, 3, S["williams"], final_option="none"),
    ),
    # Jordan Goodwin — 3-yr $19M contract signed July 2026 with PHX (player option 2028-29).
    *contract(
        "goodwin-2026-phx",
        1630692,
        PHX,
        signed="2026-07-07",
        ctype="veteran",
        via="early_bird",
        total=19_000_000,
        notes="Three-year $19M contract with 2028-29 player option.",
        seasons=veteran_years(
            2026, 3, S["goodwin"], final_option="player", final_decision="pending"
        ),
    ),
    # Luke Kennard — 2-yr $13M contract signed July 2026 with PHX.
    *contract(
        "kennard-2026-phx",
        1628379,
        PHX,
        signed="2026-07-14",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=13_000_000,
        notes="Two-year $13M contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["kennard"], final_option="none"),
    ),
    # Khaman Maluach — 2025 Rd 1 Pick 10 rookie scale contract
    *rookie(
        "maluach-2025-phx-rookie",
        1642863,
        PHX,
        draft_year=2025,
        src=S["maluach"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # Ryan Dunn — 2024 Rd 1 Pick 28 rookie scale contract
    *rookie(
        "dunn-2024-phx-rookie",
        1642346,
        PHX,
        draft_year=2024,
        src=S["dunn"],
        signed="2024-07-02",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
    # Koa Peat — 2026 Rd 1 Pick 30 rookie scale contract
    *rookie(
        "peat-2026-phx-rookie",
        1643520,
        PHX,
        draft_year=2026,
        src=S["peat"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # Rasheer Fleming — 4-yr $8.7M contract signed July 2025 using 2nd round exception.
    *contract(
        "fleming-2025-phx",
        1642853,
        PHX,
        signed="2025-07-06",
        ctype="veteran",
        via="minimum",
        total=8_700_000,
        notes="Four-year $8.7M contract (pick 31), fourth-year team option.",
        seasons=veteran_years(2025, 4, S["fleming"], final_option="team", final_decision="pending"),
    ),
    # Oso Ighodaro — 4-yr $7.9M contract signed July 2024 using 2nd round exception.
    *contract(
        "ighodaro-2024-phx",
        1642345,
        PHX,
        signed="2024-07-04",
        ctype="veteran",
        via="minimum",
        total=7_900_000,
        notes="Four-year $7.9M contract (pick 40), fourth-year team option.",
        seasons=veteran_years(
            2024, 4, S["ighodaro"], final_option="team", final_decision="pending"
        ),
    ),
    # Jamaree Bouyea — 2-yr standard minimum contract signed March 2026; team option exercised for 2026-27.
    *contract(
        "bouyea-2026-phx",
        1631123,
        PHX,
        signed="2026-03-02",
        ctype="minimum",
        via="minimum",
        notes="Two-year standard minimum contract signed March 2026; team option exercised for 2026-27.",
        seasons=veteran_years(
            2025, 2, S["bouyea"], final_option="team", final_decision="exercised"
        ),
    ),
]

if __name__ == "__main__":
    write("phx_2026-27.csv", ROWS)
