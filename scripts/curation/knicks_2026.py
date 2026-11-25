"""New York Knicks contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

NYK = 1610612752
MIN = 1610612750
NOP = 1610612740

S = {
    "brunson": "https://www.hoopsrumors.com/2024/07/jalen-brunson-agrees-to-four-year-extension-with-knicks.html",
    "hart": "https://www.hoopsrumors.com/2023/08/knicks-josh-hart-finalizing-four-year-extension.html",
    "anunoby": "https://www.hoopsrumors.com/2024/07/og-anunoby-to-sign-five-year-contract-with-knicks.html",
    "towns": "https://www.hoopsrumors.com/2022/07/nikola-jokic-nuggets-agree-to-super-max-extension.html",  # KAT signed 2022 supermax with MIN
    "bridges": "https://www.hoopsrumors.com/2024/07/jalen-brunson-agrees-to-four-year-extension-with-knicks.html",
    "mcbride": "https://www.hoopsrumors.com/2023/12/miles-mcbride-agrees-to-three-year-13mm-extension.html",
    "dadiet": "https://www.hoopsrumors.com/2024/07/knicks-sign-first-rounder-dadiet-for-less-than-standard-rookie-scale-amount.html",
    "kolek": "https://www.hoopsrumors.com/2024/07/knicks-sign-tyler-kolek-to-four-year-contract.html",
    "alvarado": "https://www.hoopsrumors.com/2024/09/pelicans-sign-jose-alvarado-to-two-year-extension.html",
    "clarkson": "https://www.hoopsrumors.com/2026/07/knicks-re-sign-jordan-clarkson.html",
    "drummond": "https://www.hoopsrumors.com/2026/07/knicks-sign-andre-drummond.html",
    "wiseman": "https://www.hoopsrumors.com/2026/09/knicks-sign-james-wiseman.html",
    "shamet": "https://www.hoopsrumors.com/2025/09/knicks-sign-landry-shamet.html",
    "diawara": "https://www.hoopsrumors.com/2026/07/knicks-re-sign-mohamed-diawara.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Jalen Brunson — 4-yr extension (2025-26 to 2028-29)
    # -------------------------------------------------------------------------
    *contract(
        "brunson-2024-nyk-ext",
        1628973,
        NYK,
        signed="2024-07-12",
        ctype="extension",
        via="bird",
        total=156_500_000,
        notes="Four-year, $156.5M extension starting 2025-26 with player option in 2028-29.",
        seasons=veteran_years(
            2025, 4, S["brunson"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Karl-Anthony Towns — 4-yr supermax extension (2024-25 to 2027-28; signed with MIN, traded to NYK)
    # -------------------------------------------------------------------------
    *contract(
        "towns-2022-min-ext",
        1626157,
        MIN,
        signed="2022-07-07",
        ctype="extension",
        via="bird",
        notes="Four-year supermax extension starting 2024-25 at 35% of cap with 8% raises and a player option in final year.",
        seasons=veteran_years(2024, 4, S["towns"], final_option="player", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # OG Anunoby — 5-yr contract (2024-25 to 2028-29)
    # -------------------------------------------------------------------------
    *contract(
        "anunoby-2024-nyk-fa",
        1628384,
        NYK,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=212_500_000,
        notes="Five-year, $212.5M contract starting 2024-25 with player option in 2028-29 and 15% trade kicker.",
        seasons=veteran_years(
            2024, 5, S["anunoby"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Mikal Bridges — 4-yr extension (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "bridges-2025-nyk-ext",
        1628969,
        NYK,
        signed="2025-08-01",
        ctype="extension",
        via="bird",
        total=150_000_000,
        notes="Four-year, $150M extension starting 2026-27 with player option in 2029-30.",
        seasons=veteran_years(
            2026, 4, S["bridges"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Josh Hart — 4-yr extension (2024-25 to 2027-28)
    # -------------------------------------------------------------------------
    *contract(
        "hart-2023-nyk-ext",
        1628404,
        NYK,
        signed="2023-08-10",
        ctype="extension",
        via="bird",
        total=81_000_000,
        notes="Four-year, $81M extension starting 2024-25.",
        seasons=veteran_years(2024, 4, S["hart"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Miles McBride — 3-yr extension (2024-25 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "mcbride-2023-nyk-ext",
        1630540,
        NYK,
        signed="2023-12-30",
        ctype="extension",
        via="bird",
        total=13_000_000,
        notes="Three-year, $13M fully guaranteed extension through 2026-27.",
        seasons=veteran_years(2024, 3, S["mcbride"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Jose Alvarado — 2-yr extension signed with NOP (2025-26 to 2026-27; traded to NYK)
    # -------------------------------------------------------------------------
    *contract(
        "alvarado-2024-nop-ext",
        1630631,
        NOP,
        signed="2024-09-28",
        ctype="extension",
        via="bird",
        total=9_000_000,
        notes="Two-year, $9M extension starting 2025-26 with player option in 2026-27. Traded to NYK Feb 2026.",
        seasons=veteran_years(
            2025, 2, S["alvarado"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Pacôme Dadiet — 2024 Rd 1 Pick 25 (under-scale: 80% Y1, 120% Y2-Y4)
    # -------------------------------------------------------------------------
    *rookie(
        "dadiet-2024-nyk-rookie",
        1642359,
        NYK,
        draft_year=2024,
        src=S["dadiet"],
        signed="2024-07-04",
        notes="2024 round 1 pick 25. Signed for 80% rookie scale in Y1 ($1,808,080). Third-year option exercised.",
        y3=("exercised", S["dadiet"]),
        y4=("pending", ""),
        salaries={
            2024: (1_808_080, "exact"),
            2026: (2_983_680, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Tyler Kolek — 4-yr contract (2024-25 to 2027-28) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "kolek-2024-nyk-rookie",
        1642278,
        NYK,
        signed="2024-07-05",
        ctype="minimum",
        via="minimum",
        total=9_060_000,
        notes="Four-year, $9.06M contract via second-round pick exception.",
        seasons=veteran_years(2024, 4, S["kolek"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Mohamed Diawara — 4-yr contract (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "diawara-2026-nyk-fa",
        1642885,
        NYK,
        signed="2026-07-06",
        ctype="veteran",
        via="non_bird",
        total=11_280_000,
        notes="Four-year, $11.28M contract starting 2026-27 with team option in final year.",
        seasons=veteran_years(2026, 4, S["diawara"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Jordan Clarkson — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "clarkson-2026-nyk-fa",
        203903,
        NYK,
        signed="2026-07-07",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529).",
        seasons=veteran_years(
            2026,
            1,
            S["clarkson"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Andre Drummond — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "drummond-2026-nyk-fa",
        203083,
        NYK,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529).",
        seasons=veteran_years(
            2026,
            1,
            S["drummond"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # James Wiseman — 1-yr minimum contract (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "wiseman-2026-nyk-fa",
        1630164,
        NYK,
        signed="2026-09-15",
        ctype="minimum",
        via="minimum",
        total=2_845_883,
        notes="One-year minimum contract for 5 YOS in 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["wiseman"],
            final_option="none",
            salaries={
                2026: (2_845_883, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Landry Shamet — 1-yr minimum contract (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "shamet-2026-nyk-fa",
        1629013,
        NYK,
        signed="2026-09-14",
        ctype="minimum",
        via="minimum",
        total=3_303_771,
        notes="One-year minimum contract for 8 YOS in 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["shamet"],
            final_option="none",
            salaries={
                2026: (3_303_771, "exact"),
            },
        ),
    ),
]

if __name__ == "__main__":
    write("nyk_2026-27.csv", ROWS)
