# Tennis-Edge (ATP + WTA)

**Phase 0: data check.** Answers one question before anything bigger is built: is there enough free data to backtest total sets, set spreads, total games and game spreads against a sharp price?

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

## Verdict
| Verdict | Rule (per market) |
|---|---|
| GO | Sharp price on 60%+ of matches, and 2+ of your books on the same line in 50%+ |
| PARTIAL | Sharp price on 30%+, and any of your books on the same line in 30%+ |
| NO | Anything less |

GO means "testable", not "profitable".

## Troubleshooting
| Message | Fix |
|---|---|
| `no key found` | The secret must be named exactly `ODDSPAPI_KEY` |
| `rejected the key` | Paste the key again, with no spaces |
| `Save report` fails (403) | Redo step 6 |
| Anything else | Send Claude the last 15 lines of the red step |

Raw odds and match files are never saved to the repo, because the data terms do not allow redistribution. Personal, non-commercial use only. Not financial advice.

Offline test (fake prices): `python tests/mock_api.py`
