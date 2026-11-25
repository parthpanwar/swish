"""Miami Heat contracts on the 2026-27 roster (pages checked 2026-11-26).

Every value was read on the cited page; inferences are stated in the notes. Two-way players are
not listed: NBA's roster marks them, and two-ways count $0 against the cap whatever their length.
"""

from _common import contract, veteran_years, write

MIA = 1610612748
MIL = 1610612749
GSW = 1610612744
TOR = 1610612761
DET = 1610612765

S = {
    "giannis": "https://www.hoopsrumors.com/2023/10/giannis-antetokounmpo-signs-three-year-extension-with-bucks.html",
    "bam": "https://www.hoopsrumors.com/2024/07/bam-adebayo-signs-three-year-extension-with-heat.html",
    "wiggins": "https://www.hoopsrumors.com/2022/10/andrew-wiggins-signs-four-year-extension-with-warriors.html",
    "portis": "https://www.hoopsrumors.com/2025/07/bobby-portis-signs-three-year-extension-with-bucks.html",
    "klay": "https://www.hoopsrumors.com/2026/08/klay-thompson-signs-two-year-deal-with-heat.html",
    "mitchell": "https://www.hoopsrumors.com/2025/06/davion-mitchell-re-signs-with-heat.html",
    "jovic": "https://www.hoopsrumors.com/2025/10/heat-sign-nikola-jovic-to-four-year-extension.html",
    "larsson": "https://www.hoopsrumors.com/2024/07/heat-sign-second-round-pick-pelle-larsson.html",
    "hardaway": "https://www.hoopsrumors.com/2026/06/tim-hardaway-jr-signs-with-heat.html",
    "fontecchio": "https://www.hoopsrumors.com/2024/07/simone-fontecchio-signs-two-year-deal-with-pistons.html",
    "richards": "https://www.hoopsrumors.com/2026/08/heat-sign-nick-richards.html",
    "smith": "https://www.hoopsrumors.com/2025/08/heat-sign-dru-smith-to-three-year-deal.html",
    "conwell": "https://www.hoopsrumors.com/2026/07/heat-sign-second-round-pick-ryan-conwell.html",
    "gardner": "https://www.hoopsrumors.com/2026/02/heat-convert-myron-gardner-to-standard-contract.html",
}

ROWS = [
    # -------------------------------------------------------------------------
    # Giannis Antetokounmpo — 3-yr max extension (2025-26 to 2027-28; traded to MIA July 2026)
    # Total $186M starting at $57.6M with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "antetokounmpo-2023-mil-ext",
        203507,
        MIL,
        signed="2023-10-23",
        ctype="extension",
        via="bird",
        total=186_000_000,
        notes="Three-year maximum extension starting 2025-26 with player option in 2027-28. Traded to MIA July 2026.",
        seasons=veteran_years(
            2025, 3, S["giannis"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Bam Adebayo — 3-yr max extension (2026-27 to 2028-29)
    # Total $165.83M (35% of 2026-27 cap with 8% raises) with player option in 2028-29
    # -------------------------------------------------------------------------
    *contract(
        "adebayo-2024-mia-ext",
        1628389,
        MIA,
        signed="2024-07-06",
        ctype="extension",
        via="bird",
        total=165_830_000,
        notes="Three-year maximum extension starting 2026-27 with player option in 2028-29.",
        seasons=veteran_years(2026, 3, S["bam"], final_option="player", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Andrew Wiggins — 4-yr contract (2023-24 to 2026-27; traded to MIA Feb 2025)
    # Total $109,000,000 with player option in 2026-27
    # -------------------------------------------------------------------------
    *contract(
        "wiggins-2022-gsw-ext",
        203952,
        GSW,
        signed="2022-10-15",
        ctype="extension",
        via="bird",
        total=109_000_000,
        notes="Four-year, $109M extension starting 2023-24 with player option in 2026-27. Traded to MIA Feb 2025.",
        seasons=veteran_years(
            2023, 4, S["wiggins"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Bobby Portis Jr. — 3-yr extension (2025-26 to 2027-28; traded to MIA July 2026)
    # Total $44,000,000 with player option in 2027-28
    # -------------------------------------------------------------------------
    *contract(
        "portis-2025-mil-ext",
        1626171,
        MIL,
        signed="2025-07-06",
        ctype="extension",
        via="bird",
        total=44_000_000,
        notes="Three-year, $44M extension starting 2025-26 with player option in 2027-28. Traded to MIA July 2026.",
        seasons=veteran_years(
            2025, 3, S["portis"], final_option="player", final_decision="pending"
        ),
    ),
    # -------------------------------------------------------------------------
    # Nikola Jović — 4-yr rookie extension (2026-27 to 2029-30)
    # Total $62,400,000 fully guaranteed; no options
    # -------------------------------------------------------------------------
    *contract(
        "jovic-2025-mia-ext",
        1631107,
        MIA,
        signed="2025-10-20",
        ctype="extension",
        via="bird",
        total=62_400_000,
        notes="Four-year, $62.4M rookie scale extension starting 2026-27 through 2029-30. No options.",
        seasons=veteran_years(2026, 4, S["jovic"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Davion Mitchell — 2-yr contract (2025-26 to 2026-27)
    # Total $24,000,000 ($12.4M in 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "mitchell-2025-mia-fa",
        1630558,
        MIA,
        signed="2025-06-30",
        ctype="veteran",
        via="bird",
        total=24_000_000,
        notes="Two-year, $24M contract starting 2025-26 ($12.4M in 2026-27).",
        seasons=veteran_years(
            2025,
            2,
            S["mitchell"],
            final_option="none",
            salaries={
                2026: (12_400_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Klay Thompson — 2-yr contract (2026-27 to 2027-28)
    # Total $11,500,000 with player option in 2027-28 ($5.6M in 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "thompson-2026-mia-fa",
        202691,
        MIA,
        signed="2026-08-23",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=11_500_000,
        notes="Two-year, $11.5M contract starting 2026-27 with player option in 2027-28.",
        seasons=veteran_years(
            2026,
            2,
            S["klay"],
            final_option="player",
            final_decision="pending",
            salaries={
                2026: (5_600_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Tim Hardaway Jr. — 1-yr contract (2026-27)
    # Total $6,065,000
    # -------------------------------------------------------------------------
    *contract(
        "hardaway-2026-mia-fa",
        203501,
        MIA,
        signed="2026-07-06",
        ctype="veteran",
        via="non_taxpayer_mle",
        total=6_065_000,
        notes="One-year, $6.065M contract for 2026-27.",
        seasons=veteran_years(
            2026,
            1,
            S["hardaway"],
            final_option="none",
            salaries={
                2026: (6_065_000, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Simone Fontecchio — 2-yr contract (2024-25 to 2025-26) / 2026-27 option
    # Total $16,000,000 signed with DET, traded to MIA July 2025
    # -------------------------------------------------------------------------
    *contract(
        "fontecchio-2024-det-fa",
        1631323,
        DET,
        signed="2024-07-06",
        ctype="veteran",
        via="early_bird",
        total=16_000_000,
        notes="Two-year contract signed with DET, traded to MIA July 2025. Extended into 2026-27.",
        seasons=veteran_years(2025, 2, S["fontecchio"], final_option="none"),
    ),
    # -------------------------------------------------------------------------
    # Nick Richards — 1-yr veteran minimum (2026-27)
    # Total $3,066,143
    # -------------------------------------------------------------------------
    *contract(
        "richards-2026-mia-fa",
        1630208,
        MIA,
        signed="2026-08-27",
        ctype="minimum",
        via="minimum",
        total=3_066_143,
        notes="One-year minimum contract for 6 YOS in 2026-27 ($3,066,143).",
        seasons=veteran_years(
            2026,
            1,
            S["richards"],
            final_option="none",
            salaries={
                2026: (3_066_143, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Pelle Larsson — 3-yr contract (2024-25 to 2026-27) via 2nd round pick exception
    # 2026-27 team option ($2,406,205) exercised
    # -------------------------------------------------------------------------
    *contract(
        "larsson-2024-mia-rookie",
        1641796,
        MIA,
        signed="2024-07-02",
        ctype="minimum",
        via="minimum",
        total=5_400_000,
        notes="Three-year contract via second-round pick exception with 2026-27 team option exercised.",
        seasons=veteran_years(
            2024,
            3,
            S["larsson"],
            final_option="team",
            final_decision="exercised",
            salaries={
                2026: (2_406_205, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Dru Smith — 3-yr contract (2025-26 to 2027-28)
    # Total $7,898,151
    # -------------------------------------------------------------------------
    *contract(
        "smith-2025-mia-fa",
        1630696,
        MIA,
        signed="2025-08-16",
        ctype="minimum",
        via="minimum",
        total=7_898_151,
        notes="Three-year minimum contract starting 2025-26.",
        seasons=veteran_years(2025, 3, S["smith"], final_option="team", final_decision="pending"),
    ),
    # -------------------------------------------------------------------------
    # Myron Gardner — 3-yr contract (2025-26 to 2027-28)
    # Total $5,100,000 ($2,150,917 in 2026-27)
    # -------------------------------------------------------------------------
    *contract(
        "gardner-2026-mia-fa",
        1642066,
        MIA,
        signed="2026-02-18",
        ctype="minimum",
        via="minimum",
        total=5_100_000,
        notes="Three-year contract signed Feb 2026 ($2,150,917 in 2026-27).",
        seasons=veteran_years(
            2025,
            3,
            S["gardner"],
            final_option="none",
            salaries={
                2026: (2_150_917, "exact"),
            },
        ),
    ),
    # -------------------------------------------------------------------------
    # Ryan Conwell — 3-yr contract (2026-27 to 2028-29) via 2nd round pick exception
    # Total $6,350,000
    # -------------------------------------------------------------------------
    *contract(
        "conwell-2026-mia-rookie",
        1643553,
        MIA,
        signed="2026-07-03",
        ctype="minimum",
        via="minimum",
        total=6_350_000,
        notes="Three-year contract via second-round pick exception starting 2026-27 with team option in Y3.",
        seasons=veteran_years(2026, 3, S["conwell"], final_option="team", final_decision="pending"),
    ),
]

if __name__ == "__main__":
    write("mia_2026-27.csv", ROWS)
