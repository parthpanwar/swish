"""Charlotte Hornets contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import ROOKIE_NOTE, contract, rookie, veteran_years, write

CHA = 1610612766
SAC = 1610612758
PHX = 1610612756
MIN = 1610612750
BOS = 1610612738

S = {
    "cwhite": "https://www.hoopsrumors.com/2026/07/coby-white-signs-three-year-deal-with-hornets.html",
    "schroder": "https://www.hoopsrumors.com/2025/07/kings-sign-dennis-schroder-to-three-year-deal.html",
    "allen": "https://www.hoopsrumors.com/2024/04/grayson-allen-signs-four-year-extension-with-suns.html",
    "reid": "https://www.hoopsrumors.com/2023/06/timberwolves-re-sign-naz-reid-to-three-year-deal.html",
    "gwilliams": "https://www.hoopsrumors.com/2023/07/grant-williams-sign-and-trade-to-hornets.html",
    "oneale": "https://www.hoopsrumors.com/2024/07/royce-oneale-signs-four-year-deal-with-suns.html",
    "diabate": "https://www.hoopsrumors.com/2025/02/hornets-convert-moussa-diabate-to-three-year-deal.html",
    "kalkbrenner": "https://www.hoopsrumors.com/2025/07/hornets-sign-ryan-kalkbrenner-to-four-year-deal.html",
    "james": "https://www.hoopsrumors.com/2025/07/hornets-sign-second-round-pick-sion-james.html",
    "miller": "https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html",
    "salaun": "https://www.hoopsrumors.com/2024/07/rookie-scale-salaries-for-2024-nba-first-round-picks.html",
    "knueppel": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "mcneeley": "https://www.hoopsrumors.com/2025/07/rookie-scale-salaries-for-2025-nba-first-round-picks.html",
    "steinbach": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
    "anderson": "https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html",
}

ROWS = [
    # 1. Coby White — 3-yr $74M contract signed July 2026 with CHA (starts 2026-27).
    *contract(
        "white-2026-cha",
        1629632,
        CHA,
        signed="2026-07-06",
        ctype="veteran",
        via="bird",
        total=74_000_000,
        notes="Three-year contract signed July 2026. No options.",
        seasons=veteran_years(2026, 3, S["cwhite"], final_option="none"),
    ),
    # 2. Dennis Schröder — 3-yr $44.4M contract signed July 2025 with SAC (starts 2025-26; traded to CHA).
    *contract(
        "schroder-2025-sac",
        203471,
        SAC,
        signed="2025-07-07",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=44_400_000,
        notes="Three-year contract signed July 2025. Traded to CHA.",
        seasons=veteran_years(2025, 3, S["schroder"], final_option="none"),
    ),
    # 3. Grayson Allen — 4-yr $70M extension signed April 2024 with PHX (starts 2024-25; 2027-28 player option; traded to CHA).
    *contract(
        "allen-2024-phx-ext",
        1628960,
        PHX,
        signed="2024-04-15",
        ctype="extension",
        via="bird",
        total=70_000_000,
        notes="Four-year veteran extension starting 2024-25 with 2027-28 player option. Traded to CHA.",
        seasons=veteran_years(2024, 4, S["allen"], final_option="player"),
    ),
    # 4. Naz Reid — 3-yr $42M extension signed June 2023 with MIN (starts 2023-24; traded to CHA).
    *contract(
        "reid-2023-min-ext",
        1629675,
        MIN,
        signed="2023-06-25",
        ctype="extension",
        via="bird",
        total=42_000_000,
        notes="Three-year contract extension starting 2023-24. Traded to CHA.",
        seasons=veteran_years(2023, 4, S["reid"], final_option="none"),
    ),
    # 5. Grant Williams — 4-yr $53.3M sign-and-trade signed July 2023 with BOS/CHA (starts 2023-24).
    *contract(
        "williams-2023-bos",
        1629684,
        CHA,
        signed="2023-07-12",
        ctype="veteran",
        via="bird",
        total=53_341_500,
        notes="Four-year sign-and-trade contract starting 2023-24. Final season 2026-27.",
        seasons=veteran_years(2023, 4, S["gwilliams"], final_option="none"),
    ),
    # 6. Royce O'Neale — 4-yr $44M contract signed July 2024 with PHX (starts 2024-25; traded to CHA).
    *contract(
        "oneale-2024-phx",
        1626220,
        PHX,
        signed="2024-07-06",
        ctype="veteran",
        via="bird",
        total=44_000_000,
        notes="Four-year contract signed July 2024 with no options. Traded to CHA.",
        seasons=veteran_years(2024, 4, S["oneale"], final_option="none"),
    ),
    # 7. Moussa Diabaté — 3-yr contract conversion signed Feb 2025 with CHA (starts 2024-25).
    *contract(
        "diabate-2025-cha",
        1631217,
        CHA,
        signed="2025-02-08",
        ctype="veteran",
        via="room_mle",
        total=6_000_000,
        notes="Three-year standard contract converted Feb 2025. 2026-27 guaranteed.",
        seasons=veteran_years(2024, 3, S["diabate"], final_option="none"),
    ),
    # 8. Ryan Kalkbrenner — 4-yr $9.97M deal signed July 2025 with CHA (starts 2025-26).
    *contract(
        "kalkbrenner-2025-cha",
        1641750,
        CHA,
        signed="2025-07-08",
        ctype="minimum",
        via="minimum",
        total=9_970_000,
        notes="Four-year second-round pick contract starting 2025-26 with team option on year 4.",
        seasons=veteran_years(2025, 4, S["kalkbrenner"], final_option="team"),
    ),
    # 9. Sion James — 3-yr minimum deal signed July 2025 with CHA (starts 2025-26).
    *contract(
        "james-2025-cha",
        1642883,
        CHA,
        signed="2025-07-08",
        ctype="minimum",
        via="minimum",
        total=5_400_000,
        notes="Three-year second-round contract starting 2025-26.",
        seasons=veteran_years(2025, 3, S["james"], final_option="unknown"),
    ),
    # 10. Brandon Miller — 2023 R1 P2 rookie scale.
    *rookie(
        "miller-2023-cha",
        1641706,
        CHA,
        2023,
        S["miller"],
        signed="2023-07-02",
        y3=("exercised", S["miller"]),
        y4=("exercised", S["miller"]),
        notes=ROOKIE_NOTE,
    ),
    # 11. Tidjane Salaün — 2024 R1 P6 rookie scale.
    *rookie(
        "salaun-2024-cha",
        1642275,
        CHA,
        2024,
        S["salaun"],
        signed="2024-07-03",
        y3=("exercised", S["salaun"]),
        notes=ROOKIE_NOTE,
    ),
    # 12. Kon Knueppel — 2025 R1 P4 rookie scale.
    *rookie(
        "knueppel-2025-cha",
        1642851,
        CHA,
        2025,
        S["knueppel"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 13. Liam McNeeley — 2025 R1 P29 rookie scale.
    *rookie(
        "mcneeley-2025-cha",
        1642862,
        CHA,
        2025,
        S["mcneeley"],
        signed="2025-07-03",
        notes=ROOKIE_NOTE,
    ),
    # 14. Hannes Steinbach — 2026 R1 P14 rookie scale.
    *rookie(
        "steinbach-2026-cha",
        1643419,
        CHA,
        2026,
        S["steinbach"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
    # 15. Christian Anderson — 2026 R1 P18 rookie scale.
    *rookie(
        "anderson-2026-cha",
        1643515,
        CHA,
        2026,
        S["anderson"],
        signed="2026-07-05",
        notes=ROOKIE_NOTE,
    ),
]

if __name__ == "__main__":
    write("cha_2026-27.csv", ROWS)
