"""Denver Nuggets contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

DEN, BKN = 1610612743, 1610612751
ROSTER = "Signing date from NBA's roster data (HOW_ACQUIRED)."

S = {
    "jokic": "https://www.hoopsrumors.com/2022/07/nikola-jokic-nuggets-agree-to-super-max-extension.html",
    "murray": "https://www.espn.com/nba/story/_/id/41164156/nuggets-jamal-murray-agrees-4-year-208-million-max-extension",
    "gordon": "https://www.nbcsports.com/nba/news/aaron-gordon-agrees-to-contract-extension-to-keep-him-in-denver-for-four-years-at-133-million",
    "johnson": "https://www.hoopsrumors.com/2023/06/cameron-johnson-to-sign-four-year-contract-with-nets.html",
    "braun": "https://www.nba.com/news/nuggets-christian-braun-extension-2025",
    "nnaji": "https://www.hoopsrumors.com/2023/10/zeke-nnaji-gets-four-year-32mm-extension-from-nuggets.html",
    "options_2627": "https://www.hoopsrumors.com/2025/10/nuggets-exercising-options-on-strawther-holmes.html",
    "options_2728": "https://www.yardbarker.com/nba/articles/recap_of_202728_rookie_scale_option_decisions/s1_14822_44511139",
    "derozan": "https://www.espn.com/nba/story/_/id/49684447",
    "bagley": "https://www.hoopsrumors.com/2026/07/nuggets-marvin-bagley-iii-agree-to-one-year-deal.html",
    "tjones": "https://www.hoopsrumors.com/2026/07/tyus-jones-to-re-sign-with-nuggets-on-one-year-deal.html",
    "brazile": "https://www.si.com/nba/nuggets/onsi/nuggets-finally-get-update-on-trevon-brazile-rookie-contract",
    "diallo": "https://www.hoopsrumors.com/2026/07/alpha-diallo-to-sign-one-year-deal-with-nuggets.html",
    "spencer_jones": "https://www.nba.com/news/spencer-jones-free-agency-2026",
}

ROWS = [
    *contract(
        "jokic-2022-den-ext",
        203999,
        DEN,
        signed="2022-07-08",
        ctype="extension",
        via="bird",
        notes="Five-year supermax extension starting 2023-24, worth 35% of that year's cap with 8% subsequent "
        "raises and a player option in 2027-28 (Shams Charania via Hoops Rumors). Official release July 8, 2022.",
        seasons=veteran_years(2023, 5, S["jokic"], final_option="player", final_decision="pending"),
    ),
    *contract(
        "murray-2024-den-ext",
        1627750,
        DEN,
        ctype="extension",
        total=208_000_000,
        recorded="2024-09-07",
        notes="Four-year, $208M max extension. Season salaries per ESPN's Bobby Marks (rounded); with his "
        "2024-25 salary the article totals 'five seasons and $244 million'. Options not reported. "
        "Official signing date not stated.",
        seasons=veteran_years(
            2025,
            4,
            S["murray"],
            salaries={
                2025: (46_400_000, "rounded"),
                2026: (50_100_000, "rounded"),
                2027: (53_800_000, "rounded"),
                2028: (57_500_000, "rounded"),
            },
        ),
    ),
    *contract(
        "gordon-2024-den-ext",
        203932,
        DEN,
        ctype="extension",
        total=103_000_000,
        recorded="2024-10-21",
        notes="Reported as 'four years, $133M', which counts his opted-in 2025-26 season ($22.8M) on the old "
        "deal. The new contract is three years, $103M, 2026-27 to 2028-29, with a final-season player "
        "option at $37.1M. A trade kicker was reported elsewhere but is not on the cited page.",
        seasons=veteran_years(
            2026,
            3,
            S["gordon"],
            final_option="player",
            final_decision="pending",
            salaries={2028: (37_100_000, "rounded")},
        ),
    ),
    *contract(
        "johnson-2023-bkn",
        1629661,
        BKN,
        signed="2023-07-06",
        ctype="veteran",
        total=108_000_000,
        notes="Four years with Brooklyn, 'up to $108MM with incentives' (base compensation bounds apply under CBA 15% incentive limit). "
        "Seasons 2023-24 to 2026-27 inferred from a four-year deal signed July 2023. "
        "Acquired by Denver by trade (NBA roster: 'Traded from BKN on 07/08/25'). Options not reported.",
        seasons=veteran_years(2023, 4, S["johnson"]),
    ),
    *contract(
        "braun-2025-den-ext",
        1631128,
        DEN,
        ctype="extension",
        total=125_000_000,
        recorded="2025-10-20",
        notes="Five-year, $125M rookie scale extension, agreed and confirmed 20-21 Oct 2025. Starts 2026-27, "
        "after his rookie deal (No. 21 pick in 2022) ended in 2025-26. Options not stated on the cited page.",
        seasons=veteran_years(2026, 5, S["braun"]),
    ),
    *contract(
        "nnaji-2023-den-ext",
        1630192,
        DEN,
        signed="2023-10-22",
        ctype="extension",
        total=32_000_000,
        notes="Four years, $32M, starting 2024-25, with a player option for the final season (Wojnarowski via "
        "Hoops Rumors; another Hoops Rumors piece said no options).",
        seasons=veteran_years(2024, 4, S["nnaji"], final_option="player", final_decision="pending"),
    ),
    *rookie(
        "strawther-2023-den-rookie",
        1631124,
        DEN,
        2023,
        S["options_2627"],
        y3=("exercised", ""),
        y4=("exercised", S["options_2627"]),
        salaries={2026: (4_826_931, "exact")},
        notes="No. 29 pick in 2023 (draft rights acquired from Indiana). 2025-26 option recorded as exercised "
        "because the 2026-27 fourth-year option was. Signing date not stated.",
    ),
    *rookie(
        "holmes-2024-den-rookie",
        1641747,
        DEN,
        2024,
        S["options_2627"],
        y3=("exercised", S["options_2627"]),
        y4=("declined", S["options_2728"]),
        salaries={2026: (3_372_120, "exact")},
        notes="No. 22 pick in 2024 (draft rights acquired from Phoenix). 2027-28 option ($5,547,137) declined. "
        "Signing date not stated.",
    ),
    *contract(
        "derozan-2026-den",
        201942,
        DEN,
        signed="2026-09-08",
        ctype="minimum",
        via="minimum",
        recorded="2026-08-21",
        notes="One year, $3.9M (reported as the veteran minimum). His previous team's waived salary is not "
        "modelled here. " + ROSTER,
        seasons=[
            {"season": "2026-27", "src": S["derozan"], "salary": 3_900_000, "precision": "rounded"}
        ],
    ),
    *contract(
        "bagley-2026-den",
        1628963,
        DEN,
        signed="2026-07-16",
        ctype="minimum",
        via="minimum",
        recorded="2026-07-01",
        notes="One-year veteran minimum deal per Shams Charania (ESPN) and Grant Afseth (Dallas Hoops Journal via Hoops Rumors) (8 years of service).",
        seasons=[{"season": "2026-27", "src": S["bagley"]}],
    ),
    *contract(
        "tjones-2026-den",
        1626145,
        DEN,
        signed="2026-07-15",
        ctype="minimum",
        via="minimum",
        recorded="2026-07-02",
        notes="One-year contract, reported by Shams Charania (ESPN via Hoops Rumors) as veteran's minimum for the cap-strapped Nuggets (10+ years of service).",
        seasons=[{"season": "2026-27", "src": S["tjones"]}],
    ),
    *contract(
        "brazile-2026-den",
        1642350,
        DEN,
        signed="2026-08-04",
        ctype="other",
        total=9_300_000,
        recorded="2026-07-13",
        notes="No. 35 pick in 2026. Four years, $9.3M with the first two seasons fully guaranteed (HoopsHype). "
        "Options not reported.",
        seasons=veteran_years(2026, 4, S["brazile"]),
    ),
    *contract(
        "diallo-2026-den",
        1643813,
        DEN,
        signed="2026-07-16",
        ctype="minimum",
        via="minimum",
        recorded="2026-07-12",
        notes="One-year rookie minimum deal per Shams Charania (ESPN via Hoops Rumors), guaranteed for $1,357,763 ($1.4M rounded).",
        seasons=[
            {
                "season": "2026-27",
                "src": S["diallo"],
                "salary": 1_357_763,
                "precision": "exact",
            }
        ],
    ),
    *contract(
        "sjones-2026-den",
        1642461,
        DEN,
        ctype="rfa_offer_sheet",
        total=12_000_000,
        recorded="2026-07-27",
        notes="Denver matched Oklahoma City's offer sheet, reported as fully guaranteed, two years, $12M. "
        "Signing date not stated.",
        seasons=veteran_years(2026, 2, S["spencer_jones"]),
    ),
]

if __name__ == "__main__":
    write("den_2026-27.csv", ROWS)
