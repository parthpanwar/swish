"""Boston Celtics contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

BOS = 1610612738
PHI = 1610612755

S = {
    "tatum": "https://www.hoopsrumors.com/2024/07/celtics-jayson-tatum-agree-to-super-max-extension.html",
    "white": "https://www.hoopsrumors.com/2024/07/derrick-white-to-get-four-year-max-extension-from-celtics.html",
    "george": "https://www.hoopsrumors.com/2024/07/paul-george-signs-max-contract-with-sixers.html",
    "pritchard": "https://www.hoopsrumors.com/2023/10/celtics-payton-pritchard-agree-to-four-year-extension.html",
    "hauser": "https://www.hoopsrumors.com/2024/07/sam-hauser-agrees-to-four-year-extension-with-celtics.html",
    "robinson": "https://www.hoopsrumors.com/2026/07/celtics-mitchell-robinson-agree-to-three-year-deal.html",
    "queta": "https://www.hoopsrumors.com/2026/07/celtics-neemias-queta-agree-to-four-year-extension.html",
    "walsh": "https://www.hoopsrumors.com/2023/07/celtics-jordan-walsh-agree-to-four-year-deal.html",
    "scheierman_gonzalez": "https://www.hoopsrumors.com/2026/10/celtics-exercise-options-on-scheierman-gonzalez.html",
    "cenac": "https://www.hoopsrumors.com/2026/07/celtics-sign-first-round-pick-chris-cenac-jr.html",
    "conley": "https://www.hoopsrumors.com/2026/07/celtics-to-sign-mike-conley.html",
    "garza": "https://www.hoopsrumors.com/2025/06/celtics-to-sign-luka-garza-to-two-year-deal.html",
    "harper": "https://www.hoopsrumors.com/2026/07/celtics-to-re-sign-ron-harper-jr-on-three-year-contract.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Baylor Scheierman — 2024 Rd 1 Pick 30
    # -------------------------------------------------------------------------
    *rookie(
        "scheierman-2024-bos-rookie",
        1631248,
        BOS,
        draft_year=2024,
        src=S["scheierman_gonzalez"],
        signed="2024-07-06",
        notes="2024 round 1 pick 30. Third-year ($2,744,040) and fourth-year ($4,952,992) options exercised.",
        y3=("exercised", S["scheierman_gonzalez"]),
        y4=("exercised", S["scheierman_gonzalez"]),
        salaries={
            2026: (2_744_040, "exact"),
            2027: (4_952_992, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Hugo González — 2025 Rd 1 Pick 28
    # -------------------------------------------------------------------------
    *rookie(
        "gonzalez-2025-bos-rookie",
        1642864,
        BOS,
        draft_year=2025,
        src=S["scheierman_gonzalez"],
        signed="2025-07-03",
        notes="2025 round 1 pick 28. Third-year option ($3,061,680) exercised in October 2026.",
        y3=("exercised", S["scheierman_gonzalez"]),
        y4=("pending", ""),
        salaries={
            2027: (3_061_680, "exact"),
        },
    ),
    # -------------------------------------------------------------------------
    # Chris Cenac Jr. — 2026 Rd 1 Pick 27
    # -------------------------------------------------------------------------
    *rookie(
        "cenac-2026-bos-rookie",
        1643416,
        BOS,
        draft_year=2026,
        src=S["cenac"],
        signed="2026-07-03",
        notes="2026 round 1 pick 27 rookie scale.",
        y3=("pending", ""),
        y4=("pending", ""),
    ),
    # -------------------------------------------------------------------------
    # Jayson Tatum — 5-yr supermax extension (2025-26 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "tatum-2024-bos-ext",
        1628369,
        BOS,
        signed="2024-07-06",
        ctype="extension",
        via="bird",
        notes="Five-year supermax extension starting 2025-26, worth 35% of cap with 8% raises and a player option in final year.",
        seasons=veteran_years(2025, 5, S["tatum"], final_option="player", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Derrick White — 4-yr max extension (2025-26 to 2028-29)
    # -------------------------------------------------------------------------
    *contract(
        "white-2024-bos-ext",
        1628401,
        BOS,
        signed="2024-07-06",
        ctype="extension",
        via="bird",
        total=125_900_000,
        notes="Four-year max extension starting 2025-26 with player option in 2028-29. Breakdown per Yossi Gozlan.",
        seasons=veteran_years(
            2025,
            4,
            S["white"],
            final_option="player",
            final_decision="pending",
            salaries={
                2025: (28_100_000, "rounded"),
                2026: (30_300_000, "rounded"),
                2027: (32_600_000, "rounded"),
                2028: (34_800_000, "rounded"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Paul George — 4-yr max contract signed with PHI (2024-25 to 2027-28; traded to BOS)
    # -------------------------------------------------------------------------
    *contract(
        "george-2024-phi-fa",
        202331,
        PHI,
        signed="2024-07-06",
        ctype="veteran",
        via="cap_room",
        total=211_584_940,
        notes="Four-year max contract signed with PHI July 2024; traded to BOS July 2026. Player option in 2027-28.",
        seasons=veteran_years(
            2024,
            4,
            S["george"],
            final_option="player",
            final_decision="pending",
            salaries={
                2024: (49_205_800, "exact"),
                2025: (51_666_090, "exact"),
                2026: (54_126_380, "exact"),
                2027: (56_586_670, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Payton Pritchard — 4-yr rookie extension (2024-25 to 2027-28)
    # -------------------------------------------------------------------------
    *contract(
        "pritchard-2023-bos-ext",
        1630202,
        BOS,
        signed="2023-10-10",
        ctype="extension",
        via="bird",
        total=30_000_000,
        notes="Four-year, $30M fully guaranteed rookie extension through 2027-28. No options.",
        seasons=veteran_years(2024, 4, S["pritchard"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Sam Hauser — 4-yr extension (2025-26 to 2028-29)
    # -------------------------------------------------------------------------
    *contract(
        "hauser-2024-bos-ext",
        1630573,
        BOS,
        signed="2024-07-23",
        ctype="extension",
        via="bird",
        total=45_000_000,
        notes="Four-year, $45M extension through 2028-29. Fully guaranteed, no options.",
        seasons=veteran_years(2025, 4, S["hauser"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Mitchell Robinson — 3-yr non-taxpayer MLE contract (2026-27 to 2028-29)
    # -------------------------------------------------------------------------
    *contract(
        "robinson-2026-bos-fa",
        1629011,
        BOS,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=47_400_000,
        notes="Three-year, $47.4M non-taxpayer MLE deal with player option in year three.",
        seasons=veteran_years(
            2026, 3, S["robinson"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Neemias Queta — 3-yr contract (2024-25 to 2026-27, 2026-27 option exercised)
    # -------------------------------------------------------------------------
    *contract(
        "queta-2024-bos-fa",
        1629674,
        BOS,
        signed="2024-07-06",
        ctype="veteran",
        via="non_bird",
        total=7_182_184,
        notes="Three-year contract signed July 2024; team option ($2,670,000) for 2026-27 exercised.",
        seasons=veteran_years(
            2024,
            3,
            S["queta"],
            final_option="team",
            final_decision="exercised",
            salaries={
                2024: (2_162_606, "exact"),
                2025: (2_349_578, "exact"),
                2026: (2_670_000, "rounded"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Jordan Walsh — 4-yr contract (2023-24 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "walsh-2023-bos-rookie",
        1641775,
        BOS,
        signed="2023-07-06",
        ctype="minimum",
        via="minimum",
        total=7_639_302,
        notes="Four-year, $7,639,302 minimum-scale contract signed July 2023 with team option in 2026-27.",
        seasons=veteran_years(
            2023,
            4,
            S["walsh"],
            final_option="team",
            final_decision="pending",
            salaries={
                2023: (1_119_563, "exact"),
                2024: (1_891_857, "exact"),
                2025: (2_221_677, "exact"),
                2026: (2_406_205, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Mike Conley — 1-yr veteran minimum (2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "conley-2026-bos-fa",
        201144,
        BOS,
        signed="2026-07-06",
        ctype="minimum",
        via="minimum",
        total=3_876_529,
        notes="One-year veteran minimum contract for 10+ YOS in 2026-27 ($3,876,529).",
        seasons=veteran_years(
            2026,
            1,
            S["conley"],
            final_option="none",
            salaries={
                2026: (3_876_529, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Luka Garza — 2-yr minimum contract (2025-26 to 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "garza-2025-bos-fa",
        1630568,
        BOS,
        signed="2025-07-07",
        ctype="minimum",
        via="minimum",
        total=5_300_000,
        notes="Two-year minimum contract signed July 2025, fully guaranteed.",
        seasons=veteran_years(2025, 2, S["garza"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Ron Harper Jr. — 4-yr contract (2026-27 to 2029-30)
    # -------------------------------------------------------------------------
    *contract(
        "harper-2026-bos-fa",
        1631199,
        BOS,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=13_700_000,
        notes="Four-year, $13.7M contract with team option in the final season (2029-30).",
        seasons=veteran_years(2026, 4, S["harper"], final_option="team", final_decision="pending"),
    ),
]

if __name__ == "__main__":
    write("bos_2026-27.csv", ROWS)
