"""Utah Jazz contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import ROOKIE_NOTE, contract, rookie, veteran_years, write

UTA = 1610612762
MEM = 1610612763
DAL = 1610612742
POR = 1610612757

S = {
    "markkanen": "https://www.hoopsrumors.com/2024/08/lauri-markkanen-signs-five-year-extension-with-jazz.html",
    "jjj": "https://www.hoopsrumors.com/2025/07/jaren-jackson-jr-signs-five-year-max-extension-with-grizzlies.html",
    "green": "https://www.hoopsrumors.com/2023/10/josh-green-signs-three-year-extension-with-mavericks.html",
    "okogie": "https://www.hoopsrumors.com/2026/07/jazz-to-sign-josh-okogie-to-two-year-deal.html",
    "nurkic": "https://www.hoopsrumors.com/2022/07/jusuf-nurkic-signs-four-year-deal-with-trail-blazers.html",
    "hayes": "https://www.hoopsrumors.com/2026/07/jazz-sign-jaxson-hayes-to-two-year-deal.html",
    "bamba": "https://www.hoopsrumors.com/2026/07/jazz-re-sign-mo-bamba-to-two-year-contract.html",
    "bradley": "https://www.hoopsrumors.com/2026/10/jazz-claim-tony-bradley-off-waivers.html",
    "mykhailiuk": "https://www.hoopsrumors.com/2024/08/jazz-sign-svi-mykhailiuk-to-four-year-deal.html",
    "filipowski": "https://www.hoopsrumors.com/2024/08/jazz-sign-kyle-filipowski-to-four-year-contract.html",
    "george": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "sensabaugh": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "collier": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "bailey": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "peterson": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Lauri Markkanen — 5-yr $238M renegotiation-and-extension signed Aug 2024 with UTA (starts 2024-25).
    *contract(
        "markkanen-2024-uta-ext",
        1628374,
        UTA,
        signed="2024-08-07",
        ctype="extension",
        via="cap_room",
        total=238_000_000,
        notes="Five-year renegotiation and extension starting 2024-25. No options.",
        seasons=veteran_years(2024, 5, S["markkanen"], final_option="none"),
    ),
    # 2. Jaren Jackson Jr. — 5-yr max extension signed July 2025 with MEM (starts 2025-26; 2029-30 player option; traded to UTA).
    *contract(
        "jackson-2025-mem-ext",
        1628991,
        MEM,
        signed="2025-07-06",
        ctype="extension",
        via="bird",
        total=240_000_000,
        notes="Five-year max extension starting 2025-26 with player option on year 5. Traded to UTA.",
        seasons=veteran_years(2025, 5, S["jjj"], final_option="player"),
    ),
    # 3. Josh Green — 3-yr $41M extension signed Oct 2023 with DAL (starts 2024-25; traded to UTA).
    *contract(
        "green-2023-dal-ext",
        1630182,
        DAL,
        signed="2023-10-23",
        ctype="extension",
        via="bird",
        total=41_000_000,
        notes="Three-year rookie scale extension starting 2024-25. Final season 2026-27.",
        seasons=veteran_years(2024, 3, S["green"], final_option="none"),
    ),
    # 4. Jusuf Nurkic — 4-yr $70M deal signed July 2022 with POR (starts 2022-23; final season 2025-26/2026-27; traded to UTA).
    *contract(
        "nurkic-2022-por",
        203994,
        POR,
        signed="2022-07-06",
        ctype="veteran",
        via="bird",
        total=70_000_000,
        notes="Four-year contract signed July 2022. Final season partially guaranteed. Traded to UTA.",
        seasons=veteran_years(2022, 5, S["nurkic"], final_option="none"),
    ),
    # 5. Josh Okogie — 2-yr $12M deal signed July 2026 with UTA (starts 2026-27).
    *contract(
        "okogie-2026-uta",
        1629006,
        UTA,
        signed="2026-07-08",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=12_000_000,
        notes="Two-year contract signed July 2026 with team option on year 2.",
        seasons=veteran_years(2026, 2, S["okogie"], final_option="team"),
    ),
    # 6. Jaxson Hayes — 2-yr $12M deal signed July 2026 with UTA (starts 2026-27).
    *contract(
        "hayes-2026-uta",
        1629637,
        UTA,
        signed="2026-07-10",
        ctype="veteran",
        via="cap_room",
        total=12_000_000,
        notes="Two-year contract signed July 2026 with team option on year 2.",
        seasons=veteran_years(2026, 2, S["hayes"], final_option="team"),
    ),
    # 7. Mo Bamba — 2-yr $6M deal signed July 2026 with UTA (starts 2026-27).
    *contract(
        "bamba-2026-uta",
        1628964,
        UTA,
        signed="2026-07-15",
        ctype="veteran",
        via="minimum",
        total=6_000_000,
        notes="Two-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["bamba"], final_option="unknown"),
    ),
    # 8. Tony Bradley — 1-yr minimum deal claimed Oct 2026 by UTA.
    *contract(
        "bradley-2026-uta",
        1628396,
        UTA,
        signed="2026-10-18",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum waiver claim October 2026.",
        seasons=veteran_years(2026, 1, S["bradley"], final_option="none"),
    ),
    # 9. Svi Mykhailiuk — 4-yr $15M deal signed Aug 2024 with UTA (starts 2024-25).
    *contract(
        "mykhailiuk-2024-uta",
        1629004,
        UTA,
        signed="2024-08-13",
        ctype="veteran",
        via="room_mle",
        total=15_050_000,
        notes="Four-year contract signed August 2024 with team option on year 4.",
        seasons=veteran_years(2024, 4, S["mykhailiuk"], final_option="team"),
    ),
    # 10. Kyle Filipowski — 4-yr $12M deal signed Aug 2024 with UTA (starts 2024-25).
    *contract(
        "filipowski-2024-uta",
        1642271,
        UTA,
        signed="2024-08-12",
        ctype="veteran",
        via="cap_room",
        total=12_000_000,
        notes="Four-year second-round contract starting 2024-25.",
        seasons=veteran_years(2024, 4, S["filipowski"], final_option="unknown"),
    ),
    # 11. Keyonte George — 2023 R1 P16 rookie scale.
    *rookie(
        "george-2023-uta",
        1641718,
        UTA,
        2023,
        S["george"],
        signed="2023-07-03",
        y3=("exercised", S["george"]),
        y4=("exercised", S["george"]),
        notes=ROOKIE_NOTE,
    ),
    # 12. Brice Sensabaugh — 2023 R1 P28 rookie scale.
    *rookie(
        "sensabaugh-2023-uta",
        1641729,
        UTA,
        2023,
        S["sensabaugh"],
        signed="2023-07-03",
        y3=("exercised", S["sensabaugh"]),
        y4=("exercised", S["sensabaugh"]),
        notes=ROOKIE_NOTE,
    ),
    # 13. Isaiah Collier — 2024 R1 P29 rookie scale.
    *rookie(
        "collier-2024-uta",
        1642268,
        UTA,
        2024,
        S["collier"],
        signed="2024-07-03",
        y3=("exercised", S["collier"]),
        notes=ROOKIE_NOTE,
    ),
    # 14. Ace Bailey — 2025 R1 P5 rookie scale.
    *rookie(
        "bailey-2025-uta",
        1642846,
        UTA,
        2025,
        S["bailey"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 15. Darryn Peterson — 2026 R1 P2 rookie scale.
    *rookie(
        "peterson-2026-uta",
        1643408,
        UTA,
        2026,
        S["peterson"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
]

if __name__ == "__main__":
    write("uta_2026-27.csv", ROWS)
