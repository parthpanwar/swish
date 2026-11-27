"""Washington Wizards contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import ROOKIE_NOTE, contract, rookie, veteran_years, write

WAS = 1610612764
LAL = 1610612747
ATL = 1610612737
PHX = 1610612756
MIL = 1610612749
CHA = 1610612766

S = {
    "opt": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
    "t50": "https://www.hoopsrumors.com/2026/10/nbas-top-50-highest-paid-players-for-2026-27.html",
    "middleton_trade": "https://www.hoopsrumors.com/2026/07/sorting-out-the-six-team-trade-involving-stewart-aldama-others.html",
    "middleton_sign": "https://www.hoopsrumors.com/2026/07/wizards-to-sign-khris-middleton-trade-dangelo-russell-to-grizzlies.html",
    "davis": "https://www.hoopsrumors.com/2023/08/anthony-davis-signs-three-year-max-extension-with-lakers.html",
    "young": "https://www.hoopsrumors.com/2021/08/trae-young-to-sign-five-year-max-extension-with-hawks.html",
    "ayton": "https://www.hoopsrumors.com/2022/07/suns-match-pacers-max-offer-sheet-for-deandre-ayton.html",
    "middleton": "https://www.hoopsrumors.com/2023/07/bucks-khris-middleton-agree-to-three-year-deal.html",
    "gill": "https://www.hoopsrumors.com/2026/07/wizards-re-sign-anthony-gill-to-one-year-deal.html",
    "champagnie": "https://www.hoopsrumors.com/2025/03/wizards-convert-justin-champagnie-to-four-year-deal.html",
    "mann": "https://www.hoopsrumors.com/2024/07/hornets-sign-tre-mann-to-three-year-contract.html",
    "vukcevic": "https://www.hoopsrumors.com/2026/02/wizards-convert-tristan-vukcevic-to-three-year-deal.html",
    "coulibaly": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "sarr": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "carrington": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "george": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "johnson": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "riley": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "dybantsa": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Anthony Davis — 3-yr $186M extension signed Aug 2023 with LAL (starts 2025-26; 2027-28 player option; traded to WAS).
    *contract(
        "davis-2023-lal-ext",
        203076,
        LAL,
        signed="2023-08-04",
        ctype="extension",
        via="bird",
        total=186_000_000,
        notes="Three-year maximum veteran extension starting 2025-26 with 2027-28 player option. Traded to WAS.",
        seasons=veteran_years(2025, 3, S["davis"], final_option="player"),
    ),
    # 2. Trae Young — 5-yr max extension signed Aug 2021 with ATL (starts 2022-23; 2026-27 player option; traded to WAS).
    *contract(
        "young-2021-atl-ext",
        1629027,
        ATL,
        signed="2021-08-06",
        ctype="extension",
        via="bird",
        total=215_159_700,
        notes=(
            "Five-year designated rookie max extension starting 2022-23 with 2026-27 player option. Traded to WAS. "
            'Option declined: "Trae Young ($48,967,380): Opted out" (2026-27 player option decisions page).'
        ),
        seasons=[
            *veteran_years(2022, 4, S["young"], final_option="none"),
            {"season": "2026-27", "src": S["opt"], "option": "player", "decision": "declined"},
        ],
    ),
    # 2b. Trae Young — new Wizards contract after opting out (2026). Only the 2026-27 salary is
    # confirmed on a page read in full; term not confirmed.
    *contract(
        "young-2026-was",
        1629027,
        WAS,
        ctype="veteran",
        via="unknown",
        term_known=False,
        notes=(
            'New contract after declining his 2026-27 option. T50 lists "Trae Young, Wizards: $49,488,300". '
            "Length and later salaries not confirmed on a page read in full."
        ),
        seasons=[
            {"season": "2026-27", "src": S["t50"], "salary": 49_488_300, "precision": "exact"}
        ],
    ),
    # 3. Deandre Ayton — 4-yr $133M contract signed July 2022 with PHX (starts 2022-23; 2025-26/2026-27; traded to WAS).
    *contract(
        "ayton-2022-phx",
        1629028,
        PHX,
        signed="2022-07-18",
        ctype="veteran",
        via="bird",
        total=132_929_128,
        notes=(
            "Four-year maximum offer sheet matched July 2022 (2022-23 to 2025-26). Later bought out by POR. "
            "Four seasons per this note; the earlier five-season listing ran into 2026-27 by mistake."
        ),
        seasons=veteran_years(2022, 4, S["ayton"], final_option="none"),
    ),
    # 3b. Deandre Ayton — Lakers contract with a 2026-27 player option he exercised; traded to WAS.
    *contract(
        "ayton-2025-lal",
        1629028,
        LAL,
        ctype="veteran",
        via="unknown",
        term_known=False,
        notes=(
            'Player option exercised: "Deandre Ayton ($8,104,000): Opted in" (listed under the Lakers on '
            "the 2026-27 player option decisions page). Traded to WAS. Earlier season(s) not listed here."
        ),
        seasons=[
            {
                "season": "2026-27",
                "src": S["opt"],
                "salary": 8_104_000,
                "precision": "exact",
                "option": "player",
                "decision": "exercised",
            },
        ],
    ),
    # 4. Khris Middleton — 3-yr $102M contract signed July 2023 with MIL (starts 2023-24; 2025-26 player option; traded to WAS).
    *contract(
        "middleton-2023-mil",
        203114,
        MIL,
        signed="2023-07-06",
        ctype="veteran",
        via="bird",
        total=102_000_000,
        notes=(
            "Three-year contract signed July 2023 (2023-24 to 2025-26) with 2025-26 player option. Traded to WAS. "
            "Three seasons per this note; the earlier four-season listing ran into 2026-27 by mistake."
        ),
        seasons=veteran_years(2023, 3, S["middleton"], final_option="player"),
    ),
    # 4b. Khris Middleton — new three-year, $17.6MM contract via sign-and-trade, July 2026.
    *contract(
        "middleton-2026-was",
        203114,
        WAS,
        ctype="veteran",
        via="unknown",
        total=17_600_000,
        notes=(
            'Signing page: "a three-year contract worth $17.6MM with the Wizards"; "the second year will include '
            'a partial guarantee, with the third season non-guaranteed." Trade page: "give Middleton a starting '
            'salary of $5,591,122". Total is the reported rounded figure. Options not reported.'
        ),
        seasons=[
            {
                "season": "2026-27",
                "src": S["middleton_trade"],
                "salary": 5_591_122,
                "precision": "exact",
            },
            {"season": "2027-28", "src": S["middleton_sign"]},
            {"season": "2028-29", "src": S["middleton_sign"], "option": "unknown"},
        ],
    ),
    # 5. Anthony Gill — 1-yr minimum deal signed July 2026 with WAS.
    *contract(
        "gill-2026-was",
        1630264,
        WAS,
        signed="2026-07-15",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["gill"], final_option="none"),
    ),
    # 6. Justin Champagnie — 4-yr $10M deal signed March 2025 with WAS (starts 2024-25).
    *contract(
        "champagnie-2025-was",
        1630551,
        WAS,
        signed="2025-03-03",
        ctype="veteran",
        via="room_mle",
        total=10_000_000,
        notes="Four-year contract signed March 2025.",
        seasons=veteran_years(2024, 4, S["champagnie"], final_option="unknown"),
    ),
    # 7. Tre Mann — 3-yr deal signed July 2024 with CHA (starts 2024-25; traded to WAS).
    *contract(
        "mann-2024-cha",
        1630544,
        CHA,
        signed="2024-07-08",
        ctype="veteran",
        via="bird",
        total=24_000_000,
        notes="Three-year contract signed July 2024. Traded to WAS.",
        seasons=veteran_years(2024, 3, S["mann"], final_option="none"),
    ),
    # 8. Tristan Vukcevic — 3-yr $9M deal signed Feb 2026 with WAS (starts 2025-26).
    *contract(
        "vukcevic-2026-was",
        1641774,
        WAS,
        signed="2026-02-14",
        ctype="veteran",
        via="room_mle",
        total=9_000_000,
        notes="Three-year standard contract converted Feb 2026.",
        seasons=veteran_years(2025, 3, S["vukcevic"], final_option="unknown"),
    ),
    # 9. Bilal Coulibaly — 2023 R1 P7 rookie scale.
    *rookie(
        "coulibaly-2023-was",
        1641731,
        WAS,
        2023,
        S["coulibaly"],
        signed="2023-07-02",
        y3=("exercised", S["coulibaly"]),
        y4=("exercised", S["coulibaly"]),
        notes=ROOKIE_NOTE,
    ),
    # 10. Alex Sarr — 2024 R1 P2 rookie scale.
    *rookie(
        "sarr-2024-was",
        1642259,
        WAS,
        2024,
        S["sarr"],
        signed="2024-07-02",
        y3=("exercised", S["sarr"]),
        notes=ROOKIE_NOTE,
    ),
    # 11. Bub Carrington — 2024 R1 P14 rookie scale.
    *rookie(
        "carrington-2024-was",
        1642267,
        WAS,
        2024,
        S["carrington"],
        signed="2024-07-03",
        y3=("exercised", S["carrington"]),
        notes=ROOKIE_NOTE,
    ),
    # 12. Kyshawn George — 2024 R1 P24 rookie scale.
    *rookie(
        "george-2024-was",
        1642273,
        WAS,
        2024,
        S["george"],
        signed="2024-07-03",
        y3=("exercised", S["george"]),
        notes=ROOKIE_NOTE,
    ),
    # 13. Tre Johnson — 2025 R1 P6 rookie scale.
    *rookie(
        "johnson-2025-was",
        1642848,
        WAS,
        2025,
        S["johnson"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 14. Will Riley — 2025 R1 P21 rookie scale.
    *rookie(
        "riley-2025-was",
        1642860,
        WAS,
        2025,
        S["riley"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 15. AJ Dybantsa — 2026 R1 P1 rookie scale.
    *rookie(
        "dybantsa-2026-was",
        1643407,
        WAS,
        2026,
        S["dybantsa"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
]

if __name__ == "__main__":
    write("was_2026-27.csv", ROWS)
