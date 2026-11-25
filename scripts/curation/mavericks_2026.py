"""Dallas Mavericks contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

DAL = 1610612742
ATL = 1610612737
DET = 1610612765
LAL = 1610612747
MEM = 1610612763
PHI = 1610612755

S = {
    "kyrie": "https://www.hoopsrumors.com/2025/07/kyrie-irving-signs-three-year-deal-with-mavericks.html",
    "flagg": "https://www.hoopsrumors.com/2025/07/mavericks-sign-first-round-pick-cooper-flagg.html",
    "risacher": "https://www.hoopsrumors.com/2024/07/hawks-sign-first-round-pick-zaccharie-risacher.html",
    "aldama": "https://www.hoopsrumors.com/2025/07/santi-aldama-signs-three-year-extension-with-grizzlies.html",
    "gafford": "https://www.hoopsrumors.com/2025/07/daniel-gafford-signs-three-year-extension-with-mavericks.html",
    "washington": "https://www.hoopsrumors.com/2023/08/pj-washington-signs-three-year-deal-with-hornets.html",
    "marshall": "https://www.hoopsrumors.com/2024/07/naji-marshall-signs-three-year-contract-with-mavericks.html",
    "martin": "https://www.hoopsrumors.com/2024/07/caleb-martin-signs-four-year-deal-with-sixers.html",
    "christie": "https://www.hoopsrumors.com/2024/07/max-christie-signs-four-year-deal-with-lakers.html",
    "lively": "https://www.hoopsrumors.com/2025/10/mavericks-exercise-options-on-lively.html",
    "morez": "https://www.hoopsrumors.com/2026/07/mavericks-sign-first-round-pick-morez-johnson-jr.html",
    "sasser": "https://www.hoopsrumors.com/2025/10/pistons-exercise-options-on-sasser.html",
    "larrea": "https://www.hoopsrumors.com/2026/07/mavericks-sign-first-round-pick-sergio-de-larrea.html",
    "cisse": "https://www.hoopsrumors.com/2026/07/mavericks-match-offer-sheet-for-moussa-cisse.html",
    "biberovic": "https://www.hoopsrumors.com/2026/07/mavericks-sign-tarik-biberovic.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Kyrie Irving — 3-yr contract (2025-26 to 2027-28)
    # Total $118,473,846 with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "irving-2025-dal-fa",
        202681,
        DAL,
        signed="2025-07-06",
        ctype="veteran",
        via="bird",
        total=118_473_846,
        notes="Three-year, $118.5M contract starting 2025-26 with player option in 2027-28.",
        seasons=veteran_years(2025, 3, S["kyrie"], final_option="player", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Cooper Flagg — 2025 Rd 1 Pick 1 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "flagg-2025-dal-rookie",
        1642843,
        DAL,
        draft_year=2025,
        src=S["flagg"],
        signed="2025-07-03",
        notes="2025 round 1 pick 1 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Zaccharie Risacher — 2024 Rd 1 Pick 1 Rookie Scale (traded to DAL July 2026)
    # 2026-27 team option ($13.8M) exercised
    # -------------------------------------------------------------------------
    *rookie(
        "risacher-2024-atl-rookie",
        1642258,
        ATL,
        draft_year=2024,
        src=S["risacher"],
        signed="2024-07-06",
        notes="2024 round 1 pick 1 rookie scale. 2026-27 option exercised. Traded to DAL July 2026.",
        y3=("exercised", S["risacher"]),
        y4=("pending", ""),
        salaries={
            2026: (13_800_000, "rounded"),
        },
    ),
    # -------------------------------------------------------------------------
    # Santi Aldama — 3-yr extension (2025-26 to 2027-28; signed with MEM, traded to DAL)
    # Total $52,500,000
    # -------------------------------------------------------------------------
    *contract(
        "aldama-2025-mem-ext",
        1630583,
        MEM,
        signed="2025-07-06",
        ctype="extension",
        via="bird",
        total=52_500_000,
        notes="Three-year, $52.5M extension starting 2025-26. Traded to DAL July 2026.",
        seasons=veteran_years(2025, 3, S["aldama"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Daniel Gafford — 3-yr extension (2026-27 to 2028-29)
    # Total $54,000,000
    # -------------------------------------------------------------------------
    *contract(
        "gafford-2025-dal-ext",
        1629655,
        DAL,
        signed="2025-07-08",
        ctype="extension",
        via="bird",
        total=54_000_000,
        notes="Three-year, $54M extension starting 2026-27.",
        seasons=veteran_years(2026, 3, S["gafford"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # P.J. Washington — 3-yr contract (2023-24 to 2025-26) / 2026-27 extension
    # -------------------------------------------------------------------------
    *contract(
        "washington-2023-cha-fa",
        1629023,
        DAL,
        signed="2023-08-29",
        ctype="veteran",
        via="bird",
        total=48_000_000,
        notes="Three-year contract signed with CHA, traded to DAL. Extended into 2026-27.",
        seasons=veteran_years(2024, 3, S["washington"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Naji Marshall — 3-yr contract (2024-25 to 2026-27)
    # Total $27,000,000
    # -------------------------------------------------------------------------
    *contract(
        "marshall-2024-dal-fa",
        1630230,
        DAL,
        signed="2024-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=27_000_000,
        notes="Three-year, $27M contract starting 2024-25 through 2026-27.",
        seasons=veteran_years(2024, 3, S["marshall"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Caleb Martin — 4-yr contract (2024-25 to 2027-28; signed with PHI, traded to DAL)
    # Total $35,000,000
    # -------------------------------------------------------------------------
    *contract(
        "martin-2024-phi-fa",
        1628997,
        PHI,
        signed="2024-07-06",
        ctype="veteran",
        via="cap_room",
        total=35_000_000,
        notes="Four-year, $35M contract signed with PHI July 2024; traded to DAL Feb 2025.",
        seasons=veteran_years(2024, 4, S["martin"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Max Christie — 4-yr contract (2024-25 to 2027-28; signed with LAL, traded to DAL)
    # Total $32,000,000 with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "christie-2024-lal-fa",
        1631108,
        LAL,
        signed="2024-07-06",
        ctype="veteran",
        via="early_bird",
        total=32_000_000,
        notes="Four-year, $32M contract signed with LAL, traded to DAL Feb 2025. Player option in 2027-28.",
        seasons=veteran_years(
            2024, 4, S["christie"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Dereck Lively II — 2023 Rd 1 Pick 12 Rookie Scale
    # 2026-27 team option ($7,239,130) exercised
    # -------------------------------------------------------------------------
    *rookie(
        "lively-2023-dal-rookie",
        1641726,
        DAL,
        draft_year=2023,
        src=S["lively"],
        signed="2023-07-06",
        notes="2023 round 1 pick 12. Team option for 2026-27 exercised ($7,239,130).",
        y3=("exercised", S["lively"]),
        y4=("exercised", S["lively"]),
        salaries={
            2026: (7_239_130, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Morez Johnson Jr. — 2026 Rd 1 Pick 9 Rookie Scale
    # Total $30,745,155
    # -------------------------------------------------------------------------
    *rookie(
        "morez-2026-dal-rookie",
        1643516,
        DAL,
        draft_year=2026,
        src=S["morez"],
        signed="2026-07-03",
        notes="2026 round 1 pick 9 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Marcus Sasser — 2023 Rd 1 Pick 25 Rookie Scale (traded to DAL July 2026)
    # 2026-27 fourth-year team option ($5.2M) exercised
    # -------------------------------------------------------------------------
    *rookie(
        "sasser-2023-det-rookie",
        1631204,
        DET,
        draft_year=2023,
        src=S["sasser"],
        signed="2023-07-05",
        notes="2023 round 1 pick 25. Team option for 2026-27 exercised ($5,200,000). Traded to DAL July 2026.",
        y3=("exercised", S["sasser"]),
        y4=("exercised", S["sasser"]),
        salaries={
            2026: (5_200_000, "rounded"),
        },
    ),
    # -------------------------------------------------------------------------
    # Sergio de Larrea — 2026 Rd 1 Pick 25 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "larrea-2026-dal-rookie",
        1643547,
        DAL,
        draft_year=2026,
        src=S["larrea"],
        signed="2026-07-03",
        notes="2026 round 1 pick 25 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
        salaries={
            2026: (3_180_000, "rounded"),
        },
    ),
    # -------------------------------------------------------------------------
    # Moussa Cissé — 2-yr RFA offer sheet matched by DAL (2026-27 to 2027-28)
    # Total $4,700,000
    # -------------------------------------------------------------------------
    *contract(
        "cisse-2026-dal-fa",
        1630619,
        DAL,
        signed="2026-07-08",
        ctype="minimum",
        via="minimum",
        total=4_700_000,
        notes="Two-year, $4.7M contract (matched RFA offer sheet) starting 2026-27.",
        seasons=veteran_years(2026, 2, S["cisse"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Tarik Biberović — 1-yr rookie minimum deal (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "biberovic-2026-dal-fa",
        1641844,
        DAL,
        signed="2026-07-08",
        ctype="minimum",
        via="minimum",
        total=1_273_262,
        notes="One-year rookie minimum contract for 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["biberovic"],
            final_option="none",
            salaries={
                2026: (1_273_262, "exact"),
            },
        ),
    ),
]

if __name__ == "__main__":
    write("dal_2026-27.csv", ROWS)
