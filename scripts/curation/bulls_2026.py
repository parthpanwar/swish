"""Chicago Bulls contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

CHI = 1610612741
BKN = 1610612751
CLE = 1610612739
PHI = 1610612755
SAS = 1610612759
MIN = 1610612750

S = {
    "pwilliams": "https://www.hoopsrumors.com/2024/06/bulls-to-re-sign-patrick-williams-to-five-year-deal.html",
    "giddey": "https://www.hoopsrumors.com/2025/09/bulls-josh-giddey-agree-to-four-year-extension.html",
    "claxton": "https://www.hoopsrumors.com/2024/06/nic-claxton-nets-agree-to-four-year-deal.html",
    "powell": "https://www.hoopsrumors.com/2026/07/bulls-sign-norman-powell-to-two-year-contract.html",
    "okoro": "https://www.hoopsrumors.com/2024/09/cavaliers-re-sign-isaac-okoro-to-three-year-contract.html",
    "jsmith": "https://www.hoopsrumors.com/2024/07/bulls-sign-jalen-smith-to-three-year-contract.html",
    "tjones": "https://www.hoopsrumors.com/2025/07/bulls-sign-tre-jones-to-three-year-contract.html",
    "zcollins": "https://www.hoopsrumors.com/2026/06/bulls-sign-zach-collins-to-two-year-extension.html",
    "hield": "https://www.hoopsrumors.com/2024/07/warriors-acquire-buddy-hield-via-sign-and-trade.html",
    "lmiller": "https://www.hoopsrumors.com/2023/07/timberwolves-sign-second-round-pick-leonard-miller.html",
    "buzelis": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "essengue": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "wilson": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "swain": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Patrick Williams — 5-yr $90M deal signed June 2024 with CHI (2028-29 player option).
    *contract(
        "williams-2024-chi",
        1630172,
        CHI,
        signed="2024-06-30",
        ctype="veteran",
        via="bird",
        total=90_000_000,
        notes="Five-year $90M deal signed June 2024 with 2028-29 player option.",
        seasons=veteran_years(
            2024, 5, S["pwilliams"], final_option="player", final_decision="pending"
        ),
    ),
    # 2. Josh Giddey — 4-yr $100M flat extension signed Sept 2025 (starts 2025-26).
    *contract(
        "giddey-2025-chi-ext",
        1630581,
        CHI,
        signed="2025-09-15",
        ctype="extension",
        via="bird",
        total=100_000_000,
        notes="Four-year $100M fully guaranteed contract starting 2025-26.",
        seasons=veteran_years(
            2025, 4, S["giddey"], final_option="none", salaries={2026: (25_000_000, "exact")}
        ),
    ),
    # 3. Nic Claxton — 4-yr $100M deal signed June 2024 with BKN (traded to CHI July 2026).
    *contract(
        "claxton-2024-bkn",
        1629651,
        BKN,
        signed="2024-06-26",
        ctype="veteran",
        via="bird",
        total=100_000_000,
        notes="Four-year $100M deal signed June 2024 with BKN. Traded to CHI July 2026.",
        seasons=veteran_years(2024, 4, S["claxton"], final_option="none"),
    ),
    # 4. Norman Powell — 2-yr $45M deal signed July 2026 with CHI (2027-28 team option).
    *contract(
        "powell-2026-chi",
        1626181,
        CHI,
        signed="2026-07-10",
        ctype="veteran",
        via="cap_room",
        total=45_000_000,
        notes="Two-year $45M deal signed July 2026 with 2027-28 team option.",
        seasons=veteran_years(2026, 2, S["powell"], final_option="team", final_decision="pending"),
    ),
    # 5. Isaac Okoro — 3-yr $33M deal signed Sept 2024 with CLE (traded to CHI July 2025).
    *contract(
        "okoro-2024-cle",
        1630171,
        CLE,
        signed="2024-09-14",
        ctype="veteran",
        via="bird",
        total=33_000_000,
        notes="Three-year $33M contract signed Sept 2024 with CLE. Traded to CHI July 2025.",
        seasons=veteran_years(2024, 3, S["okoro"], final_option="none"),
    ),
    # 6. Jalen Smith — 3-yr $27M deal signed July 2024 with CHI.
    *contract(
        "smith-2024-chi",
        1630188,
        CHI,
        signed="2024-07-08",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=27_000_000,
        notes="Three-year $27M deal signed July 2024.",
        seasons=veteran_years(2024, 3, S["jsmith"], final_option="none"),
    ),
    # 7. Tre Jones — 3-yr $24M deal signed July 2025 with CHI (2027-28 team option).
    *contract(
        "jones-2025-chi",
        1630200,
        CHI,
        signed="2025-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=24_000_000,
        notes="Three-year $24M deal signed July 2025 ($8M/yr), 2027-28 team option.",
        seasons=veteran_years(
            2025,
            3,
            S["tjones"],
            final_option="team",
            final_decision="pending",
            salaries={2026: (8_000_000, "exact")},
        ),
    ),
    # 8. Zach Collins — 2-yr $17M extension signed June 2026 with CHI (starts 2026-27; 2027-28 team option).
    *contract(
        "collins-2026-chi-ext",
        1628380,
        CHI,
        signed="2026-06-28",
        ctype="extension",
        via="bird",
        total=17_000_000,
        notes="Two-year $17M extension starting 2026-27 with 2027-28 team option.",
        seasons=veteran_years(
            2026, 2, S["zcollins"], final_option="team", final_decision="pending"
        ),
    ),
    # 9. Buddy Hield — 4-yr $37.8M deal signed July 2024 with PHI/GSW (traded to CHI Sept 2026).
    *contract(
        "hield-2024-phi",
        1627741,
        PHI,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=37_800_000,
        notes="Four-year $37.8M sign-and-trade deal signed July 2024.",
        seasons=veteran_years(2024, 4, S["hield"], final_option="player", final_decision="pending"),
    ),
    # 10. Leonard Miller — 4-yr $8.32M contract signed July 2023 with MIN (traded to CHI Feb 2026).
    *contract(
        "miller-2023-min",
        1631159,
        MIN,
        signed="2023-07-09",
        ctype="veteran",
        via="minimum",
        total=8_320_000,
        notes="Four-year $8.32M deal (pick 33); fourth-year team option exercised for 2026-27.",
        seasons=veteran_years(
            2023, 4, S["lmiller"], final_option="team", final_decision="exercised"
        ),
    ),
    # 11. Matas Buzelis — 2024 Rd 1 Pick 11 rookie scale contract
    *rookie(
        "buzelis-2024-chi-rookie",
        1641824,
        CHI,
        draft_year=2024,
        src=S["buzelis"],
        signed="2024-07-03",
        y3=("exercised", ""),
        y4=("pending", ""),
    ),
    # 12. Noa Essengue — 2025 Rd 1 Pick 12 rookie scale contract
    *rookie(
        "essengue-2025-chi-rookie",
        1642855,
        CHI,
        draft_year=2025,
        src=S["essengue"],
        signed="2025-07-06",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 13. Caleb Wilson — 2026 Rd 1 Pick 4 rookie scale contract
    *rookie(
        "wilson-2026-chi-rookie",
        1643410,
        CHI,
        draft_year=2026,
        src=S["wilson"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # 14. Dailyn Swain — 2026 Rd 1 Pick 15 rookie scale contract
    *rookie(
        "swain-2026-chi-rookie",
        1643517,
        CHI,
        draft_year=2026,
        src=S["swain"],
        signed="2026-07-03",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
]

if __name__ == "__main__":
    write("chi_2026-27.csv", ROWS)
