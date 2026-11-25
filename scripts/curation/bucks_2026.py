"""Milwaukee Bucks contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

MIL = 1610612749
MIA = 1610612748
WAS = 1610612764
DET = 1610612765
OKC = 1610612760

S = {
    "herro": "https://www.hoopsrumors.com/2022/10/tyler-herro-signs-four-year-extension-with-heat.html",
    "turner": "https://www.hoopsrumors.com/2025/07/bucks-sign-myles-turner-to-four-year-deal.html",
    "kuzma": "https://www.hoopsrumors.com/2023/07/kyle-kuzma-re-signs-with-wizards-on-four-year-deal.html",
    "trent": "https://www.hoopsrumors.com/2026/07/bucks-re-sign-gary-trent-jr-on-four-year-deal.html",
    "levert": "https://www.hoopsrumors.com/2025/07/pistons-sign-caris-levert-to-two-year-deal.html",
    "jaquez": "https://www.hoopsrumors.com/2025/09/heat-exercise-options-on-jaime-jaquez-jr.html",
    "burries": "https://www.hoopsrumors.com/2026/07/bucks-sign-first-round-pick-brayden-burries.html",
    "ware": "https://www.hoopsrumors.com/2024/07/heat-sign-first-round-pick-kelel-ware.html",
    "green": "https://www.hoopsrumors.com/2023/07/bucks-sign-aj-green-to-multiyear-deal.html",
    "dieng": "https://www.hoopsrumors.com/2026/07/bucks-sign-ousmane-dieng-to-three-year-deal.html",
    "rollins": "https://www.hoopsrumors.com/2024/02/bucks-sign-ryan-rollins.html",
    "sims": "https://www.hoopsrumors.com/2024/07/knicks-re-sign-jericho-sims.html",
    "ament": "https://www.hoopsrumors.com/2026/07/bucks-sign-first-round-pick-nate-ament.html",
    "jakucionis": "https://www.hoopsrumors.com/2025/07/heat-sign-first-round-pick-kasparas-jakucionis.html",
    "markovic": "https://www.hoopsrumors.com/2025/07/bucks-sign-second-round-pick-bogoljub-markovic.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Tyler Herro — 4-yr extension (2023-24 to 2026-27; traded to MIL July 2026)
    # Total $120,000,000 guaranteed ($130M max with incentives)
    # -------------------------------------------------------------------------
    *contract(
        "herro-2022-mia-ext",
        1629639,
        MIA,
        signed="2022-10-02",
        ctype="extension",
        via="bird",
        total=120_000_000,
        notes="Four-year, $120M extension starting 2023-24 through 2026-27. Traded to MIL July 2026.",
        seasons=veteran_years(2023, 4, S["herro"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Myles Turner — 4-yr contract (2025-26 to 2028-29)
    # Total $107,000,000 with player option in 2028-29
    # -------------------------------------------------------------------------
    *contract(
        "turner-2025-mil-fa",
        1626167,
        MIL,
        signed="2025-07-06",
        ctype="veteran",
        via="cap_room",
        total=107_000_000,
        notes="Four-year, $107M contract starting 2025-26 with player option in 2028-29.",
        seasons=veteran_years(
            2025, 4, S["turner"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Kyle Kuzma — 4-yr contract (2023-24 to 2026-27; traded to MIL Feb 2025)
    # Total $90,000,000 guaranteed
    # -------------------------------------------------------------------------
    *contract(
        "kuzma-2023-was-fa",
        1628398,
        WAS,
        signed="2023-07-08",
        ctype="veteran",
        via="bird",
        total=90_000_000,
        notes="Four-year, $90M guaranteed contract signed with WAS, traded to MIL Feb 2025.",
        seasons=veteran_years(2023, 4, S["kuzma"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Gary Trent Jr. — 4-yr contract (2026-27 to 2029-30)
    # Total $64,000,000 fully guaranteed
    # -------------------------------------------------------------------------
    *contract(
        "trent-2026-mil-fa",
        1629018,
        MIL,
        signed="2026-07-06",
        ctype="veteran",
        via="early_bird",
        total=64_000_000,
        notes="Four-year, $64M fully guaranteed contract starting 2026-27 through 2029-30.",
        seasons=veteran_years(2026, 4, S["trent"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Caris LeVert — 2-yr contract (2025-26 to 2026-27; traded to MIL July 2026)
    # Total $29,000,000 ($14.8M in 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "levert-2025-det-fa",
        1627747,
        DET,
        signed="2025-07-08",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=29_000_000,
        notes="Two-year, $29M contract signed with DET, traded to MIL July 2026 ($14.8M in 2026-27).",
        seasons=veteran_years(
            2025,
            2,
            S["levert"],
            final_option="none",
            salaries={
                2026: (14_800_000, "rounded"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Jaime Jaquez Jr. — 2023 Rd 1 Pick 18 Rookie Scale (traded to MIL July 2026)
    # 2026-27 team option ($5,940,000) exercised
    # -------------------------------------------------------------------------
    *rookie(
        "jaquez-2023-mia-rookie",
        1631170,
        MIA,
        draft_year=2023,
        src=S["jaquez"],
        signed="2023-07-01",
        notes="2023 round 1 pick 18. Fourth-year option ($5.94M) exercised. Traded to MIL July 2026.",
        y3=("exercised", S["jaquez"]),
        y4=("exercised", S["jaquez"]),
        salaries={
            2026: (5_940_000, "rounded"),
        },
    ),
    # -------------------------------------------------------------------------
    # Brayden Burries — 2026 Rd 1 Pick 10 Rookie Scale
    # 2026-27 salary $6,420,000
    # -------------------------------------------------------------------------
    *rookie(
        "burries-2026-mil-rookie",
        1643415,
        MIL,
        draft_year=2026,
        src=S["burries"],
        signed="2026-07-05",
        notes="2026 round 1 pick 10 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
        salaries={
            2026: (6_420_000, "rounded"),
        },
    ),
    # -------------------------------------------------------------------------
    # Kel'el Ware — 2024 Rd 1 Pick 15 Rookie Scale (traded to MIL July 2026)
    # -------------------------------------------------------------------------
    *rookie(
        "ware-2024-mia-rookie",
        1642276,
        MIA,
        draft_year=2024,
        src=S["ware"],
        signed="2024-07-01",
        notes="2024 round 1 pick 15 rookie scale. Traded to MIL July 2026.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Kasparas Jakučionis — 2025 Rd 1 Pick 20 Rookie Scale (traded to MIL July 2026)
    # -------------------------------------------------------------------------
    *rookie(
        "jakucionis-2025-mia-rookie",
        1642857,
        MIA,
        draft_year=2025,
        src=S["jakucionis"],
        signed="2025-07-03",
        notes="2025 round 1 pick 20 rookie scale. Traded to MIL July 2026.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Ousmane Dieng — 3-yr contract (2026-27 to 2028-29)
    # Total $17,500,000 with team option in 2028-29
    # -------------------------------------------------------------------------
    *contract(
        "dieng-2026-mil-fa",
        1631172,
        MIL,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=17_500_000,
        notes="Three-year, $17.5M contract starting 2026-27 with team option in 2028-29.",
        seasons=veteran_years(2026, 3, S["dieng"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # AJ Green — 3-yr contract (2024-25 to 2026-27)
    # Total $6,300,000
    # -------------------------------------------------------------------------
    *contract(
        "green-2023-mil-fa",
        1631260,
        MIL,
        signed="2023-07-07",
        ctype="minimum",
        via="minimum",
        total=6_300_000,
        notes="Three-year contract signed July 2023.",
        seasons=veteran_years(2024, 3, S["green"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Ryan Rollins — 3-yr contract (2024-25 to 2026-27)
    # Total $5,400,000
    # -------------------------------------------------------------------------
    *contract(
        "rollins-2024-mil-fa",
        1631157,
        MIL,
        signed="2024-02-20",
        ctype="minimum",
        via="minimum",
        total=5_400_000,
        notes="Multi-year minimum contract with team option in 2026-27.",
        seasons=veteran_years(2024, 3, S["rollins"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Jericho Sims — 2-yr contract (2025-26 to 2026-27; traded to MIL Feb 2025)
    # Total $5,100,000
    # -------------------------------------------------------------------------
    *contract(
        "sims-2024-nyk-fa",
        1630579,
        MIL,
        signed="2024-07-07",
        ctype="minimum",
        via="minimum",
        total=5_100_000,
        notes="Two-year minimum contract signed July 2024.",
        seasons=veteran_years(2025, 2, S["sims"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Nate Ament — 2026 Rd 1 Pick 18 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "ament-2026-mil-rookie",
        1643417,
        MIL,
        draft_year=2026,
        src=S["ament"],
        signed="2026-07-06",
        notes="2026 round 1 pick 18 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Bogoljub Marković — 2-yr contract (2025-26 to 2026-27) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "markovic-2025-mil-rookie",
        1642881,
        MIL,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        total=3_900_000,
        notes="Two-year minimum contract via second-round pick exception.",
        seasons=veteran_years(2025, 2, S["markovic"], final_option="none"),
    ),
]

if __name__ == "__main__":
    write("mil_2026-27.csv", ROWS)
