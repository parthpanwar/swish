"""Cleveland Cavaliers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

CLE = 1610612739
DEN = 1610612743

S = {
    "mitchell": "https://www.hoopsrumors.com/2024/07/donovan-mitchell-signs-three-year-extension-with-cavaliers.html",
    "mobley": "https://www.hoopsrumors.com/2024/07/cavaliers-evan-mobley-agree-to-five-year-max-extension.html",
    "allen": "https://www.hoopsrumors.com/2024/08/jarrett-allen-signs-three-year-extension-with-cavaliers.html",
    "harden": "https://www.hoopsrumors.com/2026/08/cavaliers-sign-james-harden-to-three-year-contract.html",
    "watson": "https://www.hoopsrumors.com/2026/08/cavaliers-acquire-peyton-watson-via-sign-and-trade.html",
    "merrill": "https://www.hoopsrumors.com/2025/06/cavaliers-re-sign-sam-merrill-to-four-year-contract.html",
    "porter": "https://www.hoopsrumors.com/2024/02/cavaliers-convert-craig-porter-jr-to-standard-contract.html",
    "bryant": "https://www.hoopsrumors.com/2026/06/cavaliers-re-sign-thomas-bryant-to-one-year-contract.html",
    "hezonja": "https://www.hoopsrumors.com/2026/07/cavaliers-sign-mario-hezonja-to-one-year-deal.html",
    "diop": "https://www.hoopsrumors.com/2026/07/cavaliers-sign-khalifa-diop.html",
    "tomlin": "https://www.hoopsrumors.com/2026/07/cavaliers-sign-naeqwan-tomlin.html",
    "proctor": "https://www.hoopsrumors.com/2025/07/cavaliers-sign-tyrese-proctor.html",
    "thomas": "https://www.hoopsrumors.com/2026/07/cavaliers-sign-meleek-thomas.html",
    "tyson": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
}

ROWS = [
    # 1. Donovan Mitchell — 3-yr max extension signed July 2024 (starts 2025-26; 2027-28 player option).
    *contract(
        "mitchell-2024-cle-ext",
        1628378,
        CLE,
        signed="2024-07-07",
        ctype="extension",
        via="bird",
        total=150_300_000,
        notes="Three-year maximum extension starting 2025-26 with 2027-28 player option.",
        seasons=veteran_years(
            2025, 3, S["mitchell"], final_option="player", final_decision="pending"
        ),
    ),
    # 2. Evan Mobley — 5-yr max rookie extension signed July 2024 (starts 2025-26).
    *contract(
        "mobley-2024-cle-ext",
        1630596,
        CLE,
        signed="2024-07-20",
        ctype="extension",
        via="bird",
        total=224_000_000,
        notes="Five-year designated rookie max extension starting 2025-26.",
        seasons=veteran_years(2025, 5, S["mobley"], final_option="none"),
    ),
    # 3. Jarrett Allen — 3-yr $91M veteran extension signed Aug 2024 (starts 2026-27).
    # 2026-27: $28,000,000.
    *contract(
        "allen-2024-cle-ext",
        1628386,
        CLE,
        signed="2024-08-02",
        ctype="extension",
        via="bird",
        total=90_720_000,
        notes="Three-year veteran extension starting 2026-27.",
        seasons=veteran_years(
            2026, 3, S["allen"], final_option="none", salaries={2026: (28_000_000, "exact")}
        ),
    ),
    # 4. James Harden — 3-yr $97M contract signed Aug 2026 with CLE (2028-29 player option).
    *contract(
        "harden-2026-cle",
        201935,
        CLE,
        signed="2026-08-15",
        ctype="veteran",
        via="bird",
        total=97_000_000,
        notes="Three-year $97M contract signed Aug 2026 with 2028-29 player option.",
        seasons=veteran_years(
            2026, 3, S["harden"], final_option="player", final_decision="pending"
        ),
    ),
    # 5. Peyton Watson — 4-yr $88M sign-and-trade signed Aug 2026 with CLE (2029-30 player option).
    *contract(
        "watson-2026-cle",
        1631212,
        CLE,
        signed="2026-08-20",
        ctype="veteran",
        via="bird",
        total=88_000_000,
        notes="Four-year $88M sign-and-trade contract with 2029-30 player option.",
        seasons=veteran_years(
            2026, 4, S["watson"], final_option="player", final_decision="pending"
        ),
    ),
    # 6. Sam Merrill — 4-yr $38M contract signed June 2025 with CLE.
    *contract(
        "merrill-2025-cle",
        1630241,
        CLE,
        signed="2025-06-30",
        ctype="veteran",
        via="early_bird",
        total=38_000_000,
        notes="Four-year $38M contract signed June 2025.",
        seasons=veteran_years(2025, 4, S["merrill"], final_option="none"),
    ),
    # 7. Craig Porter Jr. — 4-yr contract signed Feb 2024 with CLE.
    *contract(
        "porter-2024-cle",
        1641854,
        CLE,
        signed="2024-02-14",
        ctype="minimum",
        via="minimum",
        notes="Four-year standard contract converted Feb 2024; 2026-27 team option.",
        seasons=veteran_years(
            2023, 4, S["porter"], final_option="team", final_decision="exercised"
        ),
    ),
    # 8. Thomas Bryant — 1-yr minimum deal signed July 2026.
    *contract(
        "bryant-2026-cle",
        1628418,
        CLE,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="One-year minimum deal signed July 2026.",
        seasons=veteran_years(2026, 1, S["bryant"], final_option="none"),
    ),
    # 9. Mario Hezonja — 1-yr minimum deal signed July 2026.
    *contract(
        "hezonja-2026-cle",
        1626209,
        CLE,
        signed="2026-07-31",
        ctype="minimum",
        via="minimum",
        notes="One-year minimum deal signed July 2026.",
        seasons=veteran_years(2026, 1, S["hezonja"], final_option="none"),
    ),
    # 10. Khalifa Diop — minimum contract signed July 2026.
    *contract(
        "diop-2026-cle",
        1631215,
        CLE,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["diop"], final_option="team", final_decision="pending"),
    ),
    # 11. Nae'Qwan Tomlin — minimum contract signed July 2026.
    *contract(
        "tomlin-2026-cle",
        1641772,
        CLE,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="Minimum contract signed July 2026.",
        seasons=veteran_years(2026, 2, S["tomlin"], final_option="team", final_decision="pending"),
    ),
    # 12. Tyrese Proctor — 2025 2nd round contract (pick 49).
    *contract(
        "proctor-2025-cle",
        1642878,
        CLE,
        signed="2025-07-06",
        ctype="minimum",
        via="minimum",
        notes="2025 Rd 2 Pick 49 minimum contract.",
        seasons=veteran_years(2025, 3, S["proctor"], final_option="team", final_decision="pending"),
    ),
    # 13. Meleek Thomas — 2026 2nd round contract (pick 34).
    *contract(
        "thomas-2026-cle",
        1643509,
        CLE,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        notes="2026 Rd 2 Pick 34 minimum contract.",
        seasons=veteran_years(2026, 3, S["thomas"], final_option="team", final_decision="pending"),
    ),
    # 14. Jaylon Tyson — 2024 Rd 1 Pick 20 rookie scale contract
    *rookie(
        "tyson-2024-cle-rookie",
        1642281,
        CLE,
        draft_year=2024,
        src=S["tyson"],
        signed="2024-07-05",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("cle_2026-27.csv", ROWS)
