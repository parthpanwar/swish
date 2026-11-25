"""Minnesota Timberwolves contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, rookie, veteran_years, write

MIN, CHA, NYK, UTA = 1610612750, 1610612766, 1610612752, 1610612762
ROSTER = "Signing date from NBA's roster data (HOW_ACQUIRED)."

S = {
    "edwards": "https://hoopsrumors.com/2023/07/timberwolves-anthony-edwards-agree-to-five-year-max-extension.html",
    "gobert": "https://www.espn.com/nba/story/_/id/41951686/rudy-gobert-minnesota-timberwolves-agree-3-year-contract-extension",
    "mcdaniels": "https://www.hoopsrumors.com/2023/10/wolves-jaden-mcdaniels-agree-to-five-year-extension.html",
    "ball_trade": "https://www.nba.com/news/lamelo-ball-trade-timberwolves-2026",
    "ball_ext": "https://www.hoopsrumors.com/2023/07/hornets-lamelo-ball-finalizing-five-year-max-extension.html",
    "kuminga": "https://www.espn.com/nba/story/_/id/49736014",
    "dosunmu": "https://www.nba.com/news/reports-ayo-dosunmu-to-re-sign-with-timberwolves",
    "divincenzo": "https://www.si.com/nba/knicks/news/new-york-knicks-donte-divincenzo-contract-incentives-sixth-man-immanuel-quickley",
    "lyles": "https://www.hoopsrumors.com/2026/07/timberwolves-trey-lyles-agree-to-one-year-deal.html",
    "hyland": "https://kstp.com/?p=3966214",
    "clark": "https://www.hoopsrumors.com/2026/06/wolves-jaylen-clark-agree-to-three-year-deal.html",
    "evans": "https://clutchpoints.com/nba/minnesota-timberwolves/timberwolves-news-minnesota-rewards-ex-duke-star-contract-2nd-round-pick",
    "options_2728": "https://www.yardbarker.com/nba/articles/recap_of_202728_rookie_scale_option_decisions/s1_14822_44511139",
    "shannon_2627": "https://www.hoopsrumors.com/2025/10/wolves-exercise-2026-27-options-on-rob-dillingham-terrence-shannon-jr.html",
}

ROWS = [
    *contract(
        "edwards-2023-min-ext",
        1630162,
        MIN,
        signed="2023-07-08",
        ctype="extension",
        via="bird",
        notes="Five-year designated rookie max extension, 'a straight five-year contract with no player or team "
        "option'. Starts 2024-25 (he played 2023-24 on his rookie deal). Worth 30% of the 2024-25 cap with 8% annual "
        "raises after earning All-NBA honors in 2023-24 (range 25-30% Rose Rule).",
        seasons=veteran_years(2024, 5, S["edwards"], final_option="none"),
    ),
    *contract(
        "gobert-2024-min-ext",
        203497,
        MIN,
        ctype="extension",
        total=110_000_000,
        recorded="2024-10-22",
        notes="Three years, $110M; declined his 2025-26 player option to sign it, so it covers 2025-26 to 2027-28. "
        "Includes a trade kicker (amount not reported). Official signing date not stated.",
        seasons=veteran_years(
            2025, 3, S["gobert"], final_option="player", final_decision="pending"
        ),
    ),
    *contract(
        "mcdaniels-2023-min-ext",
        1630183,
        MIN,
        signed="2023-10-23",
        ctype="extension",
        total=131_000_000,
        notes="Five-year rookie scale extension starting 2024-25. $131M base plus $5M in incentives "
        "'currently considered unlikely' (headlines said $136M). Options not reported.",
        seasons=veteran_years(2024, 5, S["mcdaniels"]),
    ),
    *contract(
        "ball-2023-cha-ext",
        1630163,
        CHA,
        signed="2023-07-06",
        ctype="extension",
        total=203_900_000,
        notes="Five-year designated rookie extension with Charlotte starting 2024-25; NBA.com: 'three years left' "
        "on a 'five-year, $203.9 million' deal at the June 2026 trade to Minnesota. Options not reported.",
        seasons=veteran_years(2024, 5, S["ball_trade"]),
    ),
    *contract(
        "kuminga-2026-min",
        1630228,
        MIN,
        signed="2026-09-03",
        ctype="veteran",
        total=12_400_000,
        recorded="2026-08-26",
        notes="Two years, $12.4M with a player option on the second season (ESPN; some outlets said $13M). "
        "Reportedly the taxpayer mid-level, but not confirmed as the signing mechanism. " + ROSTER,
        seasons=veteran_years(
            2026, 2, S["kuminga"], final_option="player", final_decision="pending"
        ),
    ),
    *contract(
        "dosunmu-2026-min",
        1630245,
        MIN,
        signed="2026-07-10",
        ctype="veteran",
        total=112_000_000,
        notes="Five years, $112M; 'the fifth year of the deal is a player option, per reports'. Team did not "
        "release terms. Another NBA.com piece described it as four more seasons; five is used here.",
        seasons=veteran_years(
            2026, 5, S["dosunmu"], final_option="player", final_decision="pending"
        ),
    ),
    *contract(
        "divincenzo-2023-nyk",
        1628978,
        NYK,
        ctype="veteran",
        total=47_000_000,
        recorded="2023-07-09",
        notes="Four years: $47M guaranteed plus $750K a season in unlikely bonuses ($50M headline). "
        "Season salaries per Fred Katz (rounded). Acquired by Minnesota by trade. Signing date not stated.",
        seasons=veteran_years(
            2023,
            4,
            S["divincenzo"],
            salaries={
                2023: (10_900_000, "rounded"),
                2024: (11_400_000, "rounded"),
                2025: (12_000_000, "rounded"),
                2026: (12_500_000, "rounded"),
            },
        ),
    ),
    *contract(
        "lyles-2026-min",
        1626168,
        MIN,
        signed="2026-07-10",
        ctype="minimum",
        via="minimum",
        notes="One-year veteran minimum for 2026-27 per Darren Wolfson (KSTP) and Hoops Rumors. "
        "Signed 10 July 2026 (10 years of service).",
        seasons=[{"season": "2026-27", "src": S["lyles"], "option": "none"}],
    ),
    *contract(
        "hyland-2026-min",
        1630538,
        MIN,
        ctype="minimum",
        via="minimum",
        notes="One-year veteran minimum for 2026-27 per KSTP source report. Exact minimum depends on years of "
        "service (5 years of service in 2026-27). Signing date not stated.",
        seasons=[{"season": "2026-27", "src": S["hyland"]}],
    ),
    *contract(
        "clark-2026-min",
        1641740,
        MIN,
        signed="2026-07-10",
        ctype="veteran",
        via="bird",
        total=10_000_000,
        recorded="2026-06-26",
        notes="Three-year, $10M contract per Chris Hine of The Star Tribune and Hoops Rumors. "
        "Options not reported.",
        seasons=veteran_years(2026, 3, S["clark"]),
    ),
    *contract(
        "evans-2026-min",
        1642912,
        MIN,
        ctype="other",
        total=9_300_000,
        recorded="2026-07-12",
        notes="No. 33 pick in 2026. Four years, $9.3M with three fully guaranteed years and a fourth-year "
        "team option (HoopsHype via ClutchPoints).",
        seasons=veteran_years(2026, 4, S["evans"], final_option="team", final_decision="pending"),
    ),
    *rookie(
        "shannon-2024-min-rookie",
        1630545,
        MIN,
        2024,
        S["shannon_2627"],
        y3=("exercised", S["shannon_2627"]),
        y4=("exercised", S["options_2728"]),
        salaries={2026: (2_801_640, "exact"), 2027: (5_054_159, "exact")},
        notes="No. 27 pick in 2024. Signing date not stated.",
    ),
    *rookie(
        "beringer-2025-min-rookie",
        1642866,
        MIN,
        2025,
        S["options_2728"],
        y3=("exercised", S["options_2728"]),
        salaries={2027: (4_621_200, "exact")},
        notes="No. 17 pick in 2025. 2027-28 option listed among exercised third-year options. Signing date not stated.",
    ),
    *rookie(
        "williams-2024-uta-rookie",
        1642262,
        UTA,
        2024,
        S["options_2728"],
        y3=("exercised", ""),
        y4=("declined", S["options_2728"]),
        notes="No. 10 pick in 2024 by Utah; acquired by Minnesota by trade (Sept 2026). 2027-28 option "
        "($7,669,890) declined. 2026-27 option recorded as exercised because he is under contract this "
        "season (a fourth-year option can only follow an exercised third). Signing date not stated.",
    ),
]

if __name__ == "__main__":
    write("min_2026-27.csv", ROWS)
