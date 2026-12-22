# Tennis-Edge backtest, 2026 season

Run Dec 22, 2026 16:32 UTC. 4,452 matches with sharp prices (2,302 ATP, 2,150 WTA). Pull complete.

## Verdict: the main rule shows no proven edge

One season can never prove an edge; the best possible result is a paper-trading candidate.

## Rules

| Rule | Fair price from | Bet placed | Min EV |
|---|---|---|---|
| R1 (main) | Pinnacle, same line, vig removed | 15 min before | 3% |
| R2 | Pinnacle, same line, vig removed | 15 min before | 2% |
| R3 | Pinnacle, same line, vig removed | 15 min before | 5% |
| R4 | Pinnacle, same line, vig removed | 120 min before | 3% |
| M1 | Serve model fitted to Pinnacle (lines Pinnacle does not post) | 15 min before | 3% |
| M2 | Serve model fitted to Pinnacle (lines Pinnacle does not post) | 15 min before | 5% |

Flat 1u, best price across your books, one bet per match per market, gaps over 10% skipped as bad prices. Retirements void every market except moneyline.

## Results

| Rule | Market | Bets | Jan-Jun ROI | Jul-Dec ROI | All ROI ± SE | z | Avg EV at bet | EV vs. close | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| **R1 (main)** | **All markets** | 436 | +3.3% (220) | +10.2% (216) | +6.7% ± 5.5% | +1.2 | +4.8% | +4.4% | no |
| R1 (main) | Moneyline | 177 | -9.7% (96) | +13.2% (81) | +0.8% ± 8.2% | +0.1 | +5.2% | +4.6% | no |
| R1 (main) | Total sets | 28 | +55.3% (10) | -21.2% (18) | +6.2% ± 25.4% | +0.2 | +4.0% | +2.5% | too few |
| R1 (main) | Set spread | 19 | +55.3% (5) | +116.4% (14) | +100.3% ± 33.1% | +3.0 | +4.3% | +2.4% | too few |
| R1 (main) | Total games | 115 | +9.6% (73) | -5.7% (42) | +4.0% ± 8.4% | +0.5 | +4.6% | +4.5% | no |
| R1 (main) | Game spread | 97 | +3.6% (36) | +1.9% (61) | +2.6% ± 9.6% | +0.3 | +4.7% | +4.8% | too few |
| **R2** | **All markets** | 762 | +3.0% (376) | +11.4% (386) | +7.2% ± 4.2% | +1.7 | +3.8% | +3.4% | **PROMISING** |
| R2 | Moneyline | 272 | -7.7% (159) | +23.7% (113) | +5.3% ± 6.8% | +0.8 | +4.2% | +3.8% | no |
| R2 | Total sets | 83 | +17.9% (40) | -6.4% (43) | +5.3% ± 11.5% | +0.5 | +3.0% | +2.2% | too few |
| R2 | Set spread | 37 | +67.5% (13) | +75.8% (24) | +72.8% ± 23.2% | +3.1 | +3.4% | +1.8% | too few |
| R2 | Total games | 211 | +3.8% (115) | -4.9% (96) | -0.2% ± 6.2% | -0.0 | +3.6% | +3.3% | no |
| R2 | Game spread | 159 | +6.4% (49) | +5.8% (110) | +6.0% ± 7.2% | +0.8 | +3.9% | +4.0% | no |
| **R3** | **All markets** | 156 | +19.0% (77) | -1.3% (79) | +8.7% ± 9.6% | +0.9 | +6.7% | +6.6% | no |
| R3 | Moneyline | 77 | +11.5% (40) | -3.3% (37) | +4.4% ± 12.9% | +0.3 | +7.0% | +6.7% | too few |
| R3 | Total sets | 4 | +360.0% (2) | -26.7% (2) | +166.6% ± 120.5% | +1.4 | +5.7% | +5.3% | too few |
| R3 | Set spread | 3 | - (0) | +82.1% (3) | +82.1% ± 5.8% | +14.2 | +6.3% | +1.5% | too few |
| R3 | Total games | 37 | -1.7% (24) | +14.5% (13) | +4.0% ± 15.5% | +0.3 | +6.6% | +7.2% | too few |
| R3 | Game spread | 35 | +29.2% (11) | -15.0% (24) | -1.1% ± 17.0% | -0.1 | +6.3% | +6.7% | too few |
| **R4** | **All markets** | 319 | +6.9% (148) | -5.2% (171) | +0.4% ± 6.4% | +0.1 | +4.6% | +4.3% | no |
| R4 | Moneyline | 142 | +8.4% (71) | -11.2% (71) | -1.4% ± 10.6% | -0.1 | +5.2% | +4.7% | no |
| R4 | Total sets | 23 | +30.9% (7) | -28.9% (16) | -10.7% ± 18.4% | -0.6 | +3.6% | +1.8% | too few |
| R4 | Set spread | 12 | -100.0% (4) | -47.5% (8) | -65.0% ± 22.9% | -2.8 | +4.1% | +3.6% | too few |
| R4 | Total games | 75 | +3.0% (40) | +11.6% (35) | +7.0% ± 10.7% | +0.7 | +4.1% | +3.5% | too few |
| R4 | Game spread | 67 | +18.9% (26) | +8.2% (41) | +12.4% ± 11.5% | +1.1 | +4.5% | +5.2% | too few |
| **M1** | **All markets** | 750 | +1.9% (263) | +7.5% (487) | +5.5% ± 6.7% | +0.8 | +5.5% | +3.0% | no |
| M1 | Total sets | 1 | - (1) | - (0) | - ± - | +nan | +3.9% | +3.9% | too few |
| M1 | Set spread | 1 | - (0) | - (1) | - ± - | +nan | +4.5% | -0.9% | too few |
| M1 | Total games | 464 | +2.5% (218) | +6.2% (246) | +4.5% ± 7.9% | +0.6 | +5.5% | +4.5% | no |
| M1 | Game spread | 284 | -1.6% (44) | +8.8% (240) | +7.2% ± 11.5% | +0.6 | +5.4% | +0.6% | no |
| **M2** | **All markets** | 370 | +7.8% (108) | +7.4% (262) | +7.5% ± 11.2% | +0.7 | +7.1% | +3.7% | no |
| M2 | Total games | 232 | +9.2% (93) | +10.0% (139) | +9.7% ± 13.0% | +0.7 | +7.1% | +5.9% | no |
| M2 | Game spread | 138 | -1.3% (15) | +4.5% (123) | +3.9% ± 19.8% | +0.2 | +7.1% | +0.0% | no |

**EV vs. close** compares your price with Pinnacle's last price. It is far less noisy than ROI. Near zero or negative means Pinnacle moved to your book's side, so there was no edge. It cannot spot a frozen or wrong price at your book; the price-age and one-book-off rows below are the check for that.
PROMISING = 100+ bets, both halves profitable, z 1.5+, positive vs. close. STRONG = the same with z 2.5+.

## Skill or luck? (main rule)

| Check | Result |
|---|---|
| Wins: actual vs. expected from Pinnacle's fair price | 241 vs. 235.8 (z +0.5) |
| ROI you could plan on (average EV at bet) | +4.9% |
| ROI you got | +6.7% |
| ROI without the 5 biggest wins | +2.3% |

Actual ROI far above the planned ROI is good luck, not extra edge.

## Main rule breakdown

| Split | Bets | ROI ± SE | EV vs. close |
|---|---|---|---|
| DraftKings | 127 | +12.3% ± 10.3% | +4.7% |
| FanDuel | 53 | +24.4% ± 18.0% | +3.4% |
| BetMGM | 39 | +0.3% ± 16.4% | +6.0% |
| bet365 | 155 | -9.9% ± 8.6% | +4.8% |
| Caesars | 29 | +27.8% ± 18.2% | +4.9% |
| theScore | 24 | +27.2% ± 21.1% | +0.5% |
| Fanatics | 9 | +14.9% ± 35.5% | -0.4% |
| ATP | 235 | +10.1% ± 7.3% | +4.2% |
| WTA | 201 | +2.8% ± 8.3% | +4.6% |
| Another of your books also at fair or better | 125 | +12.6% ± 9.8% | +4.7% |
| Only one book off (likelier a bad price) | 311 | +4.3% ± 6.5% | +4.2% |
| Same price or better still there at the start | 279 | +3.8% ± 6.3% | +4.0% |
| Price gone or worse at the start | 157 | +11.8% ± 9.6% | +5.1% |
| Pinnacle price under 1 hour old | 353 | +6.8% ± 6.2% | +4.2% |
| Pinnacle price 1+ hours old (gap may be fake) | 83 | +6.2% ± 11.7% | +5.2% |
| Price under 1 hour old | 179 | +12.3% ± 9.0% | +4.0% |
| Price 1-6 hours old | 98 | +9.3% ± 11.9% | +3.9% |
| Price 6+ hours old | 159 | -1.2% ± 8.0% | +5.1% |
| Underdog price (over 2.00) | 147 | +15.0% ± 12.1% | +4.9% |
| Favorite price (2.00 or less) | 289 | +2.5% ± 5.1% | +4.1% |

## Serve-model bets (M1) by price

| Price | Bets | ROI ± SE | EV vs. close |
|---|---|---|---|
| Under 1.60 | 398 | +2.7% ± 3.5% | +4.3% |
| 1.60 to 3.00 | 138 | -2.3% ± 8.4% | +3.6% |
| Over 3.00 (small model errors look like big edges) | 214 | +15.9% ± 21.9% | +0.2% |

## Is Pinnacle's fair price accurate? (at the close)

| Market | Side | Lines | Fair | Actual |
|---|---|---|---|---|
| Moneyline | Favored side | 4,306 | 68.6% | 68.0% |
| Total sets | Over | 4,695 | 37.0% | 37.2% |
| Set spread | Favored side | 9,100 | 72.0% | 71.6% |
| Total games | Over | 32,415 | 50.9% | 50.1% |
| Game spread | Favored side | 32,344 | 62.1% | 61.5% |

## Situational signals (moneyline, after the sharp close)

| Signal (player 1 minus player 2) | Matches | Jan-Jun z | Jul-Dec z |
|---|---|---|---|
| Hours on court, last 3 days | 2270 | +0.8 | +2.2 |
| Back after 21+ days off | 690 | -1.3 | -1.7 |
| Retired in last match | 98 | -2.2 | -0.3 |
| First match after a surface change | 512 | -1.0 | -1.1 |
| Qualifier in an early round | 514 | +1.2 | -0.9 |

A signal matters only if z has the same sign and is beyond about 2 in both halves.

## Data health

| Check | Result |
|---|---|
| Finished singles listed / joined to a result | 7,687 / 4,943 |
| Dropped: not in results file (mostly qualifying) | 2,617 |
| Dropped: no actual start time | 51 |
| Dropped: walkover / no score | 5 |
| Dropped: ambiguous name match | 3 |
| Dropped: odd format or bad score | 2 |
| Dropped: two fixtures for one result | 66 |
| Most common events not joined | Australian Open Men Singles (112), Australian Open Women Singles (112), French Open Women Singles (112), Wimbledon Men Singles (112), Wimbledon Women Singles (112), US Open Men Singles (111) |
| Sharp lines dropped as inconsistent | 22 |
| Set spread direction | error 1.0% as used, 37.4% if flipped  |
| Game spread direction | error 1.1% as used, 30.4% if flipped  |
| Serve model vs. Pinnacle, Game spread | off by 1.1% on average |
| Serve model vs. Pinnacle, Total sets | off by 1.3% on average |
| Serve model vs. Pinnacle, Set spread | off by 1.0% on average |
| Serve model vs. Pinnacle, Total games | off by 0.5% on average |
| Form swing fitted, ATP best of 3 | 3.5% of serve points |
| Form swing fitted, ATP best of 5 | 3.0% of serve points |
| Form swing fitted, WTA best of 3 | 4.0% of serve points |
| DraftKings: matches with prices | 91% |
| FanDuel: matches with prices | 86% |
| BetMGM: matches with prices | 95% |
| bet365: matches with prices | 75% |
| Caesars: matches with prices | 66% |
| theScore: matches with prices | 80% |
| Fanatics: matches with prices | 75% |

**Next:** send Claude this whole page. The bets are in `reports/backtest_bets.csv`.
