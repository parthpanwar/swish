"""Sacramento Kings contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

SAC = 1610612758
ATL = 1610612737
CHI = 1610612741

S = {
    "sabonis": "https://www.hoopsrumors.com/2023/07/kings-agree-to-renegotiate-extend-domantas-sabonis-contract.html",
    "lavine": "https://www.hoopsrumors.com/2022/07/bulls-zach-lavine-agree-to-five-year-max-deal.html",
    "murray": "https://www.hoopsrumors.com/2025/10/kings-sign-keegan-murray-to-five-year-extension.html",
    "hunter": "https://www.hoopsrumors.com/2022/10/deandre-hunter-reaches-four-year-extension-deal-with-hawks.html",
    "monk": "https://www.hoopsrumors.com/2024/06/kings-re-sign-malik-monk-to-four-year-contract.html",
    "achiuwa": "https://www.hoopsrumors.com/2026/06/kings-precious-achiuwa-agree-to-two-year-deal.html",
    "simmons": "https://www.hoopsrumors.com/2026/09/kings-ben-simmons-agree-to-one-year-deal.html",
    "plowden": "https://www.hoopsrumors.com/2026/07/kings-daeqwon-plowden-agree-to-two-year-contract.html",
    "cardwell": "https://www.hoopsrumors.com/2026/02/kings-convert-dylan-cardwell-to-four-year-standard-deal.html",
    "raynaud": "https://www.hoopsrumors.com/2025/07/kings-sign-maxime-raynaud-to-three-year-deal.html",
    "vincent": "https://www.hoopsrumors.com/2026/11/kings-to-sign-gabe-vincent.html",
    "plumlee": "https://www.hoopsrumors.com/2026/11/mason-plumlee-to-sign-with-kings.html",
    "sharp": "https://www.hoopsrumors.com/2026/07/2026-nba-draft-pick-signings.html",
    "rookie_2026": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Domantas Sabonis — 4-yr $186M extension signed July 2023 with SAC (starts 2024-25).
    *contract(
        "sabonis-2023-sac-ext",
        1627734,
        SAC,
        signed="2023-07-08",
        ctype="extension",
        via="bird",
        total=186_000_000,
        notes="Four-year veteran extension starting 2024-25 with no options.",
        seasons=veteran_years(2024, 4, S["sabonis"], final_option="none"),
    ),
    # 2. Zach LaVine — 5-yr max contract signed July 2022 with CHI (starts 2022-23; 2026-27 player option; traded to SAC).
    *contract(
        "lavine-2022-chi",
        203897,
        CHI,
        signed="2022-07-07",
        ctype="veteran",
        via="bird",
        total=215_159_700,
        notes="Five-year max contract starting 2022-23 with 2026-27 player option. Traded to SAC.",
        seasons=veteran_years(2022, 5, S["lavine"], final_option="player"),
    ),
    # 3. Keegan Murray — 5-yr $140M rookie extension signed Oct 2025 with SAC (starts 2026-27).
    *contract(
        "murray-2025-sac-ext",
        1631099,
        SAC,
        signed="2025-10-18",
        ctype="extension",
        via="bird",
        total=140_000_000,
        notes="Five-year rookie scale extension starting 2026-27. No options.",
        seasons=veteran_years(2026, 5, S["murray"], final_option="none"),
    ),
    # 4. De'Andre Hunter — 4-yr $90M extension signed Oct 2022 with ATL (starts 2023-24; traded to SAC).
    *contract(
        "hunter-2022-atl-ext",
        1629631,
        ATL,
        signed="2022-10-17",
        ctype="extension",
        via="bird",
        total=90_000_000,
        notes="Four-year rookie extension starting 2023-24. Traded to SAC.",
        seasons=veteran_years(2023, 4, S["hunter"], final_option="none"),
    ),
    # 5. Malik Monk — 4-yr $78M contract signed June 2024 with SAC (starts 2024-25; 2027-28 player option).
    *contract(
        "monk-2024-sac",
        1628370,
        SAC,
        signed="2024-06-21",
        ctype="veteran",
        via="early_bird",
        total=77_975_259,
        notes="Four-year contract signed June 2024 with 2027-28 player option.",
        seasons=veteran_years(2024, 4, S["monk"], final_option="player"),
    ),
    # 6. Precious Achiuwa — 2-yr $11.5M contract signed July 2026 with SAC (starts 2026-27).
    *contract(
        "achiuwa-2026-sac",
        1630173,
        SAC,
        signed="2026-07-07",
        ctype="veteran",
        via="bi_annual",
        total=11_500_000,
        notes="Two-year contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["achiuwa"], final_option="unknown"),
    ),
    # 7. Ben Simmons — 1-yr minimum-salary deal signed Sept 2026 with SAC.
    *contract(
        "simmons-2026-sac",
        1627732,
        SAC,
        signed="2026-09-15",
        ctype="veteran",
        via="minimum",
        notes="One-year veteran minimum contract signed Sept 2026.",
        seasons=veteran_years(2026, 1, S["simmons"], final_option="none"),
    ),
    # 8. Daeqwon Plowden — 2-yr minimum contract signed July 2026 with SAC.
    *contract(
        "plowden-2026-sac",
        1631342,
        SAC,
        signed="2026-07-10",
        ctype="veteran",
        via="minimum",
        notes="Two-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["plowden"], final_option="unknown"),
    ),
    # 9. Dylan Cardwell — 4-yr standard conversion signed Feb 2026 with SAC.
    *contract(
        "cardwell-2026-sac",
        1642928,
        SAC,
        signed="2026-02-10",
        ctype="veteran",
        via="minimum",
        notes="Four-year standard contract converting two-way deal.",
        seasons=veteran_years(
            2025, 4, S["cardwell"], final_option="team", final_decision="pending"
        ),
    ),
    # 10. Maxime Raynaud — 3-yr contract signed July 2025 with SAC (2025-26 through 2027-28).
    *contract(
        "raynaud-2025-sac",
        1642875,
        SAC,
        signed="2025-07-06",
        ctype="veteran",
        via="minimum",
        total=5_950_000,
        notes="Three-year contract signed July 2025 with 2027-28 team option.",
        seasons=veteran_years(2025, 3, S["raynaud"], final_option="team", final_decision="pending"),
    ),
    # 11. Gabe Vincent — 1-yr minimum deal signed Nov 2026 with SAC.
    *contract(
        "vincent-2026-sac",
        1629216,
        SAC,
        signed="2026-11-10",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed Nov 2026 with SAC.",
        seasons=veteran_years(2026, 1, S["vincent"], final_option="none"),
    ),
    # 12. Mason Plumlee — 1-yr minimum deal signed Nov 2026 with SAC.
    *contract(
        "plumlee-2026-sac",
        203486,
        SAC,
        signed="2026-11-11",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed Nov 2026 with SAC.",
        seasons=veteran_years(2026, 1, S["plumlee"], final_option="none"),
    ),
    # 13. Emanuel Sharp — 2026 Rd 2 Pick 45 minimum contract.
    *contract(
        "sharp-2026-sac",
        1643567,
        SAC,
        signed="2026-07-06",
        ctype="veteran",
        via="minimum",
        notes="2026 Rd 2 Pick 45 minimum contract.",
        seasons=veteran_years(2026, 2, S["sharp"], final_option="team", final_decision="pending"),
    ),
    # 14. Darius Acuff Jr. — 2026 Rd 1 Pick 7 rookie scale contract.
    *rookie(
        "acuff-2026-sac-rookie",
        1643411,
        SAC,
        draft_year=2026,
        src=S["rookie_2026"],
        signed="2026-07-05",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 15. Alex Karaban — 2026 Rd 1 Pick 29 rookie scale contract.
    *rookie(
        "karaban-2026-sac-rookie",
        1642284,
        SAC,
        draft_year=2026,
        src=S["rookie_2026"],
        signed="2026-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("sac_2026-27.csv", ROWS)
