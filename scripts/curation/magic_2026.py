"""Orlando Magic contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

ORL = 1610612753
MEM = 1610612763

S = {
    "black": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "bane": "https://www.hoopsrumors.com/2023/07/desmond-bane-signing-five-year-max-extension-with-grizzlies.html",
    "wagner": "https://www.hoopsrumors.com/2024/07/magics-franz-wagner-signing-five-year-max-extension.html",
    "bitadze": "https://www.hoopsrumors.com/2024/07/magic-to-re-sign-goga-bitadze-on-three-year-deal.html",
    "suggs": "https://www.hoopsrumors.com/2024/10/magic-to-sign-jalen-suggs-to-five-year-extension.html",
    "cain": "https://www.hoopsrumors.com/2026/06/magic-exercise-jamal-cains-team-option.html",
    "richardson": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "carter_jevon": "https://www.hoopsrumors.com/2026/07/jevon-carter-to-re-sign-with-magic.html",
    "isaac": "https://www.hoopsrumors.com/2026/07/magic-to-re-sign-jonathan-isaac.html",
    "vucevic": "https://www.hoopsrumors.com/2026/07/nikola-vucevic-signing-one-year-deal-with-magic.html",
    "penda": "https://www.hoopsrumors.com/2025/07/magic-sign-second-rounder-noah-penda.html",
    "banchero": "https://www.hoopsrumors.com/2025/07/magic-banchero-agree-on-five-year-max-extension.html",
    "da_silva": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "porter": "https://www.hoopsrumors.com/2026/11/magic-to-sign-kevin-porter-jr.html",
    "carter_wendell": "https://www.hoopsrumors.com/2024/10/wendell-carter-agrees-to-three-year-extension-with-magic.html",
}

ROWS = [
    # 1. Paolo Banchero — 5-yr designated rookie max extension signed July 2025 (starts 2026-27).
    *contract(
        "banchero-2025-orl-ext",
        1631094,
        ORL,
        signed="2025-07-07",
        ctype="extension",
        via="bird",
        total=239_000_000,
        notes="Five-year designated rookie max extension starting 2026-27. No option.",
        seasons=veteran_years(2026, 5, S["banchero"], final_option="none"),
    ),
    # 2. Desmond Bane — 5-yr max rookie extension signed July 2023 with MEM (starts 2024-25; traded to ORL June 2025).
    *contract(
        "bane-2023-mem-ext",
        1630217,
        MEM,
        signed="2023-07-08",
        ctype="extension",
        via="bird",
        total=197_230_450,
        notes="Five-year designated rookie max extension starting 2024-25. Traded to ORL June 2025.",
        seasons=veteran_years(2024, 5, S["bane"], final_option="none"),
    ),
    # 3. Franz Wagner — 5-yr max rookie extension signed July 2024 with ORL (starts 2025-26).
    *contract(
        "wagner-2024-orl-ext",
        1630532,
        ORL,
        signed="2024-07-06",
        ctype="extension",
        via="bird",
        total=224_000_000,
        notes="Five-year designated rookie max extension starting 2025-26. No option.",
        seasons=veteran_years(2025, 5, S["wagner"], final_option="none"),
    ),
    # 4. Jalen Suggs — 5-yr $150.5M rookie extension signed Oct 2024 with ORL (starts 2025-26).
    *contract(
        "suggs-2024-orl-ext",
        1630591,
        ORL,
        signed="2024-10-21",
        ctype="extension",
        via="bird",
        total=150_500_000,
        notes="Five-year rookie scale extension starting 2025-26. No option.",
        seasons=veteran_years(2025, 5, S["suggs"], final_option="none"),
    ),
    # 5. Wendell Carter Jr. — 3-yr $58.7M extension signed Oct 2024 with ORL (starts 2026-27).
    *contract(
        "carter-2024-orl-ext",
        1628976,
        ORL,
        signed="2024-10-07",
        ctype="extension",
        via="bird",
        total=58_700_000,
        notes="Three-year veteran extension starting 2026-27. No option.",
        seasons=veteran_years(
            2026,
            3,
            S["carter_wendell"],
            final_option="none",
            salaries={2026: (18_100_000, "rounded")},
        ),
    ),
    # 6. Goga Bitadze — 3-yr $25M contract signed July 2024 with ORL (starts 2024-25).
    *contract(
        "bitadze-2024-orl",
        1629048,
        ORL,
        signed="2024-07-06",
        ctype="veteran",
        via="early_bird",
        total=25_000_000,
        notes="Three-year $25M contract signed July 2024. Runs through 2026-27.",
        seasons=veteran_years(2024, 3, S["bitadze"], final_option="none"),
    ),
    # 7. Jonathan Isaac — 1-yr minimum-salary contract signed July 2026 with ORL.
    *contract(
        "isaac-2026-orl",
        1628371,
        ORL,
        signed="2026-07-06",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["isaac"], final_option="none"),
    ),
    # 8. Nikola Vučević — 1-yr $3.9M deal signed July 2026 with ORL.
    *contract(
        "vucevic-2026-orl",
        202696,
        ORL,
        signed="2026-07-06",
        ctype="veteran",
        via="minimum",
        notes="One-year veteran minimum contract signed July 2026 (cap hit $2,449,421, salary $3,876,529).",
        seasons=veteran_years(
            2026, 1, S["vucevic"], final_option="none", salaries={2026: (3_876_529, "exact")}
        ),
    ),
    # 9. Jevon Carter — 1-yr minimum contract signed July 2026 with ORL.
    *contract(
        "carter-2026-orl",
        1628975,
        ORL,
        signed="2026-07-06",
        ctype="veteran",
        via="minimum",
        notes="One-year minimum contract signed July 2026.",
        seasons=veteran_years(2026, 1, S["carter_jevon"], final_option="none"),
    ),
    # 10. Jamal Cain — 2-yr contract signed July 2025; 2026-27 team option exercised June 2026.
    *contract(
        "cain-2025-orl",
        1631288,
        ORL,
        signed="2025-07-10",
        ctype="veteran",
        via="minimum",
        notes="Two-year contract with 2026-27 team option exercised June 2026.",
        seasons=veteran_years(2025, 2, S["cain"], final_option="team", final_decision="exercised"),
    ),
    # 11. Noah Penda — 4-yr contract signed July 2025 with ORL using second-round pick exception.
    *contract(
        "penda-2025-orl",
        1642869,
        ORL,
        signed="2025-07-03",
        ctype="veteran",
        via="minimum",
        notes="Four-year contract signed July 2025; first two seasons guaranteed.",
        seasons=veteran_years(2025, 4, S["penda"], final_option="team", final_decision="pending"),
    ),
    # 12. Anthony Black — 2023 Round 1 Pick 6.
    *rookie(
        "black-2023-orl",
        1641710,
        ORL,
        2023,
        S["black"],
        signed="2023-07-08",
        y3=("exercised", S["black"]),
        y4=("exercised", S["black"]),
    ),
    # 13. Tristan da Silva — 2024 Round 1 Pick 18.
    *rookie(
        "dasilva-2024-orl",
        1641783,
        ORL,
        2024,
        S["da_silva"],
        signed="2024-07-06",
        y3=("exercised", S["da_silva"]),
    ),
    # 15. Kevin Porter Jr. — two-year minimum deal signed Nov 25, 2026; second year a team option.
    # Page: "His prorated salary as of Wednesday would be $2,431,769, with a $3,450,720 figure
    # for '27/28." and "The second year of the contract is a team option". Guarantees unclear.
    *contract(
        "porter-2026-orl",
        1629645,
        ORL,
        signed="2026-11-25",
        ctype="minimum",
        via="minimum",
        notes=(
            "Two-year veteran-minimum deal signed 2026-11-25. 2026-27 figure is the prorated salary as of "
            "that date, which counts in full on the cap (two-year deal, no league reimbursement). "
            "Guarantees not reported."
        ),
        seasons=[
            {"season": "2026-27", "src": S["porter"], "salary": 2_431_769, "precision": "exact"},
            {
                "season": "2027-28",
                "src": S["porter"],
                "salary": 3_450_720,
                "precision": "exact",
                "option": "team",
                "decision": "pending",
            },
        ],
    ),
    # 14. Jase Richardson — 2025 Round 1 Pick 25.
    *rookie(
        "richardson-2025-orl",
        1642859,
        ORL,
        2025,
        S["richardson"],
        signed="2025-07-03",
    ),
]

if __name__ == "__main__":
    write("orl_2026-27.csv", ROWS)
