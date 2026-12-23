# Tennis-Edge (ATP + WTA)

**Status: shelved, with a hands-off 2027 retest.** The 2026 backtest did not prove an edge (main rule: 436 bets, +6.7% ± 5.5%, z 1.2). There is no site and nothing to bet.

## Monthly retest
On the 8th of each month, *Monthly retest* pulls last month's stored odds, applies the frozen 2026 rules to the new matches, and updates `reports/retest.md`. It takes up to about 2 hours and 6 of the 250 monthly OddsPapi requests.

**Setup (about 5 minutes)**
1. Upload `retest.py` into the `scripts` folder, and replace `README.md`.
2. Add file → Create new file → `.github/workflows/retest.yml` → paste the contents of `retest.yml` → Commit.
3. Actions → Monthly retest → Run workflow. It should finish in about a minute and say *TOO EARLY*.
4. Optional: add a `DISCORD_WEBHOOK_URL` secret for a short monthly message.

**When to look:** after the January 8, 2028 run, which completes the season.

| Final verdict | Meaning |
|---|---|
| REVISIT | 100+ new bets, profitable, positive vs. Pinnacle's close, both-season z 1.5+. Consider a paper-trading site |
| UNCLEAR | Profitable, but both-season z under 1.5 |
| STOP | The main rule lost money on new matches |

| Problem | Fix |
|---|---|
| A month's run fails | Run it again. It catches up on every missed month by itself |
| GitHub emails that the schedule was disabled | Actions → Monthly retest → Enable workflow |
| `TennisMyLife ... file did not download` on every try | The 2027 file may have a different name. Tell Claude |

---

# How the 2026 backtest was run

**Phase 1: 2026 season backtest.** Do your seven books' prices beat Pinnacle's fair price, and would betting those gaps have paid?

## Upgrade from the data check (about 5 minutes)
1. **Upload:** Add file → Upload files → drag in `README.md` and the `scripts` and `tests` folders → Commit.
2. **Workflow:** Add file → Create new file → name it `.github/workflows/backtest.yml` → paste the contents of `backtest.yml` → Commit.
3. **Run:** Actions → **Backtest** → Run workflow, leaving *chain* at 0.
4. **Wait:** the pull takes roughly 15 hours because OddsPapi allows one call every 3 seconds. It restarts itself every 5 hours, so your computer can be off.
5. **Read:** open `reports/backtest.md`. When it says **Pull complete**, send the whole page to Claude, plus `reports/backtest_bets.csv`.

The key, secret and permission from the data check carry over. It uses about 40 more of your 250 monthly requests.

## How it works
1. Lists every finished 2026 ATP/WTA singles match and joins it to its result (TennisMyLife).
2. Saves each book's price 12 hours, 2 hours and 15 minutes before the actual start, and at the start.
3. Removes Pinnacle's vig to get a fair price for every line it posts.
4. For lines Pinnacle does not post, a serve model fitted to Pinnacle's moneyline and total supplies the fair price. It allows for day-to-day form swings, sized from Pinnacle's prices and never from results.
5. Bets the gaps by the rules below and grades them.

## Rules (fixed before any real result was seen)
| Rule | Fair price | Placed | Min EV |
|---|---|---|---|
| **R1 (main)** | Pinnacle, same line | 15 min before | 3% |
| R2 / R3 | Pinnacle, same line | 15 min before | 2% / 5% |
| R4 | Pinnacle, same line | 2 hours before | 3% |
| M1 / M2 | Serve model, other lines | 15 min before | 3% / 5% |

Flat 1u, best price across your books, one bet per match per market. Gaps over 10% are skipped as bad prices.

| Verdict | Meaning |
|---|---|
| STRONG | 100+ bets, both halves of the season profitable, positive vs. Pinnacle's close, z 2.5+ |
| PROMISING | Same, with z 1.5+ |
| no | Anything less |

One season cannot prove an edge. The best outcome is a paper-trading candidate. With about 30 rule and market combinations, one or two will look good by luck, so R1 matters most.

## Known limits
- **Retirements:** all markets except moneyline are treated as void. Moneyline uses published rules for DraftKings, FanDuel and BetMGM, which may have changed; the other books are treated as refunds.
- **Timing:** bets are placed 15 minutes before the *actual* start, which you can only estimate in real life.
- **Limits and line changes** at your books are not modeled.

## Troubleshooting
| Problem | Fix |
|---|---|
| It stops before *Pull complete* and does not restart | Run the workflow again. Pulled odds are kept for 7 days |
| `CONFLICT` or `Could not apply` in *Save report* | Fixed Dec 22, 2026. Replace `.github/workflows/backtest.yml` with the current version and run again; saved odds are reused |
| `OddsPapi stopped answering` | Wait a few hours, then run it again |
| `Continue the pull` step fails (403) | Settings → Actions → General → Read and write → Save, then run it again |
| `unknown side names` or anything else | Send Claude the last 15 lines of the red step |

Raw odds and match files stay in GitHub's Actions cache and are never committed, because the data terms do not allow redistribution. Personal, non-commercial use only. Not financial advice.

Offline tests on simulated tennis: `python tests/mock_backtest.py edge`, `python tests/mock_backtest.py none`, `python tests/test_signals.py`, `python tests/mock_api.py`.

---

# Phase 0: data check (done Dec 21, 2026: GO for total games)

## Setup (about 10 minutes)
1. **Key:** sign up at oddspapi.io (free plan) and copy your API key.
2. **Repo:** GitHub → New repository → `Tennis-Edge` → **Public** → Create.
3. **Upload:** Add file → Upload files → drag in `README.md`, `requirements.txt`, and the `scripts` and `tests` folders → Commit.
4. **Workflow:** Add file → Create new file → name it `.github/workflows/data-check.yml` → paste the contents of `data-check.yml` → Commit.
5. **Secret:** Settings → Secrets and variables → Actions → New repository secret → name `ODDSPAPI_KEY` → paste the key.
6. **Permission:** Settings → Actions → General → Workflow permissions → Read and write → Save.
7. **Run:** Actions → Data check → Run workflow (about 15 minutes).
8. **Read:** open `reports/data_check.md` and send the whole page to Claude.

## What it does
- Samples up to 64 finished 2026 matches: 8 windows across the season, 4 ATP + 4 WTA each.
- Finds which of your 7 books, and which sharp source, the free plan returns.
- Takes the last price before each match and measures coverage, line overlap with the sharp source, and hold.
- Checks TennisMyLife (results, serve stats) and tennis-data.co.uk (moneyline history), and whether names join to the odds.

Uses about 10 of the 250 free monthly requests. Each run uses about 10 more.

