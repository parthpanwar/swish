"""Memphis Grizzlies contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

MEM = 1610612763
POR = 1610612757
DET = 1610612765
UTA = 1610612762

S = {
    "grant": "https://www.hoopsrumors.com/2023/07/jerami-green-to-sign-five-year-deal-with-trail-blazers.html",
    "stewart": "https://www.hoopsrumors.com/2023/07/pistons-reach-four-year-extension-agreement-with-isaiah-stewart.html",
    "jerome": "https://www.hoopsrumors.com/2025/07/grizzlies-sign-ty-jerome-to-three-year-contract.html",
    "pippen": "https://www.hoopsrumors.com/2024/10/grizzlies-sign-scotty-pippen-jr-to-four-year-contract.html",
    "gg_jackson": "https://www.hoopsrumors.com/2024/02/grizzlies-sign-gg-jackson-to-four-year-contract.html",
    "wells": "https://www.hoopsrumors.com/2024/07/grizzlies-signing-jaylen-wells-to-4-year-deal.html",
    "spencer": "https://www.hoopsrumors.com/2025/07/grizzlies-cam-spencer-amend-terms-of-contract-agreement.html",
    "prosper": "https://www.hoopsrumors.com/2025/09/grizzlies-sign-olivier-maxence-prosper.html",
    "post": "https://www.hoopsrumors.com/2026/07/grizzlies-sign-second-round-pick-quinten-post.html",
    "rookie_2023": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "rookie_2024": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "rookie_2025": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "rookie_2026": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Jerami Grant — 5-yr $160M contract signed July 2023 with POR (starts 2023-24; traded to MEM).
    *contract(
        "grant-2023-por",
        203924,
        POR,
        signed="2023-07-09",
        ctype="veteran",
        via="bird",
        total=160_000_000,
        notes="Five-year $160M deal signed July 2023 with POR; 2027-28 player option. Traded to MEM.",
        seasons=veteran_years(2023, 5, S["grant"], final_option="player"),
    ),
    # 2. Isaiah Stewart — 4-yr $64M rookie extension signed July 2023 with DET (starts 2024-25; traded to MEM).
    *contract(
        "stewart-2023-det-ext",
        1630191,
        DET,
        signed="2023-07-12",
        ctype="extension",
        via="bird",
        total=64_000_000,
        notes="Four-year rookie extension starting 2024-25 with 2027-28 team option. Traded to MEM.",
        seasons=veteran_years(2024, 4, S["stewart"], final_option="team", final_decision="pending"),
    ),
    # 3. Ty Jerome — 3-yr $28M contract signed July 2025 (starts 2025-26; 2027-28 player option).
    *contract(
        "jerome-2025-mem",
        1629660,
        MEM,
        signed="2025-07-06",
        ctype="veteran",
        via="room_mle",
        total=28_000_000,
        notes="Three-year $28M contract signed July 2025 with 2027-28 player option.",
        seasons=veteran_years(
            2025, 3, S["jerome"], final_option="player", final_decision="pending"
        ),
    ),
    # 4. Scotty Pippen Jr. — 4-yr contract signed Oct 2024.
    *contract(
        "pippen-2024-mem",
        1630590,
        MEM,
        signed="2024-10-15",
        ctype="veteran",
        via="minimum",
        notes="Four-year contract signed Oct 2024; team option for 2027-28.",
        seasons=veteran_years(2024, 4, S["pippen"], final_option="team", final_decision="pending"),
    ),
    # 5. GG Jackson — 4-yr $8.5M contract signed Feb 2024.
    *contract(
        "jackson-2024-mem",
        1641713,
        MEM,
        signed="2024-02-08",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=8_500_000,
        notes="Four-year $8.5M deal signed Feb 2024; team option for 2026-27.",
        seasons=veteran_years(
            2023, 4, S["gg_jackson"], final_option="team", final_decision="exercised"
        ),
    ),
    # 6. Jaylen Wells — 4-yr contract signed July 2024 with MEM.
    *contract(
        "wells-2024-mem",
        1642377,
        MEM,
        signed="2024-07-06",
        ctype="veteran",
        via="minimum",
        total=7_895_796,
        notes="Four-year minimum contract signed July 2024; team option for 2027-28.",
        seasons=veteran_years(2024, 4, S["wells"], final_option="team", final_decision="pending"),
    ),
    # 7. Cam Spencer — 4-yr contract signed July 2025 with MEM.
    *contract(
        "spencer-2025-mem",
        1642285,
        MEM,
        signed="2025-07-08",
        ctype="veteran",
        via="cap_room",
        total=10_500_000,
        notes="Four-year contract signed July 2025; team option for 2028-29.",
        seasons=veteran_years(2025, 4, S["spencer"], final_option="team", final_decision="pending"),
    ),
    # 8. Olivier-Maxence Prosper — minimum contract signed Sept 2025.
    *contract(
        "prosper-2025-mem",
        1641765,
        MEM,
        signed="2025-09-04",
        ctype="veteran",
        via="minimum",
        notes="Minimum contract signed Sept 2025.",
        seasons=veteran_years(
            2025, 2, S["prosper"], final_option="team", final_decision="exercised"
        ),
    ),
    # 9. Quinten Post — 2024 2nd round contract (pick 52).
    *contract(
        "post-2024-mem",
        1642366,
        MEM,
        signed="2024-07-08",
        ctype="veteran",
        via="minimum",
        notes="2024 Rd 2 Pick 52 minimum contract.",
        seasons=veteran_years(2024, 3, S["post"], final_option="team", final_decision="exercised"),
    ),
    # 10. Kris Murray — 2023 Rd 1 Pick 23 rookie scale contract (POR -> MEM).
    *rookie(
        "murray-2023-por-rookie",
        1631200,
        POR,
        draft_year=2023,
        src=S["rookie_2023"],
        signed="2023-07-01",
        y3=("exercised", S["rookie_2023"]),
        y4=("exercised", S["rookie_2023"]),
    ),
    # 11. Taylor Hendricks — 2023 Rd 1 Pick 9 rookie scale contract (UTA -> MEM).
    *rookie(
        "hendricks-2023-uta-rookie",
        1641707,
        UTA,
        draft_year=2023,
        src=S["rookie_2023"],
        signed="2023-07-02",
        y3=("exercised", S["rookie_2023"]),
        y4=("exercised", S["rookie_2023"]),
    ),
    # 12. Zach Edey — 2024 Rd 1 Pick 9 rookie scale contract.
    *rookie(
        "edey-2024-mem-rookie",
        1641744,
        MEM,
        draft_year=2024,
        src=S["rookie_2024"],
        signed="2024-07-06",
        y3=("exercised", S["rookie_2024"]),
        y4=("pending", ""),
    ),
    # 13. Cedric Coward — 2025 Rd 1 Pick 11 rookie scale contract.
    *rookie(
        "coward-2025-mem-rookie",
        1642907,
        MEM,
        draft_year=2025,
        src=S["rookie_2025"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 14. Cameron Boozer — 2026 Rd 1 Pick 3 rookie scale contract.
    *rookie(
        "boozer-2026-mem-rookie",
        1643409,
        MEM,
        draft_year=2026,
        src=S["rookie_2026"],
        signed="2026-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 15. Karim López — 2026 Rd 1 Pick 24 rookie scale contract.
    *rookie(
        "lopez-2026-mem-rookie",
        1643510,
        MEM,
        draft_year=2026,
        src=S["rookie_2026"],
        signed="2026-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("mem_2026-27.csv", ROWS)
