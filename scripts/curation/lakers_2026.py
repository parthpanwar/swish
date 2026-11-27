"""Los Angeles Lakers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

LAL = 1610612747
DAL = 1610612742
UTA = 1610612762

S = {
    "opt": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
    "t50": "https://www.hoopsrumors.com/2026/10/nbas-top-50-highest-paid-players-for-2026-27.html",
    "doncic": "https://www.hoopsrumors.com/2022/08/highest-paid-nba-players-by-team-5.html",
    "kessler": "https://www.hoopsrumors.com/2026/07/lakers-acquire-walker-kessler-sign-and-trade.html",
    "reaves": "https://www.hoopsrumors.com/2023/07/austin-reaves-to-sign-four-year-deal-with-lakers.html",
    "vanderbilt": "https://www.hoopsrumors.com/2023/09/lakers-sign-jarred-vanderbilt-to-four-year-extension.html",
    "grimes": "https://www.hoopsrumors.com/2026/07/quentin-grimes-signs-four-year-deal-with-lakers.html",
    "mamukelashvili": "https://www.hoopsrumors.com/2026/07/sandro-mamukelashvili-signs-with-lakers.html",
    "sexton": "https://www.hoopsrumors.com/2026/07/collin-sexton-signs-two-year-deal-with-lakers.html",
    "laravia": "https://www.hoopsrumors.com/2025/07/jake-laravia-signs-two-year-deal-with-lakers.html",
    "hardy": "https://www.hoopsrumors.com/2024/10/jaden-hardy-signs-three-year-extension-with-mavericks.html",
    "carr": "https://www.hoopsrumors.com/2026/07/lakers-sign-first-round-pick-cameron-carr.html",
    "bronny": "https://www.hoopsrumors.com/2024/07/lakers-sign-bronny-james-to-four-year-contract.html",
    "thiero": "https://www.hoopsrumors.com/2025/07/lakers-sign-second-round-pick-adou-thiero.html",
    "looney": "https://www.hoopsrumors.com/2026/07/lakers-sign-kevon-looney.html",
    "thybulle": "https://www.hoopsrumors.com/2026/07/lakers-sign-matisse-thybulle.html",
    "zwilliams": "https://www.hoopsrumors.com/2026/07/lakers-sign-ziaire-williams.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Luka Dončić — 5-yr designated rookie supermax extension (2022-23 to 2026-27; signed with DAL, traded to LAL)
    # Total: $215,159,700 starting at $37,096,500 with 8% annual raises.
    # -------------------------------------------------------------------------
    *contract(
        "doncic-2021-dal-ext",
        1629029,
        DAL,
        signed="2021-08-10",
        ctype="extension",
        via="rookie_scale",
        total=215_159_700,
        notes="Five-year designated rookie max extension (30% of cap with 8% raises) starting 2022-23 at $37,096,500 with player option in 2026-27 ($48,967,380). Traded to LAL Feb 2025.",
        seasons=veteran_years(
            2022,
            5,
            S["doncic"],
            final_option="player",
            final_decision="declined",
            salaries={
                2022: (37_096_500, "exact"),
                2023: (40_064_220, "exact"),
                2024: (43_031_940, "exact"),
                2025: (45_999_660, "exact"),
                2026: (48_967_380, "exact"),
            },
        ),
    ),
    # Luka Dončić — Lakers extension that begins in 2026-27. T50 lists a 2026-27 salary
    # ($49,488,300) different from the old contract's $48,967,380 option, so the 2026-27 option
    # above is marked declined (inference: superseded by the extension; stated here).
    *contract(
        "doncic-2025-lal-ext",
        1629029,
        LAL,
        ctype="extension",
        via="bird",
        term_known=False,
        notes=(
            'T50 lists "Luka Doncic, Lakers: $49,488,300" for 2026-27, which is not the old contract\'s '
            "$48,967,380 option figure, so a newer Lakers contract covers 2026-27. Its length and later "
            "salaries were not confirmed on a page read in full."
        ),
        seasons=[
            {"season": "2026-27", "src": S["t50"], "salary": 49_488_300, "precision": "exact"}
        ],
    ),
    # -------------------------------------------------------------------------
    # Walker Kessler — 4-yr sign-and-trade contract (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "kessler-2026-lal-fa",
        1631117,
        LAL,
        signed="2026-07-08",
        ctype="veteran",
        via="cap_room",
        total=130_000_000,
        notes="Four-year, $130M contract starting 2026-27 with player option in 2029-30 and 15% trade kicker.",
        seasons=veteran_years(
            2026, 4, S["kessler"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Quentin Grimes — 4-yr contract (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "grimes-2026-lal-fa",
        1629656,
        LAL,
        signed="2026-07-07",
        ctype="veteran",
        via="cap_room",
        total=60_000_000,
        notes="Four-year, $60M contract starting 2026-27 with player option in 2029-30.",
        seasons=veteran_years(
            2026, 4, S["grimes"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Sandro Mamukelashvili — 4-yr contract (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "mamukelashvili-2026-lal-fa",
        1630572,
        LAL,
        signed="2026-07-07",
        ctype="veteran",
        via="cap_room",
        total=52_000_000,
        notes="Four-year, $52M fully guaranteed contract starting 2026-27 with player option in 2029-30.",
        seasons=veteran_years(
            2026, 4, S["mamukelashvili"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Austin Reaves — 4-yr contract (2023-24 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "reaves-2023-lal-fa",
        1630559,
        LAL,
        signed="2023-07-06",
        ctype="veteran",
        via="early_bird",
        total=53_827_872,
        notes=(
            "Four-year, $53.8M Early Bird maximum contract starting 2023-24 with player option in 2026-27. "
            'Option declined: "Austin Reaves ($14,898,786): Opted out" (2026-27 player option decisions page).'
        ),
        seasons=[
            *veteran_years(2023, 3, S["reaves"], final_option="none"),
            {"season": "2026-27", "src": S["opt"], "option": "player", "decision": "declined"},
        ],
    ),
    # Austin Reaves — new Lakers contract after opting out (2026). Term not confirmed.
    *contract(
        "reaves-2026-lal",
        1630559,
        LAL,
        ctype="veteran",
        via="bird",
        term_known=False,
        notes=(
            'New contract after declining his 2026-27 option. T50 lists "Austin Reaves, Lakers: $41,240,250". '
            "Length and later salaries not confirmed on a page read in full."
        ),
        seasons=[
            {"season": "2026-27", "src": S["t50"], "salary": 41_240_250, "precision": "exact"}
        ],
    ),
    # -------------------------------------------------------------------------
    # Jarred Vanderbilt — 4-yr extension (2024-25 to 2027-28)
    # -------------------------------------------------------------------------
    *contract(
        "vanderbilt-2023-lal-ext",
        1629020,
        LAL,
        signed="2023-09-15",
        ctype="extension",
        via="bird",
        total=48_000_000,
        notes="Four-year, $48M extension starting 2024-25 with player option in 2027-28.",
        seasons=veteran_years(
            2024, 4, S["vanderbilt"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Collin Sexton — 2-yr contract (2026-27 to 2027-28)
    # -------------------------------------------------------------------------
    *contract(
        "sexton-2026-lal-fa",
        1629012,
        LAL,
        signed="2026-07-11",
        ctype="veteran",
        via="room_mle",
        total=19_000_000,
        notes="Two-year, $19M contract starting 2026-27 with player option in 2027-28.",
        seasons=veteran_years(
            2026, 2, S["sexton"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Jaden Hardy — 3-yr extension (2025-26 to 2027-28; signed with DAL, traded to LAL)
    # -------------------------------------------------------------------------
    *contract(
        "hardy-2024-dal-ext",
        1630702,
        DAL,
        signed="2024-10-22",
        ctype="extension",
        via="bird",
        total=18_000_000,
        notes="Three-year, $18M extension starting 2025-26 with team option in 2027-28. Traded to LAL July 2026.",
        seasons=veteran_years(2025, 3, S["hardy"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Jake LaRavia — 2-yr contract (2025-26 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "laravia-2025-lal-fa",
        1631222,
        LAL,
        signed="2025-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=12_000_000,
        notes="Two-year, $12M contract starting 2025-26.",
        seasons=veteran_years(2025, 2, S["laravia"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Cameron Carr — 2026 Rd 1 Pick 24 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "carr-2026-lal-rookie",
        1643418,
        LAL,
        draft_year=2026,
        src=S["carr"],
        signed="2026-07-02",
        notes="2026 round 1 pick 24 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
        salaries={
            2026: (3_315_360, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Bronny James — 4-yr contract (2024-25 to 2027-28) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "james-2024-lal-rookie",
        1642355,
        LAL,
        signed="2024-07-03",
        ctype="minimum",
        via="minimum",
        total=7_895_796,
        notes="Four-year, $7.9M contract via second-round pick exception with team option in final year.",
        seasons=veteran_years(2024, 4, S["bronny"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Adou Thiero — 3-yr contract (2025-26 to 2027-28) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "thiero-2025-lal-rookie",
        1642876,
        LAL,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        total=5_950_000,
        notes="Three-year, $5.95M contract via second-round pick exception with team option in 2027-28.",
        seasons=veteran_years(2025, 3, S["thiero"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Kevon Looney — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "looney-2026-lal-fa",
        1626172,
        LAL,
        signed="2026-07-12",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529).",
        seasons=veteran_years(
            2026,
            1,
            S["looney"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Matisse Thybulle — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "thybulle-2026-lal-fa",
        1629680,
        LAL,
        signed="2026-07-27",
        ctype="minimum",
        via="minimum",
        total=3_303_771,
        notes="One-year minimum contract for 7 YOS in 2026-27 ($3,303,771).",
        seasons=veteran_years(
            2026,
            1,
            S["thybulle"],
            final_option="none",
            salaries={
                2026: (3_303_771, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Ziaire Williams — 1-yr minimum contract (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "zwilliams-2026-lal-fa",
        1630533,
        LAL,
        signed="2026-07-19",
        ctype="minimum",
        via="minimum",
        total=2_845_883,
        notes="One-year minimum contract for 5 YOS in 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["zwilliams"],
            final_option="none",
            salaries={
                2026: (2_845_883, "exact"),
            },
        ),
    ),
]

if __name__ == "__main__":
    write("lal_2026-27.csv", ROWS)
