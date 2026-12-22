# Tennis-Edge backtest, 2026 season

Run Dec 22, 2026 06:59 UTC. 4,203 matches with sharp prices (2,173 ATP, 2,030 WTA). Pull still running.

## Verdict: PRELIMINARY (pull not finished): the main rule is PROMISING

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
| **R1 (main)** | **All markets** | 176 | +22.7% (112) | +17.5% (64) | +20.8% ± 9.1% | +2.3 | +4.7% | +4.3% | **PROMISING** |
| R1 (main) | Moneyline | 30 | +33.0% (21) | -8.7% (9) | +20.5% ± 21.6% | +0.9 | +4.9% | +3.5% | too few |
| R1 (main) | Total sets | 25 | +42.6% (9) | -11.4% (16) | +8.0% ± 27.0% | +0.3 | +3.9% | +2.5% | too few |
| R1 (main) | Set spread | 11 | +54.0% (4) | +166.0% (7) | +125.3% ± 52.1% | +2.4 | +4.1% | +4.0% | too few |
| R1 (main) | Total games | 79 | +16.8% (62) | +4.0% (17) | +14.0% ± 9.8% | +1.4 | +4.9% | +5.1% | too few |
| R1 (main) | Game spread | 31 | +12.9% (16) | +10.2% (15) | +11.6% ± 17.2% | +0.7 | +4.7% | +4.7% | too few |
| **R2** | **All markets** | 342 | +17.2% (187) | +13.3% (155) | +15.4% ± 6.4% | +2.4 | +3.6% | +3.0% | **PROMISING** |
| R2 | Moneyline | 48 | +20.6% (29) | +26.1% (19) | +22.8% ± 19.6% | +1.2 | +4.0% | +2.5% | too few |
| R2 | Total sets | 69 | +15.0% (30) | -1.3% (39) | +5.8% ± 12.9% | +0.5 | +3.0% | +2.1% | too few |
| R2 | Set spread | 22 | +76.0% (9) | +124.7% (13) | +104.8% ± 33.0% | +3.2 | +3.3% | +2.6% | too few |
| R2 | Total games | 143 | +13.0% (94) | -2.6% (49) | +7.7% ± 7.4% | +1.0 | +3.8% | +3.4% | no |
| R2 | Game spread | 60 | +10.3% (25) | +3.5% (35) | +6.3% ± 11.5% | +0.5 | +3.6% | +3.4% | too few |
| **R3** | **All markets** | 55 | +47.5% (37) | +24.5% (18) | +40.0% ± 17.4% | +2.3 | +6.6% | +6.7% | too few |
| R3 | Moneyline | 12 | +85.0% (11) | - (1) | +69.6% ± 35.7% | +2.0 | +6.6% | +5.8% | too few |
| R3 | Total sets | 3 | - (1) | -26.7% (2) | +165.5% ± 160.7% | +1.0 | +5.5% | +5.1% | too few |
| R3 | Set spread | 1 | - (0) | - (1) | - ± - | +nan | +5.2% | +4.4% | too few |
| R3 | Total games | 29 | +12.4% (21) | +39.4% (8) | +19.8% ± 17.0% | +1.2 | +6.8% | +7.5% | too few |
| R3 | Game spread | 10 | +3.5% (4) | +34.7% (6) | +22.2% ± 34.9% | +0.6 | +6.4% | +6.0% | too few |
| **R4** | **All markets** | 95 | +15.7% (57) | +4.2% (38) | +11.1% ± 11.5% | +1.0 | +4.1% | +2.7% | too few |
| R4 | Moneyline | 17 | +40.4% (12) | +49.0% (5) | +42.9% ± 35.5% | +1.2 | +4.4% | +3.5% | too few |
| R4 | Total sets | 17 | +20.8% (4) | -12.5% (13) | -4.6% ± 19.4% | -0.2 | +3.5% | +1.6% | too few |
| R4 | Set spread | 7 | -100.0% (3) | -100.0% (4) | -100.0% ± 0.0% | +nan | +4.1% | +2.8% | too few |
| R4 | Total games | 39 | +3.6% (30) | +26.2% (9) | +8.8% ± 14.6% | +0.6 | +4.2% | +3.2% | too few |
| R4 | Game spread | 15 | +65.3% (8) | +34.2% (7) | +50.8% ± 20.6% | +2.5 | +4.0% | +1.4% | too few |
| **M1** | **All markets** | 605 | +4.1% (233) | +9.8% (372) | +7.6% ± 8.0% | +0.9 | +5.5% | +2.9% | no |
| M1 | Set spread | 1 | - (0) | - (1) | - ± - | +nan | +4.5% | -0.9% | too few |
| M1 | Total games | 400 | +4.6% (202) | +8.7% (198) | +6.6% ± 8.8% | +0.8 | +5.5% | +4.6% | no |
| M1 | Game spread | 204 | +0.9% (31) | +10.9% (173) | +9.4% ± 15.4% | +0.6 | +5.4% | -0.3% | no |
| **M2** | **All markets** | 303 | +12.8% (96) | +14.1% (207) | +13.7% ± 13.5% | +1.0 | +7.1% | +3.6% | no |
| M2 | Total games | 204 | +14.4% (86) | +18.0% (118) | +16.5% ± 14.8% | +1.1 | +7.1% | +6.1% | no |
| M2 | Game spread | 99 | -0.9% (10) | +9.0% (89) | +8.0% ± 26.7% | +0.3 | +7.2% | -1.5% | too few |

**EV vs. close** compares your price with Pinnacle's last price. It is far less noisy than ROI. Near zero or negative means Pinnacle moved to your book's side, so there was no edge. It cannot spot a frozen or wrong price at your book; the price-age and one-book-off rows below are the check for that.
PROMISING = 100+ bets, both halves profitable, z 1.5+, positive vs. close. STRONG = the same with z 2.5+.

## Main rule breakdown

| Split | Bets | ROI ± SE | EV vs. close |
|---|---|---|---|
| DraftKings | 124 | +19.1% ± 10.4% | +4.4% |
| FanDuel | 52 | +24.9% ± 17.8% | +4.0% |
| BetMGM | 0 | - ± - | - |
| bet365 | 0 | - ± - | - |
| Caesars | 0 | - ± - | - |
| theScore | 0 | - ± - | - |
| Fanatics | 0 | - ± - | - |
| ATP | 81 | +12.7% ± 12.8% | +3.7% |
| WTA | 95 | +27.7% ± 12.8% | +4.8% |
| Another of your books also at fair or better | 20 | +13.9% ± 24.6% | +5.5% |
| Only one book off (likelier a bad price) | 156 | +21.7% ± 9.7% | +4.1% |
| Price under 1 hour old | 106 | +20.0% ± 12.0% | +4.4% |
| Price 1-6 hours old | 36 | +24.1% ± 23.7% | +4.1% |
| Price 6+ hours old | 34 | +19.8% ± 13.7% | +4.0% |
| Underdog price (over 2.00) | 51 | +47.2% ± 23.8% | +5.3% |
| Favorite price (2.00 or less) | 125 | +10.0% ± 7.4% | +3.9% |

## Is Pinnacle's fair price accurate? (at the close)

| Market | Side | Lines | Fair | Actual |
|---|---|---|---|---|
| Moneyline | Favored side | 4,067 | 68.7% | 68.1% |
| Total sets | Over | 4,430 | 37.0% | 37.3% |
| Set spread | Favored side | 8,594 | 72.0% | 71.6% |
| Total games | Over | 30,647 | 50.9% | 50.1% |
| Game spread | Favored side | 30,575 | 62.1% | 61.5% |

## Situational signals (moneyline, after the sharp close)

| Signal (player 1 minus player 2) | Matches | Jan-Jun z | Jul-Dec z |
|---|---|---|---|
| Hours on court, last 3 days | 2108 | +0.7 | +0.9 |
| Back after 21+ days off | 684 | -0.9 | -1.8 |
| Retired in last match | 92 | -2.2 | -0.2 |
| First match after a surface change | 506 | -0.8 | -0.9 |
| Qualifier in an early round | 491 | +1.3 | -0.9 |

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
| Sharp lines dropped as inconsistent | 16 |
| Set spread direction | error 1.0% as used, 37.4% if flipped  |
| Game spread direction | error 1.1% as used, 30.5% if flipped  |
| Serve model vs. Pinnacle, Game spread | off by 1.1% on average |
| Serve model vs. Pinnacle, Total sets | off by 1.3% on average |
| Serve model vs. Pinnacle, Set spread | off by 1.0% on average |
| Serve model vs. Pinnacle, Total games | off by 0.5% on average |
| Form swing fitted, ATP best of 3 | 3.5% of serve points |
| Form swing fitted, ATP best of 5 | 3.0% of serve points |
| Form swing fitted, WTA best of 3 | 4.0% of serve points |
| DraftKings: matches with prices | 92% |
| FanDuel: matches with prices | 86% |
| BetMGM: matches with prices | 0% |
| bet365: matches with prices | 0% |
| Caesars: matches with prices | 0% |
| theScore: matches with prices | 0% |
| Fanatics: matches with prices | 0% |

**Next:** send Claude this whole page. The bets are in `reports/backtest_bets.csv`.
