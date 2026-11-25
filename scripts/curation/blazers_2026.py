"""Portland Trail Blazers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

POR = 1610612757
MEM = 1610612763
BOS = 1610612738
WAS = 1610612764
ATL = 1610612737
PHX = 1610612756
SAS = 1610612759

S = {
    "lillard": "https://www.hoopsrumors.com/2022/07/damian-lillard-to-sign-two-year-super-max-extension.html",
    "morant": "https://www.hoopsrumors.com/2022/07/grizzlies-ja-morant-agree-to-five-year-max-extension.html",
    "holiday": "https://www.hoopsrumors.com/2024/04/celtics-jrue-holiday-agree-to-four-year-extension.html",
    "sharpe": "https://www.hoopsrumors.com/2025/10/blazers-shaedon-sharpe-agree-to-four-year-extension.html",
    "avdija": "https://www.hoopsrumors.com/2023/10/wizards-deni-avdija-agree-to-four-year-extension.html",
    "williams": "https://www.hoopsrumors.com/2026/06/robert-williams-returning-to-trail-blazers-on-three-year-deal.html",
    "krejci": "https://www.hoopsrumors.com/2024/07/hawks-to-sign-vit-krejci-to-four-year-contract.html",
    "camara": "https://www.hoopsrumors.com/2023/07/suns-sign-second-rounder-toumani-camara.html",
    "carlson": "https://www.hoopsrumors.com/2026/06/branden-carlson-to-sign-one-year-deal-with-blazers.html",
    "potter": "https://www.hoopsrumors.com/2026/07/pacers-to-waive-micah-potter.html",
    "cissoko": "https://www.hoopsrumors.com/2023/08/contract-details-cissoko-temple-t-antetokounmpo-more.html",
    "rookie_2023": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "rookie_2024": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "rookie_2025": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
}

ROWS = [
    # 1. Damian Lillard — 2-yr super-max extension signed July 2022 with POR (starts 2025-26; 2026-27 player option).
    *contract(
        "lillard-2022-por-ext",
        203081,
        POR,
        signed="2022-07-09",
        ctype="extension",
        via="bird",
        total=121_774_039,
        notes="Two-year veteran max extension starting 2025-26; 2026-27 player option.",
        seasons=veteran_years(2025, 2, S["lillard"], final_option="player"),
    ),
    # 2. Ja Morant — 5-yr max rookie extension signed July 2022 with MEM (starts 2023-24; traded to POR).
    *contract(
        "morant-2022-mem-ext",
        1629630,
        MEM,
        signed="2022-07-06",
        ctype="extension",
        via="bird",
        total=197_230_450,
        notes="Five-year designated rookie max extension starting 2023-24. Traded to POR.",
        seasons=veteran_years(2023, 5, S["morant"], final_option="none"),
    ),
    # 3. Jrue Holiday — 4-yr $135M extension signed April 2024 with BOS (starts 2024-25; 2027-28 player option; traded to POR).
    *contract(
        "holiday-2024-bos-ext",
        201950,
        BOS,
        signed="2024-04-10",
        ctype="extension",
        via="bird",
        total=135_000_000,
        notes="Four-year veteran extension starting 2024-25; 2027-28 player option. Traded to POR.",
        seasons=veteran_years(2024, 4, S["holiday"], final_option="player"),
    ),
    # 4. Shaedon Sharpe — 4-yr $90M rookie extension signed Oct 2025 with POR (starts 2026-27).
    *contract(
        "sharpe-2025-por-ext",
        1631101,
        POR,
        signed="2025-10-20",
        ctype="extension",
        via="bird",
        total=90_000_000,
        notes="Four-year rookie extension starting 2026-27. No option.",
        seasons=veteran_years(2026, 4, S["sharpe"], final_option="none"),
    ),
    # 5. Deni Avdija — 4-yr $55M rookie extension signed Oct 2023 with WAS (starts 2024-25; traded to POR).
    *contract(
        "avdija-2023-was-ext",
        1630166,
        WAS,
        signed="2023-10-22",
        ctype="extension",
        via="bird",
        total=55_000_000,
        notes="Four-year rookie extension starting 2024-25 with descending structure. Traded to POR.",
        seasons=veteran_years(2024, 4, S["avdija"], final_option="none"),
    ),
    # 6. Robert Williams III — 3-yr $44M extension signed June 2026 with POR (starts 2026-27; $14M in year 1).
    *contract(
        "williams-2026-por-ext",
        1629057,
        POR,
        signed="2026-06-30",
        ctype="extension",
        via="bird",
        total=44_000_000,
        notes="Three-year extension signed June 2026; 2026-27 fully guaranteed at $14M.",
        seasons=veteran_years(
            2026, 3, S["williams"], final_option="none", salaries={2026: (14_000_000, "exact")}
        ),
    ),
    # 7. Vít Krejčí — 4-yr contract signed July 2024 with ATL (starts 2024-25; traded to POR).
    *contract(
        "krejci-2024-atl",
        1630249,
        ATL,
        signed="2024-07-12",
        ctype="veteran",
        via="minimum",
        total=10_190_000,
        notes="Four-year contract signed July 2024 with ATL, traded to POR.",
        seasons=veteran_years(2024, 4, S["krejci"], final_option="team", final_decision="pending"),
    ),
    # 8. Toumani Camara — 4-yr contract signed July 2023 with PHX (starts 2023-24; traded to POR).
    *contract(
        "camara-2023-phx",
        1641739,
        PHX,
        signed="2023-07-03",
        ctype="veteran",
        via="minimum",
        notes="Four-year contract signed July 2023 with PHX; traded to POR. 2026-27 is team option.",
        seasons=veteran_years(
            2023, 4, S["camara"], final_option="team", final_decision="exercised"
        ),
    ),
    # 9. Sidy Cissoko — 3-yr contract signed July 2023 with SAS (starts 2023-24; traded to POR).
    *contract(
        "cissoko-2023-sas",
        1631321,
        SAS,
        signed="2023-07-27",
        ctype="veteran",
        via="minimum",
        notes="Three-year minimum contract signed July 2023; third season is 2025-26. Re-signed with POR.",
        seasons=veteran_years(2025, 2, S["cissoko"], final_option="none"),
    ),
    # 10. Branden Carlson — 1-yr minimum deal signed June 2026 with POR.
    *contract(
        "carlson-2026-por",
        1642382,
        POR,
        signed="2026-06-30",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum-salary contract signed June 2026 with POR.",
        seasons=veteran_years(2026, 1, S["carlson"], final_option="none"),
    ),
    # 11. Micah Potter — claimed off waivers July 2026 (1-yr minimum deal for 2026-27).
    *contract(
        "potter-2026-por",
        1630695,
        POR,
        signed="2026-07-10",
        ctype="veteran",
        via="minimum",
        notes="Claimed off waivers July 2026; minimum-salary contract for 2026-27.",
        seasons=veteran_years(2026, 1, S["potter"], final_option="none"),
    ),
    # 12. Scoot Henderson — 2023 Rd 1 Pick 3 rookie scale contract.
    *rookie(
        "henderson-2023-por-rookie",
        1630703,
        POR,
        draft_year=2023,
        src=S["rookie_2023"],
        signed="2023-07-01",
        y3=("exercised", S["rookie_2023"]),
        y4=("exercised", S["rookie_2023"]),
    ),
    # 13. Donovan Clingan — 2024 Rd 1 Pick 7 rookie scale contract.
    *rookie(
        "clingan-2024-por-rookie",
        1642270,
        POR,
        draft_year=2024,
        src=S["rookie_2024"],
        signed="2024-07-04",
        y3=("exercised", S["rookie_2024"]),
        y4=("pending", ""),
    ),
    # 14. Yang Hansen — 2025 Rd 1 Pick 16 rookie scale contract.
    *rookie(
        "yang-2025-por-rookie",
        1642905,
        POR,
        draft_year=2025,
        src=S["rookie_2025"],
        signed="2025-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("por_2026-27.csv", ROWS)
