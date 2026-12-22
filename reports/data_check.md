# Tennis-Edge data check

Run Dec 22, 2026 01:21 UTC. 64 sampled matches. About 9 of 250 monthly requests used.

## Verdict: GO: build the backtest for Total games

Sharp anchor: **pinnacle**

| Market | Verdict | Sharp has it | Any of your books on the same line | Books at 50%+ |
|---|---|---|---|---|
| Moneyline | **GO** | 91% | 91% | 5 |
| Total sets | **PARTIAL** | 89% | 72% | 0 |
| Set spread | **PARTIAL** | 91% | 58% | 1 |
| Total games | **GO** | 89% | 84% | 2 |
| Game spread | **PARTIAL** | 91% | 61% | 0 |

GO = sharp price on 60%+ of matches and 2+ of your books on the same line in 50%+. All counts are two-sided prices still on the board at match start.

## Coverage by book (share of matches with a two-sided pre-match price)

| Book | API reply | Moneyline | Total sets | Set spread | Total games | Game spread |
|---|---|---|---|---|---|---|
| DraftKings | 200 | 91% | 38% | 58% | 89% | 38% |
| FanDuel | 200/404 | 67% | 31% | 0% | 78% | 53% |
| BetMGM | 200 | 92% | 0% | 23% | 23% | 22% |
| bet365 | 200/404 | 48% | 0% | 0% | 31% | 28% |
| Caesars | 200 | 64% | 0% | 0% | 22% | 22% |
| theScore | 200/404 | 72% | 19% | 25% | 27% | 25% |
| Fanatics | 200 | 48% | 30% | 0% | 25% | 0% |
| pinnacle | 200 | 91% | 89% | 91% | 89% | 91% |
| pinnacle+30 | 200 | - | - | - | - | - |
| betfair-ex | 400 | - | - | - | - | - |

## Average hold (the book's cut)

| Book | Moneyline | Total sets | Set spread | Total games | Game spread |
|---|---|---|---|---|---|
| DraftKings | 4.8% | 7.5% | 6.7% | 8.7% | 8.5% |
| FanDuel | 4.9% | 7.2% | - | 7.2% | 7.1% |
| BetMGM | 6.4% | - | 6.6% | 6.9% | 6.7% |
| bet365 | 5.9% | - | - | 8.3% | 8.0% |
| Caesars | 5.9% | - | - | 6.8% | 6.8% |
| theScore | 5.6% | 7.5% | 6.8% | 6.7% | 6.7% |
| Fanatics | 6.2% | 7.5% | - | 7.4% | - |
| pinnacle | 3.0% | 3.5% | 3.4% | 4.2% | 4.1% |

## ATP vs. WTA (matches with a sharp price)

| Tour | Sampled | Moneyline | Total sets | Set spread | Total games | Game spread |
|---|---|---|---|---|---|---|
| ATP | 32 | 91% | 88% | 91% | 88% | 91% |
| WTA | 32 | 91% | 91% | 91% | 91% | 91% |

## Preview: your books vs. the sharp fair price

**Not a backtest.** It ignores results and is a small sample. It only shows whether gaps exist to test.

| Market | Sides compared | Best of your books is 2%+ above fair | 5%+ above fair (often a bad price) |
|---|---|---|---|
| Moneyline | 116 | 12 | 3 |
| Total sets | 100 | 4 | 0 |
| Set spread | 160 | 4 | 1 |
| Total games | 470 | 29 | 16 |
| Game spread | 278 | 29 | 15 |

## Data health

| Check | Result |
|---|---|
| Actual start time known | 100% of matches (low = some "closing" prices may be in-play or early) |
| First price seen | 39 hours before the match (median) |
| Market families not found | none |
| Finished singles, 9 days from 2026-01-19 | ATP 106, WTA 106 |
| Finished singles, 9 days from 2026-02-16 | ATP 162, WTA 101 |
| Finished singles, 9 days from 2026-03-09 | ATP 62, WTA 70 |
| Finished singles, 9 days from 2026-04-20 | ATP 124, WTA 126 |
| Finished singles, 9 days from 2026-05-25 | ATP 102, WTA 102 |
| Finished singles, 9 days from 2026-06-15 | ATP 178, WTA 191 |
| Finished singles, 9 days from 2026-08-31 | ATP 100, WTA 104 |
| Finished singles, 9 days from 2026-10-12 | ATP 90, WTA 119 |
| TennisMyLife ATP 2026 | ✅ 2,830 matches, latest event Nov 29, 2026, serve stats on 98%, joined to odds 112/150 |
| TennisMyLife WTA 2026 | ✅ 2,592 matches, latest event Nov 22, 2026, serve stats on 99%, joined to odds 109/150 |
| tennis-data.co.uk ATP 2025 | ❌ HTTP 403 |
| tennis-data.co.uk ATP 2026 | ❌ HTTP 403 |
| tennis-data.co.uk WTA 2025 | ❌ HTTP 403 |
| tennis-data.co.uk WTA 2026 | ❌ HTTP 403 |

**Next:** send Claude this whole page.
