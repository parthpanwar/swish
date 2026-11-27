"""Per-season salaries stated on cited pages, applied to the team ledgers by ``_common.write``.

Each entry was read on the full page (2026-11-28 audit; see docs/audits/payroll-2026-27.md). It sets
``base_salary``, ``salary_precision`` and that season's ``source_url`` on the matching ledger row
(same NBA person id and season), and appends the quote to the notes. Entries that match no ledger
row are reported when a script runs, so a stale entry is visible rather than silently ignored.

T50 is Hoops Rumors' "NBA's Top 50 Highest-Paid Players For 2026/27" (Oct 8, 2026), which says it
lists "the player's '26/27 base salary". Its entries read "Player, Team: $X".
"""

from __future__ import annotations

from typing import TypedDict


class SeasonSalary(TypedDict):
    person: int
    season: str
    salary: int
    precision: str
    src: str
    quote: str


T50 = "https://www.hoopsrumors.com/2026/10/nbas-top-50-highest-paid-players-for-2026-27.html"

SALARIES: list[SeasonSalary] = [
    # ATL Jalen Johnson
    {
        "person": 1630552,
        "season": "2026-27",
        "salary": 30000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/03/southeast-notes-johnson-naw-wagner-black-isaac-bam.html",
        "quote": "He's in the first season of a five-year contract that will pay him $30MM annually through 2029/30.",
    },
    # ATL Jalen Johnson
    {
        "person": 1630552,
        "season": "2027-28",
        "salary": 30000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/03/southeast-notes-johnson-naw-wagner-black-isaac-bam.html",
        "quote": "(same page) He's in the first season of a five-year contract that will pay him $30MM annually through 2029/30.",
    },
    # ATL Jalen Johnson
    {
        "person": 1630552,
        "season": "2028-29",
        "salary": 30000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/03/southeast-notes-johnson-naw-wagner-black-isaac-bam.html",
        "quote": "(same page) He's in the first season of a five-year contract that will pay him $30MM annually through 2029/30.",
    },
    # ATL Jalen Johnson
    {
        "person": 1630552,
        "season": "2029-30",
        "salary": 30000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/03/southeast-notes-johnson-naw-wagner-black-isaac-bam.html",
        "quote": "(same page) He's in the first season of a five-year contract that will pay him $30MM annually through 2029/30.",
    },
    # BKN Julius Randle
    {
        "person": 203944,
        "season": "2026-27",
        "salary": 33300000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/randle-to-nets-claxton-to-bulls-in-three-team-deal.html",
        "quote": "He's owed $33.3MM next season, with a $35.8MM player option for 2027/28.",
    },
    # BKN Julius Randle
    {
        "person": 203944,
        "season": "2027-28",
        "salary": 35800000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/randle-to-nets-claxton-to-bulls-in-three-team-deal.html",
        "quote": "(same page) He's owed $33.3MM next season, with a $35.8MM player option for 2027/28.",
    },
    # BKN Michael Porter Jr.
    {
        "person": 1629008,
        "season": "2026-27",
        "salary": 40806150,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Michael Porter Jr.: $40,806,150",
    },
    # BOS Jayson Tatum
    {
        "person": 1628369,
        "season": "2026-27",
        "salary": 58456566,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jayson Tatum: $58,456,566",
    },
    # BOS Paul George
    {
        "person": 202331,
        "season": "2026-27",
        "salary": 54126380,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Paul George: $54,126,380",
    },
    # CHI Nic Claxton
    {
        "person": 1629651,
        "season": "2026-27",
        "salary": 23100000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/randle-to-nets-claxton-to-bulls-in-three-team-deal.html",
        "quote": "Claxton makes $23.1MM next season, followed by a $20.9MM cap hit for '27/28.",
    },
    # CHI Nic Claxton
    {
        "person": 1629651,
        "season": "2027-28",
        "salary": 20900000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/randle-to-nets-claxton-to-bulls-in-three-team-deal.html",
        "quote": "(same page) Claxton makes $23.1MM next season, followed by a $20.9MM cap hit for '27/28.",
    },
    # CHI Norman Powell
    {
        "person": 1626181,
        "season": "2026-27",
        "salary": 21500000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/07/contract-details-landale-clarkson-bassey-lyles-smart-more.html",
        "quote": "with a guaranteed $21.5MM salary in 2026/27 and a $22.575MM team option for '27/28",
    },
    # CHI Norman Powell
    {
        "person": 1626181,
        "season": "2027-28",
        "salary": 22575000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/07/contract-details-landale-clarkson-bassey-lyles-smart-more.html",
        "quote": "(same page) with a guaranteed $21.5MM salary in 2026/27 and a $22.575MM team option for '27/28",
    },
    # CLE Donovan Mitchell
    {
        "person": 1628378,
        "season": "2026-27",
        "salary": 50105628,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Donovan Mitchell: $50,105,628",
    },
    # CLE Evan Mobley
    {
        "person": 1630596,
        "season": "2026-27",
        "salary": 50105628,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Evan Mobley: $50,105,628",
    },
    # CLE James Harden
    {
        "person": 201935,
        "season": "2026-27",
        "salary": 30647619,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2026/09/contract-trade-details-harden-deal-grizzlies-picks.html",
        "quote": "includes a starting salary of $30,647,619, according to Bobby Marks of ESPN",
    },
    # DAL Kyrie Irving
    {
        "person": 202681,
        "season": "2026-27",
        "salary": 39491282,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Kyrie Irving: $39,491,282",
    },
    # DAL Santi Aldama
    {
        "person": 1630583,
        "season": "2026-27",
        "salary": 17000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/07/sorting-out-the-six-team-trade-involving-stewart-aldama-others.html",
        "quote": "to accommodate the Spaniard's incoming $17MM salary",
    },
    # DEN Aaron Gordon
    {
        "person": 203932,
        "season": "2026-27",
        "salary": 31980000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2024/10/aaron-gordon-agrees-to-four-year-extension-with-nuggets.html",
        "quote": "the extension will start at $31.98MM, with a '27/28 salary of $34.54MM and a player option worth $37.1MM in '28/29.",
    },
    # DEN Aaron Gordon
    {
        "person": 203932,
        "season": "2027-28",
        "salary": 34540000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2024/10/aaron-gordon-agrees-to-four-year-extension-with-nuggets.html",
        "quote": "(same page) the extension will start at $31.98MM, with a '27/28 salary of $34.54MM and a player option worth $37.1MM in '28/29.",
    },
    # DEN Aaron Gordon
    {
        "person": 203932,
        "season": "2028-29",
        "salary": 37100000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2024/10/aaron-gordon-agrees-to-four-year-extension-with-nuggets.html",
        "quote": "(same page) the extension will start at $31.98MM, with a '27/28 salary of $34.54MM and a player option worth $37.1MM in '28/29.",
    },
    # DEN Jamal Murray
    {
        "person": 1627750,
        "season": "2026-27",
        "salary": 50105628,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jamal Murray: $50,105,628",
    },
    # DEN Nikola Jokic
    {
        "person": 203999,
        "season": "2026-27",
        "salary": 59033114,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Nikola Jokic: $59,033,114",
    },
    # DET Cade Cunningham
    {
        "person": 1630595,
        "season": "2026-27",
        "salary": 50105628,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Cade Cunningham: $50,105,628",
    },
    # DET Jalen Duren
    {
        "person": 1631105,
        "season": "2026-27",
        "salary": 40160643,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jalen Duren: $40,160,643",
    },
    # DET Taurean Prince
    {
        "person": 1627752,
        "season": "2026-27",
        "salary": 3815861,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
        "quote": "Taurean Prince ($3,815,861): Opted in",
    },
    # GSW Jimmy Butler
    {
        "person": 202710,
        "season": "2026-27",
        "salary": 56832773,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jimmy Butler: $56,832,773",
    },
    # GSW Kristaps Porziņģis
    {
        "person": 204001,
        "season": "2026-27",
        "salary": 20000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/contract-details-ellis-porzingis-r-williams.html",
        "quote": "Porzingis' $20MM salary for 2026/27 will become fully guaranteed on July 7",
    },
    # GSW Kristaps Porziņģis
    {
        "person": 204001,
        "season": "2027-28",
        "salary": 20000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/contract-details-ellis-porzingis-r-williams.html",
        "quote": "(same page) Porzingis' $20MM salary for 2026/27 will become fully guaranteed on July 7",
    },
    # GSW Stephen Curry
    {
        "person": 201939,
        "season": "2026-27",
        "salary": 62587158,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Stephen Curry: $62,587,158",
    },
    # HOU Alperen Sengun
    {
        "person": 1630578,
        "season": "2026-27",
        "salary": 35642202,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Alperen Sengun: $35,642,202",
    },
    # HOU Fred VanVleet
    {
        "person": 1627832,
        "season": "2026-27",
        "salary": 25000000,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
        "quote": "Fred VanVleet ($25,000,000): Opted in",
    },
    # HOU Kevin Durant
    {
        "person": 201142,
        "season": "2026-27",
        "salary": 43902439,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Kevin Durant: $43,902,439",
    },
    # IND Pascal Siakam
    {
        "person": 1627783,
        "season": "2026-27",
        "salary": 48924624,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Pascal Siakam: $48,924,624",
    },
    # IND Tyrese Haliburton
    {
        "person": 1630169,
        "season": "2026-27",
        "salary": 48924624,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Tyrese Haliburton: $48,924,624",
    },
    # LAC Brandon Ingram
    {
        "person": 1627742,
        "season": "2026-27",
        "salary": 40000000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Brandon Ingram: $40,000,000",
    },
    # LAC Darius Garland
    {
        "person": 1629636,
        "season": "2026-27",
        "salary": 42166510,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Darius Garland: $42,166,510",
    },
    # LAL Austin Reaves
    {
        "person": 1630559,
        "season": "2026-27",
        "salary": 41240250,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Austin Reaves: $41,240,250",
    },
    # LAL Luka Doncic
    {
        "person": 1629029,
        "season": "2026-27",
        "salary": 49488300,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Luka Doncic: $49,488,300",
    },
    # MEM Isaiah Stewart
    {
        "person": 1630191,
        "season": "2026-27",
        "salary": 15000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/07/sorting-out-the-six-team-trade-involving-stewart-aldama-others.html",
        "quote": "using his outgoing salary to legally match Stewart ($15MM), Johnson ($3.2MM), and Russell ($6MM)",
    },
    # MEM Jerami Grant
    {
        "person": 203924,
        "season": "2026-27",
        "salary": 34200000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/grizzlies-trading-ja-morant-to-trail-blazers.html",
        "quote": "The trade would be legal either way, as Grant ($34.2MM) and Murray ($5.3MM) make enough money to match Morant's salary.",
    },
    # MEM Jerami Grant
    {
        "person": 203924,
        "season": "2027-28",
        "salary": 36400000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/06/grizzlies-trading-ja-morant-to-trail-blazers.html",
        "quote": "(same page) The trade would be legal either way, as Grant ($34.2MM) and Murray ($5.3MM) make enough money to match Morant's salary.",
    },
    # MIA Andrew Wiggins
    {
        "person": 203952,
        "season": "2026-27",
        "salary": 30169644,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
        "quote": "Andrew Wiggins ($30,169,644): Opted in",
    },
    # MIA Bam Adebayo
    {
        "person": 1628389,
        "season": "2026-27",
        "salary": 49488300,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Bam Adebayo: $49,488,300",
    },
    # MIA Giannis Antetokounmpo
    {
        "person": 203507,
        "season": "2026-27",
        "salary": 58456566,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Giannis Antetokounmpo: $58,456,566",
    },
    # MIL Jericho Sims
    {
        "person": 1630579,
        "season": "2026-27",
        "salary": 2801346,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2026/04/nba-player-option-decisions-for-2026-27.html",
        "quote": "Jericho Sims ($2,801,346): Opted in",
    },
    # MIL Myles Turner
    {
        "person": 1626167,
        "season": "2026-27",
        "salary": 26580000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/10/bucks-among-teams-contacted-by-warriors-about-porzingis.html",
        "quote": "Turner's cap hit for 2026/27 is roughly $26.58MM, while Porzingis is earning $20MM.",
    },
    # MIL Tyler Herro
    {
        "person": 1629639,
        "season": "2026-27",
        "salary": 33000000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/08/tyler-herro-not-really-worried-about-contract-extension.html",
        "quote": "Herro currently has a $33MM expiring contract and will become a free agent next summer if a new deal can't be worked out.",
    },
    # MIN Anthony Edwards
    {
        "person": 1630162,
        "season": "2026-27",
        "salary": 48924624,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Anthony Edwards: $48,924,624",
    },
    # MIN LaMelo Ball
    {
        "person": 1630163,
        "season": "2026-27",
        "salary": 40770520,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for LaMelo Ball: $40,770,520",
    },
    # MIN Rudy Gobert
    {
        "person": 203497,
        "season": "2026-27",
        "salary": 36500000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Rudy Gobert: $36,500,000",
    },
    # NOP Dejounte Murray
    {
        "person": 1627749,
        "season": "2026-27",
        "salary": 32800000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/11/pelicans-dejounte-murray-requests-trade-suns-interested.html",
        "quote": "who is owed about $32.8MM this season and holds a $30.8MM player option for 2027/28",
    },
    # NOP Dejounte Murray
    {
        "person": 1627749,
        "season": "2027-28",
        "salary": 30800000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/11/pelicans-dejounte-murray-requests-trade-suns-interested.html",
        "quote": "(same page) who is owed about $32.8MM this season and holds a $30.8MM player option for 2027/28",
    },
    # NOP Jordan Poole
    {
        "person": 1629673,
        "season": "2026-27",
        "salary": 34044642,
        "precision": "exact",
        "src": T50,
        "quote": "Pelicans guard Jordan Poole, whose $34,044,642 base salary ranks 53rd among players for '26/27.",
    },
    # NOP Zion Williamson
    {
        "person": 1629627,
        "season": "2026-27",
        "salary": 42166510,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Zion Williamson: $42,166,510",
    },
    # NYK Jalen Brunson
    {
        "person": 1628973,
        "season": "2026-27",
        "salary": 37739521,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jalen Brunson: $37,739,521",
    },
    # NYK Josh Hart
    {
        "person": 1628404,
        "season": "2026-27",
        "salary": 20900000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/08/how-much-might-josh-hart-earn-on-potential-extension.html",
        "quote": "he'll earn $20.9MM this season",
    },
    # NYK Josh Hart
    {
        "person": 1628404,
        "season": "2027-28",
        "salary": 22400000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/08/how-much-might-josh-hart-earn-on-potential-extension.html",
        "quote": "(same page) he'll earn $20.9MM this season",
    },
    # NYK Karl-Anthony Towns
    {
        "person": 1626157,
        "season": "2026-27",
        "salary": 57078728,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Karl-Anthony Towns: $57,078,728",
    },
    # NYK Mikal Bridges
    {
        "person": 1628969,
        "season": "2026-27",
        "salary": 33482145,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2025/08/contract-details-bridges-springer-two-ways.html",
        "quote": "will start at $33,482,145 in 2026/27.",
    },
    # NYK Mikal Bridges
    {
        "person": 1628969,
        "season": "2027-28",
        "salary": 36160714,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2025/08/contract-details-bridges-springer-two-ways.html",
        "quote": "(same page) will start at $33,482,145 in 2026/27.",
    },
    # NYK Mikal Bridges
    {
        "person": 1628969,
        "season": "2028-29",
        "salary": 38839285,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2025/08/contract-details-bridges-springer-two-ways.html",
        "quote": "(same page) will start at $33,482,145 in 2026/27.",
    },
    # NYK Mikal Bridges
    {
        "person": 1628969,
        "season": "2029-30",
        "salary": 41517856,
        "precision": "exact",
        "src": "https://www.hoopsrumors.com/2025/08/contract-details-bridges-springer-two-ways.html",
        "quote": "(same page) will start at $33,482,145 in 2026/27.",
    },
    # NYK OG Anunoby
    {
        "person": 1628384,
        "season": "2026-27",
        "salary": 42500000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for OG Anunoby: $42,500,000",
    },
    # OKC Chet Holmgren
    {
        "person": 1631096,
        "season": "2026-27",
        "salary": 41240250,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Chet Holmgren: $41,240,250",
    },
    # OKC Jalen Williams
    {
        "person": 1631114,
        "season": "2026-27",
        "salary": 41240250,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jalen Williams: $41,240,250",
    },
    # OKC Shai Gilgeous-Alexander
    {
        "person": 1628983,
        "season": "2026-27",
        "salary": 40806150,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Shai Gilgeous-Alexander: $40,806,150",
    },
    # ORL Desmond Bane
    {
        "person": 1630217,
        "season": "2026-27",
        "salary": 39446090,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Desmond Bane: $39,446,090",
    },
    # ORL Franz Wagner
    {
        "person": 1630532,
        "season": "2026-27",
        "salary": 41754690,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Franz Wagner: $41,754,690",
    },
    # ORL Paolo Banchero
    {
        "person": 1631094,
        "season": "2026-27",
        "salary": 41240250,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Paolo Banchero: $41,240,250",
    },
    # PHI Jaylen Brown
    {
        "person": 1627759,
        "season": "2026-27",
        "salary": 57736350,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jaylen Brown: $57,736,350",
    },
    # PHI Joel Embiid
    {
        "person": 203954,
        "season": "2026-27",
        "salary": 57985752,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Joel Embiid: $57,985,752",
    },
    # PHI Tyrese Maxey
    {
        "person": 1630178,
        "season": "2026-27",
        "salary": 40770520,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Tyrese Maxey: $40,770,520",
    },
    # PHX Devin Booker
    {
        "person": 1626164,
        "season": "2026-27",
        "salary": 57078728,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Devin Booker: $57,078,728",
    },
    # PHX Jalen Green
    {
        "person": 1630224,
        "season": "2026-27",
        "salary": 36251166,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jalen Green: $36,251,166",
    },
    # POR Ja Morant
    {
        "person": 1629630,
        "season": "2026-27",
        "salary": 42166510,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Ja Morant: $42,166,510",
    },
    # POR Jrue Holiday
    {
        "person": 201950,
        "season": "2026-27",
        "salary": 34800000,
        "precision": "rounded",
        "src": T50,
        "quote": "Trail Blazers guard Jrue Holiday, who is earning $34.8MM in 2026/27, didn't quite make the cut",
    },
    # SAC Domantas Sabonis
    {
        "person": 1627734,
        "season": "2026-27",
        "salary": 45472000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Domantas Sabonis: $45,472,000",
    },
    # SAC Zach LaVine
    {
        "person": 203897,
        "season": "2026-27",
        "salary": 48967380,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Zach LaVine: $48,967,380",
    },
    # SAS De'Aaron Fox
    {
        "person": 1628368,
        "season": "2026-27",
        "salary": 49488300,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for De'Aaron Fox: $49,488,300",
    },
    # TOR Immanuel Quickley
    {
        "person": 1630193,
        "season": "2026-27",
        "salary": 32500000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/09/raptors-havent-held-serious-talks-regarding-barrett-extension.html",
        "quote": "Immanuel Quickley is owed $32.5MM annually through the 2028/29 season.",
    },
    # TOR Immanuel Quickley
    {
        "person": 1630193,
        "season": "2027-28",
        "salary": 32500000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/09/raptors-havent-held-serious-talks-regarding-barrett-extension.html",
        "quote": "(same page) Immanuel Quickley is owed $32.5MM annually through the 2028/29 season.",
    },
    # TOR Immanuel Quickley
    {
        "person": 1630193,
        "season": "2028-29",
        "salary": 32500000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/09/raptors-havent-held-serious-talks-regarding-barrett-extension.html",
        "quote": "(same page) Immanuel Quickley is owed $32.5MM annually through the 2028/29 season.",
    },
    # TOR Kawhi Leonard
    {
        "person": 202695,
        "season": "2026-27",
        "salary": 50300000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Kawhi Leonard: $50,300,000",
    },
    # TOR RJ Barrett
    {
        "person": 1629628,
        "season": "2026-27",
        "salary": 29600000,
        "precision": "rounded",
        "src": "https://www.hoopsrumors.com/2026/09/raptors-havent-held-serious-talks-regarding-barrett-extension.html",
        "quote": "One, they're still gonna pay me a lot of money this year anyway ($29.6MM), so I've gotta be thankful for that.",
    },
    # TOR Scottie Barnes
    {
        "person": 1630567,
        "season": "2026-27",
        "salary": 41754690,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Scottie Barnes: $41,754,690",
    },
    # UTA Jaren Jackson Jr.
    {
        "person": 1628991,
        "season": "2026-27",
        "salary": 49000000,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Jaren Jackson Jr.: $49,000,000",
    },
    # UTA Lauri Markkanen
    {
        "person": 1628374,
        "season": "2026-27",
        "salary": 46113154,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Lauri Markkanen: $46,113,154",
    },
    # WAS Anthony Davis
    {
        "person": 203076,
        "season": "2026-27",
        "salary": 58456566,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Anthony Davis: $58,456,566",
    },
    # WAS Trae Young
    {
        "person": 1629027,
        "season": "2026-27",
        "salary": 49488300,
        "precision": "exact",
        "src": T50,
        "quote": "T50 list entry for Trae Young: $49,488,300",
    },
]
