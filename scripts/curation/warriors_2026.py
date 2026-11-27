"""Golden State Warriors contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

GSW = 1610612744
BOS = 1610612738

S = {
    "opt": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
    "green_2026": "https://www.hoopsrumors.com/2026/07/draymond-green-warriors-agree-to-one-year-deal.html",
    "curry": "https://www.hoopsrumors.com/2024/08/stephen-curry-signs-one-year-extension-with-warriors.html",
    "butler": "https://www.hoopsrumors.com/2025/02/warriors-acquire-jimmy-butler-agree-to-extension.html",
    "green": "https://www.hoopsrumors.com/2023/07/draymond-green-re-signs-with-warriors-on-four-year-deal.html",
    "porzingis": "https://www.hoopsrumors.com/2026/06/kristaps-porzingis-signs-veteran-extension-with-warriors.html",
    "moody": "https://www.hoopsrumors.com/2024/10/warriors-sign-moses-moody-to-three-year-extension.html",
    "podziemski": "https://www.hoopsrumors.com/2025/10/warriors-exercise-options-on-podziemski.html",
    "horford": "https://www.hoopsrumors.com/2026/07/al-horford-signs-two-year-contract-with-warriors.html",
    "lendeborg": "https://www.hoopsrumors.com/2026/07/warriors-sign-first-round-pick-yaxel-lendeborg.html",
    "melton": "https://www.hoopsrumors.com/2025/10/warriors-sign-deanthony-melton-to-two-year-deal.html",
    "payton": "https://www.hoopsrumors.com/2026/08/gary-payton-ii-re-signs-with-warriors.html",
    "niang": "https://www.hoopsrumors.com/2026/08/warriors-sign-georges-niang.html",
    "santos": "https://www.hoopsrumors.com/2023/11/warriors-sign-gui-santos-to-three-year-contract.html",
    "richard": "https://www.hoopsrumors.com/2025/09/warriors-sign-second-round-pick-will-richard.html",
    "bwilliams": "https://www.hoopsrumors.com/2026/08/warriors-sign-brandon-williams.html",
    "bassey": "https://www.hoopsrumors.com/2026/07/warriors-sign-charles-bassey.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Stephen Curry — 1-yr extension (2026-27)
    # Signed 2024-08-29 for $62,587,158
    # -------------------------------------------------------------------------
    *contract(
        "curry-2024-gsw-ext",
        201939,
        GSW,
        signed="2024-08-29",
        ctype="extension",
        via="bird",
        total=62_587_158,
        notes="One-year max extension for 2026-27 under Over-38 rule ($62,587,158).",
        seasons=veteran_years(
            2026,
            1,
            S["curry"],
            final_option="none",
            salaries={
                2026: (62_587_158, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Jimmy Butler III — 2-yr max extension (2025-26 to 2026-27)
    # Acquired Feb 2025 via trade and signed extension (~$111M total)
    # -------------------------------------------------------------------------
    *contract(
        "butler-2025-gsw-ext",
        202710,
        GSW,
        signed="2025-02-06",
        ctype="extension",
        via="bird",
        total=111_000_000,
        notes="Two-year maximum extension starting 2025-26 through 2026-27 (~$111M total).",
        seasons=veteran_years(2025, 2, S["butler"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Draymond Green — 4-yr contract (2023-24 to 2026-27)
    # Total $100,000,000 with player option in 2026-27
    # -------------------------------------------------------------------------
    *contract(
        "green-2023-gsw-fa",
        203110,
        GSW,
        signed="2023-07-08",
        ctype="veteran",
        via="bird",
        total=100_000_000,
        notes=(
            "Four-year, $100M contract starting 2023-24 with player option in 2026-27. "
            'Option declined: "Draymond Green ($27,678,571): Opted out" (2026-27 player option decisions page).'
        ),
        seasons=[
            *veteran_years(2023, 3, S["green"], final_option="none"),
            {"season": "2026-27", "src": S["opt"], "option": "player", "decision": "declined"},
        ],
    ),
    # Draymond Green — new one-year deal, July 2026.
    *contract(
        "green-2026-gsw",
        203110,
        GSW,
        ctype="veteran",
        via="bird",
        total=27_700_000,
        notes=(
            'Page: "has agreed to return to the Warriors on a one-year, $27.7MM deal". The page suggests the exact '
            "figure may match the declined option ($27,678,571) but does not confirm it; the rounded figure is used."
        ),
        seasons=[
            {
                "season": "2026-27",
                "src": S["green_2026"],
                "salary": 27_700_000,
                "precision": "rounded",
            }
        ],
    ),
    # -------------------------------------------------------------------------
    # Kristaps Porziņģis — 2-yr extension (2026-27 to 2027-28)
    # Total $40,000,000 with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "porzingis-2026-gsw-ext",
        204001,
        GSW,
        signed="2026-06-30",
        ctype="extension",
        via="bird",
        total=40_000_000,
        notes="Two-year, $40M veteran extension starting 2026-27 with player option in 2027-28.",
        seasons=veteran_years(
            2026, 2, S["porzingis"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Moses Moody — 3-yr rookie extension (2025-26 to 2027-28)
    # Total $39,000,000 fully guaranteed
    # -------------------------------------------------------------------------
    *contract(
        "moody-2024-gsw-ext",
        1630541,
        GSW,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=39_000_000,
        notes="Three-year, $39M fully guaranteed rookie scale extension starting 2025-26 through 2027-28.",
        seasons=veteran_years(2025, 3, S["moody"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Brandin Podziemski — 2023 Rd 1 Pick 19 Rookie Scale
    # 2026-27 fourth-year team option ($5,679,458) exercised
    # -------------------------------------------------------------------------
    *rookie(
        "podziemski-2023-gsw-rookie",
        1641764,
        GSW,
        draft_year=2023,
        src=S["podziemski"],
        signed="2023-07-03",
        notes="2023 round 1 pick 19. Team options exercised through 2026-27 ($5,679,458).",
        y3=("exercised", S["podziemski"]),
        y4=("exercised", S["podziemski"]),
        salaries={
            2026: (5_679_458, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Al Horford — 2-yr contract (2026-27 to 2027-28)
    # Total $13,985,100 via non-Bird with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "horford-2026-gsw-fa",
        201143,
        GSW,
        signed="2026-07-06",
        ctype="veteran",
        via="non_bird",
        total=13_985_100,
        notes="Two-year, $13.99M contract starting 2026-27 with player option in 2027-28.",
        seasons=veteran_years(
            2026, 2, S["horford"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Yaxel Lendeborg — 2026 Rd 1 Pick 11 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "lendeborg-2026-gsw-rookie",
        1642865,
        GSW,
        draft_year=2026,
        src=S["lendeborg"],
        signed="2026-07-03",
        notes="2026 round 1 pick 11 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # De'Anthony Melton — 2-yr contract (2025-26 to 2026-27)
    # Y1 $3,080,921, Y2 $3,451,779 (player option exercised/pending)
    # -------------------------------------------------------------------------
    *contract(
        "melton-2025-gsw-fa",
        1629001,
        GSW,
        signed="2025-10-01",
        ctype="minimum",
        via="minimum",
        total=6_532_700,
        notes="Two-year minimum contract starting 2025-26 with player option in 2026-27 ($3,451,779).",
        seasons=veteran_years(
            2025,
            2,
            S["melton"],
            final_option="player",
            final_decision="pending",
            salaries={
                2025: (3_080_921, "exact"),
                2026: (3_451_779, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Gary Payton II — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "payton-2026-gsw-fa",
        1627780,
        GSW,
        signed="2026-08-01",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529).",
        seasons=veteran_years(
            2026,
            1,
            S["payton"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Georges Niang — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "niang-2026-gsw-fa",
        1627777,
        GSW,
        signed="2026-08-25",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529), partially guaranteed.",
        seasons=veteran_years(
            2026,
            1,
            S["niang"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Gui Santos — 3-yr contract (2023-24 to 2025-26) + option / extended into 2026-27
    # -------------------------------------------------------------------------
    *contract(
        "santos-2023-gsw-rookie",
        1630611,
        GSW,
        signed="2023-11-07",
        ctype="minimum",
        via="minimum",
        total=5_100_000,
        notes="Multi-year minimum contract via second-round pick exception.",
        seasons=veteran_years(2024, 3, S["santos"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Will Richard — 4-yr contract (2025-26 to 2028-29) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "richard-2025-gsw-rookie",
        1642954,
        GSW,
        signed="2025-09-29",
        ctype="minimum",
        via="minimum",
        total=7_895_796,
        notes="Four-year contract via second-round pick exception.",
        seasons=veteran_years(2025, 4, S["richard"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Brandon Williams — 1-yr minimum contract (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "bwilliams-2026-gsw-fa",
        1630314,
        GSW,
        signed="2026-08-26",
        ctype="minimum",
        via="minimum",
        total=2_625_627,
        notes="One-year minimum contract for 4 YOS in 2026-27 ($2,625,627).",
        seasons=veteran_years(
            2026,
            1,
            S["bwilliams"],
            final_option="none",
            salaries={
                2026: (2_625_627, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Charles Bassey — 1-yr minimum contract (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "bassey-2026-gsw-fa",
        1629646,
        GSW,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        total=2_845_883,
        notes="One-year minimum contract for 5 YOS in 2026-27 ($2,845,883).",
        seasons=veteran_years(
            2026,
            1,
            S["bassey"],
            final_option="none",
            salaries={
                2026: (2_845_883, "exact"),
            },
        ),
    ),
]

if __name__ == "__main__":
    write("gsw_2026-27.csv", ROWS)
