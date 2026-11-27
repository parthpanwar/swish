# Payroll audit, 2026-27

_Generated 2026-11-28 by `scripts/audit_payrolls.py`. Two-way players excluded (they count $0)._

Observed = a salary stated on a cited page. Assumed = a labelled rule from the assumption layer (`finance/estimates.py`), with a range. Missing = rostered with no ledger entry.

## By team

| Team | Lines | Observed | Assumed | Missing | Observed $ | Dead money | Estimate | Range | Range width |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CHA | 15 | 0 | 15 | 0 | $0.00M | $6.89M | $151.31M | $126.69M to $159.82M | $33.13M |
| SAS | 14 | 1 | 13 | 0 | $49.49M | $0.00M | $179.92M | $155.76M to $185.99M | $30.23M |
| UTA | 15 | 2 | 13 | 0 | $95.11M | $0.00M | $185.46M | $167.43M to $190.36M | $22.93M |
| SAC | 15 | 2 | 13 | 0 | $94.44M | $3.33M | $203.11M | $190.39M to $212.82M | $22.43M |
| ATL | 15 | 5 | 10 | 0 | $96.97M | $0.00M | $193.97M | $180.88M to $202.85M | $21.97M |
| WAS | 15 | 4 | 11 | 0 | $121.64M | $0.00M | $194.91M | $174.51M to $196.33M | $21.83M |
| POR | 14 | 3 | 11 | 0 | $90.97M | $0.00M | $227.07M | $212.07M to $233.82M | $21.76M |
| DEN | 14 | 7 | 7 | 0 | $154.58M | $0.67M | $230.95M | $219.10M to $240.35M | $21.25M |
| LAL | 15 | 6 | 9 | 0 | $104.07M | $4.20M | $206.90M | $197.35M to $218.24M | $20.89M |
| CHI | 14 | 4 | 10 | 0 | $77.60M | $0.00M | $163.15M | $148.65M to $168.15M | $19.50M |
| DAL | 15 | 7 | 8 | 0 | $87.18M | $3.35M | $173.74M | $160.39M to $179.81M | $19.42M |
| HOU | 14 | 5 | 9 | 0 | $129.54M | $0.00M | $205.16M | $195.08M to $213.72M | $18.64M |
| MIN | 14 | 5 | 9 | 0 | $141.50M | $2.06M | $221.16M | $210.76M to $229.16M | $18.40M |
| BKN | 15 | 4 | 11 | 0 | $88.52M | $0.00M | $160.77M | $146.87M to $164.05M | $17.17M |
| MEM | 15 | 2 | 13 | 0 | $49.20M | $40.62M | $155.02M | $139.59M to $156.69M | $17.10M |
| MIL | 15 | 6 | 9 | 0 | $89.54M | $26.26M | $180.74M | $170.06M to $186.70M | $16.64M |
| PHX | 14 | 3 | 11 | 0 | $113.33M | $23.20M | $218.31M | $208.38M to $224.67M | $16.29M |
| NOP | 15 | 4 | 11 | 0 | $115.57M | $0.00M | $196.93M | $185.34M to $201.53M | $16.19M |
| ORL | 15 | 6 | 9 | 0 | $146.85M | $8.00M | $222.12M | $212.17M to $226.46M | $14.29M |
| DET | 15 | 5 | 10 | 0 | $110.80M | $0.00M | $188.72M | $179.78M to $193.38M | $13.60M |
| TOR | 14 | 4 | 10 | 0 | $154.15M | $0.00M | $208.92M | $199.81M to $212.59M | $12.79M |
| LAC | 15 | 6 | 9 | 0 | $114.20M | $0.00M | $176.18M | $168.15M to $179.69M | $11.55M |
| IND | 14 | 5 | 9 | 0 | $130.86M | $0.00M | $207.96M | $202.77M to $212.86M | $10.09M |
| OKC | 15 | 9 | 6 | 0 | $196.54M | $0.00M | $225.05M | $215.55M to $225.05M | $9.50M |
| BOS | 14 | 7 | 7 | 0 | $154.58M | $0.00M | $201.31M | $195.94M to $204.97M | $9.02M |
| CLE | 14 | 4 | 10 | 0 | $158.86M | $1.82M | $212.09M | $207.53M to $216.13M | $8.60M |
| MIA | 14 | 9 | 5 | 0 | $169.80M | $0.00M | $212.05M | $208.84M to $215.70M | $6.86M |
| GSW | 15 | 10 | 5 | 0 | $189.48M | $0.00M | $220.29M | $216.57M to $221.98M | $5.41M |
| NYK | 14 | 10 | 4 | 0 | $208.59M | $0.00M | $222.69M | $221.38M to $224.06M | $2.68M |
| PHI | 14 | 9 | 5 | 0 | $191.71M | $0.00M | $208.98M | $207.52M to $209.26M | $1.74M |

## Lines by method

| Method | Lines | Share |
|---|---:|---:|
| observed (exact) | 125 | 29% |
| total known, split evenly | 114 | 26% |
| rookie scale at 120% | 85 | 19% |
| minimum-salary scale | 82 | 19% |
| observed (rounded) | 29 | 7% |
| incentives split | 1 | 0% |

## 25 widest assumed lines (where a cited per-season salary would help most)

| Team | Player | Method | Estimate | Range | Source |
|---|---|---|---:|---:|---|
| DEN | Cameron Johnson | incentives split | $27.00M | $20.28M to $29.89M | https://www.hoopsrumors.com/2023/06/cameron-johnson-to-sign-four-year-contract-with-nets.html |
| SAC | Keegan Murray | total known, split evenly | $28.00M | $24.05M to $33.45M | https://www.hoopsrumors.com/2025/10/kings-sign-keegan-murray-to-five-year-extension.html |
| DEN | Christian Braun | total known, split evenly | $25.00M | $21.47M to $29.88M | https://www.nba.com/news/nuggets-christian-braun-extension-2025 |
| HOU | Jabari Smith Jr. | total known, split evenly | $24.40M | $20.95M to $29.17M | https://www.hoopsrumors.com/2025/06/rockets-sign-jabari-smith-jr-to-five-year-extension.html |
| LAL | Walker Kessler | total known, split evenly | $32.50M | $28.91M to $37.07M | https://www.hoopsrumors.com/2026/07/lakers-acquire-walker-kessler-sign-and-trade.html |
| MIN | Ayo Dosunmu | total known, split evenly | $22.40M | $19.22M to $26.79M | https://www.nba.com/news/reports-ayo-dosunmu-to-re-sign-with-timberwolves |
| ORL | Jalen Suggs | total known, split evenly | $30.10M | $26.82M to $33.59M | https://www.hoopsrumors.com/2024/10/magic-to-sign-jalen-suggs-to-five-year-extension.html |
| ATL | Dyson Daniels | total known, split evenly | $25.00M | $22.21M to $28.55M | https://www.hoopsrumors.com/2025/10/hawks-sign-dyson-daniels-to-four-year-extension.html |
| POR | Shaedon Sharpe | total known, split evenly | $22.50M | $19.98M to $25.71M | https://www.hoopsrumors.com/2025/10/blazers-shaedon-sharpe-agree-to-four-year-extension.html |
| MIL | Kyle Kuzma | total known, split evenly | $22.50M | $19.32M to $25.05M | https://www.hoopsrumors.com/2023/07/kyle-kuzma-re-signs-with-wizards-on-four-year-deal.html |
| SAC | De'Andre Hunter | total known, split evenly | $22.50M | $19.32M to $25.05M | https://www.hoopsrumors.com/2022/10/deandre-hunter-reaches-four-year-extension-deal-with-hawks.html |
| SAS | Victor Wembanyama | rookie scale at 120% | $16.87M | $11.25M to $16.87M | https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html |
| CLE | Peyton Watson | total known, split evenly | $22.00M | $19.53M to $25.14M | https://www.hoopsrumors.com/2026/08/cavaliers-acquire-peyton-watson-via-sign-and-trade.html |
| SAS | Devin Vassell | total known, split evenly | $27.00M | $24.14M to $29.55M | https://www.hoopsrumors.com/2023/10/spurs-devin-vassell-agree-to-five-year-146mm-extension.html |
| HOU | Tari Eason | total known, split evenly | $16.30M | $14.04M to $19.42M | https://www.hoopsrumors.com/2026/07/rockets-re-sign-tari-eason-to-five-year-contract.html |
| MIN | Jaden McDaniels | total known, split evenly | $26.20M | $23.42M to $28.67M | https://www.hoopsrumors.com/2023/10/wolves-jaden-mcdaniels-agree-to-five-year-extension.html |
| TOR | Jakob Poeltl | total known, split evenly | $20.00M | $17.16M to $22.28M | https://www.hoopsrumors.com/2023/07/raptors-sign-jakob-poeltl-to-four-year-deal.html |
| CHA | Brandon Miller | rookie scale at 120% | $15.10M | $10.07M to $15.10M | https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html |
| WAS | AJ Dybantsa | rookie scale at 120% | $14.75M | $9.83M to $14.75M | https://www.hoopsrumors.com/2026/07/rookie-scale-salaries-for-2026-nba-first-round-picks.html |
| POR | Damian Lillard | total known, split evenly | $60.89M | $58.35M to $63.23M | https://www.hoopsrumors.com/2022/07/damian-lillard-to-sign-two-year-super-max-extension.html |
| DAL | Cooper Flagg | rookie scale at 120% | $14.52M | $9.68M to $14.52M | https://www.hoopsrumors.com/2025/07/mavericks-sign-first-round-pick-cooper-flagg.html |
| UTA | Jusuf Nurkić | total known, split evenly | $14.00M | $11.25M to $16.04M | https://www.hoopsrumors.com/2022/07/jusuf-nurkic-signs-four-year-deal-with-trail-blazers.html |
| SAS | Keldon Johnson | total known, split evenly | $18.50M | $15.87M to $20.62M | https://www.hoopsrumors.com/2022/07/keldon-johnson-to-sign-four-year-extension-with-spurs.html |
| NOP | Trey Murphy III | total known, split evenly | $28.00M | $25.64M to $30.38M | https://www.hoopsrumors.com/2024/10/pelicans-trey-murphy-agree-to-four-year-extension.html |
| POR | Scoot Henderson | rookie scale at 120% | $13.59M | $9.06M to $13.59M | https://www.hoopsrumors.com/2023/07/rookie-scale-salaries-for-2023-nba-first-round-picks.html |
