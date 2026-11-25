"""Philadelphia 76ers contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

PHI = 1610612755
BOS = 1610612738

S = {
    "embiid": "https://www.hoopsrumors.com/2024/09/joel-embiid-signs-three-year-extension-with-sixers.html",
    "brown": "https://www.hoopsrumors.com/2023/07/jaylen-brown-agrees-to-super-max-extension-with-celtics.html",
    "maxey": "https://www.hoopsrumors.com/2024/07/sixers-sign-tyrese-maxey-to-five-year-max-contract.html",
    "lebron": "https://www.hoopsrumors.com/2026/07/lebron-james-signs-two-year-deal-with-sixers.html",
    "wade": "https://www.hoopsrumors.com/2026/07/sixers-sign-dean-wade.html",
    "edgecombe": "https://www.hoopsrumors.com/2025/07/sixers-sign-first-round-pick-vj-edgecombe.html",
    "simons": "https://www.hoopsrumors.com/2026/07/sixers-sign-anfernee-simons.html",
    "barlow": "https://www.hoopsrumors.com/2026/02/sixers-convert-dominick-barlow-to-standard-contract.html",
    "philon": "https://www.hoopsrumors.com/2026/07/sixers-sign-first-round-pick-labaron-philon-jr.html",
    "hukporti": "https://www.hoopsrumors.com/2026/07/sixers-sign-ariel-hukporti.html",
    "kcp": "https://www.hoopsrumors.com/2026/08/sixers-sign-kentavious-caldwell-pope.html",
    "walker": "https://www.hoopsrumors.com/2026/02/sixers-convert-jabari-walker-to-standard-contract.html",
    "edwards": "https://www.hoopsrumors.com/2025/07/sixers-sign-justin-edwards-to-three-year-deal.html",
    "bona": "https://www.hoopsrumors.com/2024/07/sixers-sign-second-round-pick-adem-bona.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Joel Embiid — 3-yr supermax extension (2026-27 to 2028-29)
    # Total ~$192.9M starting at 35% of 2026-27 cap ($57,736,350)
    # -------------------------------------------------------------------------
    *contract(
        "embiid-2024-phi-ext",
        203954,
        PHI,
        signed="2024-09-20",
        ctype="extension",
        via="bird",
        total=192_900_000,
        notes="Three-year supermax extension starting 2026-27 with player option in 2028-29.",
        seasons=veteran_years(
            2026, 3, S["embiid"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Jaylen Brown — 5-yr supermax extension (2024-25 to 2028-29; signed with BOS, traded to PHI)
    # 35% of cap in 2024-25 with 8% annual raises. Traded to PHI July 2026.
    # -------------------------------------------------------------------------
    *contract(
        "brown-2023-bos-ext",
        1627759,
        BOS,
        signed="2023-07-26",
        ctype="extension",
        via="bird",
        notes="Five-year supermax extension starting 2024-25 at 35% of cap with 8% raises; no options. Traded to PHI July 2026.",
        seasons=veteran_years(2024, 5, S["brown"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Tyrese Maxey — 5-yr designated rookie max contract (2024-25 to 2028-29)
    # Total $203,852,560 (25% of 2024-25 cap with 8% raises)
    # -------------------------------------------------------------------------
    *contract(
        "maxey-2024-phi-fa",
        1630178,
        PHI,
        signed="2024-07-07",
        ctype="veteran",
        via="bird",
        total=203_852_560,
        notes="Five-year designated rookie max contract starting 2024-25 at 25% of cap with 8% raises; no options.",
        seasons=veteran_years(2024, 5, S["maxey"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Dean Wade — 4-yr contract (2026-27 to 2029-30)
    # Total $38.7M starting at $9M via MLE
    # -------------------------------------------------------------------------
    *contract(
        "wade-2026-phi-fa",
        1629731,
        PHI,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=38_700_000,
        notes="Four-year, $38.7M contract starting 2026-27 with starting salary of $9,000,000.",
        seasons=veteran_years(
            2026,
            4,
            S["wade"],
            final_option="none",
            salaries={
                2026: (9_000_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # VJ Edgecombe — 2025 Rd 1 Pick 3 Rookie Scale
    # 2026-27 guaranteed salary $11,663,880
    # -------------------------------------------------------------------------
    *rookie(
        "edgecombe-2025-phi-rookie",
        1642845,
        PHI,
        draft_year=2025,
        src=S["edgecombe"],
        signed="2025-07-03",
        notes="2025 round 1 pick 3 rookie scale.",
        y3=("exercised", S["edgecombe"]),
        y4=("pending", ""),
        salaries={
            2026: (11_663_880, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Anfernee Simons — 2-yr contract (2026-27 to 2027-28)
    # Total $12.3M with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "simons-2026-phi-fa",
        1629014,
        PHI,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=12_300_000,
        notes="Two-year, $12.3M contract starting 2026-27 with player option in 2027-28.",
        seasons=veteran_years(
            2026, 2, S["simons"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Dominick Barlow — 2-yr contract (2025-26 to 2026-27)
    # Total $6.8M with team option exercised for 2026-27 ($3.4M)
    # -------------------------------------------------------------------------
    *contract(
        "barlow-2026-phi-fa",
        1631230,
        PHI,
        signed="2026-02-05",
        ctype="veteran",
        via="minimum",
        total=6_800_000,
        notes="Two-year, $6.8M contract with 2026-27 team option exercised ($3,400,000).",
        seasons=veteran_years(
            2025,
            2,
            S["barlow"],
            final_option="team",
            final_decision="exercised",
            salaries={
                2026: (3_400_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Labaron Philon Jr. — 2026 Rd 1 Pick 22 Rookie Scale
    # -------------------------------------------------------------------------
    *rookie(
        "philon-2026-phi-rookie",
        1642889,
        PHI,
        draft_year=2026,
        src=S["philon"],
        signed="2026-07-03",
        notes="2026 round 1 pick 22 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Ariel Hukporti — 1-yr contract (2026-27)
    # Total $3.4M
    # -------------------------------------------------------------------------
    *contract(
        "hukporti-2026-phi-fa",
        1630574,
        PHI,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=3_400_000,
        notes="One-year, $3.4M contract for 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["hukporti"],
            final_option="none",
            salaries={
                2026: (3_400_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # LeBron James — 2-yr veteran minimum contract (2026-27 to 2027-28)
    # Player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "james-2026-phi-fa",
        2544,
        PHI,
        signed="2026-07-26",
        ctype="minimum",
        via="minimum",
        total=7_753_058,
        notes="Two-year veteran minimum contract for 10+ YOS starting 2026-27 ($3,876,529) with player option in 2027-28.",
        seasons=veteran_years(
            2026,
            2,
            S["lebron"],
            final_option="player",
            final_decision="pending",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Kentavious Caldwell-Pope — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "kcp-2026-phi-fa",
        203484,
        PHI,
        signed="2026-08-05",
        ctype="minimum",
        via="minimum",
        total=3_876_528,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,528).",
        seasons=veteran_years(
            2026,
            1,
            S["kcp"],
            final_option="none",
            salaries={
                2026: (3_876_528, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Jabari Walker — 2-yr contract (2025-26 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "walker-2026-phi-fa",
        1631133,
        PHI,
        signed="2026-02-05",
        ctype="minimum",
        via="minimum",
        total=5_100_000,
        notes="Two-year minimum contract starting 2025-26 through 2026-27.",
        seasons=veteran_years(2025, 2, S["walker"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Justin Edwards — 3-yr contract (2025-26 to 2027-28)
    # Total $7M with team option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "edwards-2025-phi-fa",
        1642348,
        PHI,
        signed="2025-07-04",
        ctype="minimum",
        via="minimum",
        total=7_000_000,
        notes="Three-year, $7M contract starting 2025-26 with team option in 2027-28.",
        seasons=veteran_years(2025, 3, S["edwards"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Adem Bona — 4-yr contract (2024-25 to 2027-28) via 2nd round pick exception
    # -------------------------------------------------------------------------
    *contract(
        "bona-2024-phi-rookie",
        1641737,
        PHI,
        signed="2024-07-06",
        ctype="minimum",
        via="minimum",
        total=7_890_000,
        notes="Four-year, $7.89M contract via second-round pick exception with team option in final year.",
        seasons=veteran_years(2024, 4, S["bona"], final_option="team", final_decision="pending"),
    ),
]

if __name__ == "__main__":
    write("phi_2026-27.csv", ROWS)
