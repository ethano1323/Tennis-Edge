"""Tennis-Edge 2027 retest. Once a month: pull last month's stored odds, apply the FROZEN 2026 rules, update reports/retest.md.

Nothing here is tuned. Rules R1-R4 come from backtest.py; engine settings and the 2026 baseline are constants below.
Only the bets each rule would have made are saved. Raw odds and match files are never committed.
"""
import io, json, os, random, time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import data_check as dc
from data_check import MY_BOOKS, TENNIS, UTC, api, stop, ts
from pull import PASSES, compact, join, load_markets
from backtest import RULES, bets_for, fair_tables, main_lines, pc, stats
from engine import Engine

YEAR = int(os.environ.get("RETEST_YEAR", "2027"))
NOW = datetime.fromisoformat(os.environ["RETEST_NOW"]) if os.environ.get("RETEST_NOW") else datetime.now(UTC)
C, OUT = Path(os.environ.get("CACHE_DIR", "cache")), Path(os.environ.get("REPORT_DIR", "reports"))
BUDGET = float(os.environ.get("TIME_BUDGET_MIN", "320")) * 60
T0 = time.time()
FORM = {("ATP", 3): .035, ("ATP", 5): .03, ("WTA", 3): .04}           # fitted on 2026, frozen
TRACK = ["R1 (main)", "R2", "R3", "R4"]
BASE = {"R1 (main)": (436, 0.06701, 0.05483), "R2": (762, 0.07228, 0.04185), "R3": (156, 0.08722, 0.09582), "R4": (319, 0.00409, 0.06392)}   # 2026: bets, ROI, standard error
# Ideas found by looking at 2026 results. 2027 is their first fair test.
LEADS = {
    "R1, realistic bets": lambda d: d[(d.rule == "R1 (main)") & d.held.astype(bool) & (d.age < 360) & (d.sharp_age < 60)],
    "R1 without bet365": lambda d: d[(d.rule == "R1 (main)") & (d.book != "bet365")],
    "R2 set spreads only": lambda d: d[(d.rule == "R2") & (d.market == "Set spread")],
}
S = OUT / "retest"


def months_due(done):
    out = []
    for m in range(1, 13):
        a = datetime(YEAR, m, 1, tzinfo=UTC)
        b = datetime(YEAR + (m == 12), m % 12 + 1, 1, tzinfo=UTC)
        if b + timedelta(days=5) <= NOW and f"{YEAR}-{m:02d}" not in done:
            out.append((f"{YEAR}-{m:02d}", a, b))
    return out


def fixtures(a, b):
    out, d = {}, a
    while d < b:
        e = min(d + timedelta(days=9), b)
        st, js = api("fixtures", sportId=TENNIS, statusId=2, **{"from": d.strftime("%Y-%m-%dT00:00:00Z"), "to": e.strftime("%Y-%m-%dT00:00:00Z")})
        if not isinstance(js, list):
            stop(f"OddsPapi's match list did not load (HTTP {st}). Run the workflow again later." if st != 429 else
                 "OddsPapi's monthly request limit is used up. Run the workflow again after it resets.")
        for f in js:
            if f.get("categoryName") in ("ATP", "WTA") and "double" not in str(f.get("tournamentName", "")).lower() and "/" not in str(f.get("participant1Name", "")):
                out[f["fixtureId"]] = f
        d = e
    return list(out.values())


def results():
    fr = []
    for tour, name in (("ATP", f"{YEAR}.csv"), ("WTA", f"{YEAR}_wta.csv")):
        raw, note = dc.get(f"{dc.TML}/{name}")
        if not raw:
            stop(f"TennisMyLife's {tour} {YEAR} file did not download ({note}). Run again later; if it keeps failing, tell Claude.")
        d = pd.read_csv(io.BytesIO(raw), low_memory=False); d["tour"] = tour; fr.append(d)
    d = pd.concat(fr, ignore_index=True)
    d["day"] = pd.to_datetime(d.tourney_date.astype(str).str[:8], format="%Y%m%d", errors="coerce")
    return d[d.day.notna() & (d.tourney_level.astype(str) != "D")].reset_index(drop=True)


def pull(key, m, mk):
    """Resumes within a run or from the workflow cache."""
    path, done, odds = C / f"retest_{key}.jsonl", set(), {}
    if path.exists():
        for ln in path.read_text().splitlines():
            try: r = json.loads(ln)
            except ValueError: continue
            done.add((r["fx"], r["pass"])); odds.setdefault(r["fx"], {}).update(r["books"])
    todo = list(m[["fx", "start"]].itertuples(index=False)); random.Random(11).shuffle(todo); bad = 0
    with open(path, "a") as f:
        for pi, books in enumerate(PASSES):
            for r in todo:
                if (r.fx, pi) in done or (pi and not odds.get(r.fx, {}).get("pinnacle")): continue
                if time.time() - T0 > BUDGET:
                    stop(f"ran out of time on {key}. Progress is kept for 7 days; run the workflow again.")
                st, js = api("historical-odds", quota=False, fixtureId=r.fx, bookmakers=",".join(books))
                if st not in (200, 404):
                    bad += 1
                    if bad >= 8: stop(f"OddsPapi stopped answering (HTTP {st}). Progress is kept for 7 days; run the workflow again later.")
                    continue
                bad = 0; b = compact(js, mk, ts(r.start)); odds.setdefault(r.fx, {}).update(b)
                f.write(json.dumps({"fx": r.fx, "pass": pi, "books": b}, separators=(",", ":")) + "\n")
            print(f"  {key}: pass {pi + 1} of 3 done, {(time.time() - T0) / 60:.0f} min", flush=True)
    return odds


_eng = {}


def clean(mk, m, fair):
    """Same safety check as the backtest: drop a sharp line that disagrees with the serve model by over 20 points."""
    n = 0
    for r in m.itertuples():
        k = (r.tour, r.bo)
        if k not in _eng: _eng[k] = Engine(FORM.get(k, .035))
        e = _eng[k]
        for off, src in ((15, 15), (0, 0)):
            f = fair[(r.fx, off)]; x = main_lines(mk, f)
            if not x: continue
            a, b, er = e.fit(r.bo, *x)
            if er >= .15: continue
            for mid in list(f):
                fam, line = mk[mid][:2]
                if fam != "Moneyline" and abs(float(e.interp(e.cond(r.bo, fam, line), np.array(a), np.array(b))) - f[mid]) > .20:
                    del f[mid]; n += 1
    return n


def run_month(key, a, b, res, mk):
    fx = fixtures(a, b)
    m, why, _ = join(fx, res) if fx else (pd.DataFrame(), {}, None)
    print(f"{key}: {len(fx)} finished singles, {len(m)} joined to results")
    for t in ("ATP", "WTA"):
        n = sum(f["categoryName"] == t for f in fx); j = int((m.tour == t).sum()) if len(m) else 0
        if n >= 40 and j < .3 * n:
            stop(f"only {j} of {n} {t} matches in {key} have results yet. The results file is probably behind; run again in a few days.")
    if not len(m): return pd.DataFrame(), {"listed": len(fx), "joined": 0, "sharp": 0, "dropped_lines": 0}
    joined = len(m); odds = pull(key, m, mk)
    m = m[m.fx.map(lambda f: bool(odds.get(f, {}).get("pinnacle")))].reset_index(drop=True)
    info = {"listed": len(fx), "joined": joined, "sharp": len(m), "dropped_lines": 0}
    if not len(m): return pd.DataFrame(), info
    m["start"] = pd.to_datetime(m.start, utc=True, format="ISO8601")
    fair = fair_tables(mk, m, odds); info["dropped_lines"] = clean(mk, m, fair)
    got = [x for x in (bets_for(k, mk, m, odds, fair, None) for k in TRACK) if len(x)]
    return (pd.concat(got, ignore_index=True) if got else pd.DataFrame()), info


def pooled(n1, r1, s1, n2, r2, s2):
    if not n2 or np.isnan(r2): return n1, r1, s1, r1 / s1
    n = n1 + n2; r = (n1 * r1 + n2 * r2) / n; s = np.hypot(n1 * s1, n2 * s2) / n
    return n, r, s, r / s


def verdict(n, roi, z_all, close, finished):
    if n < 100: return f"TOO EARLY ({n} of 100 bets needed)"
    if not finished: tag = "SO FAR: "
    else: tag = ""
    if roi <= 0: return tag + "STOP: the main rule lost money on new matches"
    if z_all >= 2.5 and close > 0: return tag + "REVISIT: strong across both seasons"
    if z_all >= 1.5 and close > 0: return tag + "REVISIT: held up on new matches"
    return tag + "UNCLEAR: profitable, but not enough evidence"


def write(state, bets):
    done = sorted(state["months"]); finished = f"{YEAR}-12" in done
    d = bets if len(bets) else pd.DataFrame(columns=["rule", "result", "pnl", "fx", "ev", "fair", "close_ev", "book", "market", "held", "age", "sharp_age", "tour", "date"])
    r1 = d[d.rule == "R1 (main)"]; n, roi, se, z = stats(r1); b = BASE["R1 (main)"]
    P = pooled(*b, n, roi, se); v = verdict(n, roi, P[3], r1.close_ev.astype(float).mean() if len(r1) else np.nan, finished)
    L = [f"# Tennis-Edge {YEAR} retest", "", f"Updated {NOW:%b %d, %Y}. Months done: {', '.join(done) or 'none yet'}. "
         f"{sum(x['sharp'] for x in state['months'].values()):,} matches with Pinnacle prices.", "", f"## Verdict: {v}", "",
         "Rules are frozen from the 2026 backtest. No bets are placed; this only checks what the rules would have done.", "",
         f"## {YEAR} vs. 2026", "", f"| Rule | 2026 ROI (bets) | {YEAR} bets | {YEAR} ROI ± SE | {YEAR} EV vs. close | Both seasons ROI | Both seasons z |", "|---|---|---|---|---|---|---|"]
    for k in TRACK:
        x = d[d.rule == k]; s = stats(x); p = pooled(*BASE[k], *s[:3])
        L.append(f"| {'**' + k + '**' if k.startswith('R1') else k} | {pc(BASE[k][1])} ({BASE[k][0]}) | {s[0]} | {pc(s[1])} ± {pc(s[2], '')} | "
                 f"{pc(x.close_ev.astype(float).mean()) if len(x) else '-'} | {pc(p[1])} | {p[3]:+.1f} |")
    L += ["", "R1: 3%+ edge, 15 minutes before. R2: 2%+. R3: 5%+. R4: 3%+, 2 hours before. Flat 1u, best of your 7 books, gaps over 10% skipped.", ""]
    g = r1[r1.result.notna()]
    if len(g):
        L += ["## Main rule: skill or luck?", "", "| Check | Result |", "|---|---|", f"| Wins vs. expected | {g.result.astype(float).sum():.0f} vs. {g.fair.sum():.1f} |",
              f"| ROI you could plan on (average edge) | {pc(g.ev.mean())} |", f"| Price still there at the start | {g.held.astype(bool).mean():.0%} of bets |", ""]
    L += [f"## Leads from 2026 (first fair test)", "", f"These were spotted after seeing 2026 results, so only {YEAR} counts. A lead needs 100+ bets and z 2.5+.", "",
          f"| Lead | {YEAR} bets | ROI ± SE | z |", "|---|---|---|---|"]
    for k, f in LEADS.items():
        s = stats(f(d)) if len(d) else (0, np.nan, np.nan, np.nan)
        L.append(f"| {k} | {s[0]} | {pc(s[1])} ± {pc(s[2], '')} | {'-' if np.isnan(s[3]) else f'{s[3]:+.1f}'} |")
    L += ["", "## By month", "", "| Month | Matches listed | With Pinnacle prices | R1 bets | R1 ROI |", "|---|---|---|---|---|"]
    for k in done:
        x = r1[r1.date.astype(str).str[:7] == k]; s = stats(x)
        L.append(f"| {k} | {state['months'][k]['listed']:,} | {state['months'][k]['sharp']:,} | {s[0]} | {pc(s[1])} |")
    L += ["", "## What the verdict means", "", "| Verdict | Meaning |", "|---|---|", "| REVISIT | 100+ new bets, profitable, positive vs. Pinnacle's close, both-season z 1.5+. Ask Claude about a paper-trading site |",
          "| UNCLEAR | Profitable, but both-season z is under 1.5 |", "| STOP | The main rule lost money on new matches |", "",
          f"Judge it after the season ends. {'The season is complete: send this page to Claude.' if finished else 'Monthly swings are mostly luck.'}"]
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "retest.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L)); return v, r1


def discord(v, r1, new):
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not url or not new: return
    s = stats(r1)
    try:
        requests.post(url, json={"content": f"🎾 **Tennis retest** {', '.join(new)} added\n{v}\nMain rule: {s[0]} bets, ROI {pc(s[1])}"}, timeout=20)
    except requests.RequestException as e:
        print(f"Discord message failed ({type(e).__name__})")


def main():
    if not dc.KEY: stop("no key found. Add the ODDSPAPI_KEY secret.")
    C.mkdir(exist_ok=True); S.mkdir(parents=True, exist_ok=True)
    state = json.loads((S / "state.json").read_text()) if (S / "state.json").exists() else {"months": {}}
    bets = pd.read_csv(S / "bets.csv") if (S / "bets.csv").exists() else pd.DataFrame()
    due, new = months_due(state["months"]), []
    if due:
        (C / "markets.json").unlink(missing_ok=True)                 # refresh the market list each month
        mk, res = load_markets(), results()
        for key, a, b in due:
            x, info = run_month(key, a, b, res, mk)
            if len(x): bets = pd.concat([bets, x.round(4)], ignore_index=True)
            state["months"][key] = info; new.append(key)
            # Save after every month, so a later failure cannot lose it.
            if len(bets): bets.to_csv(S / "bets.csv", index=False)
            (S / "state.json").write_text(json.dumps(state, indent=1)); write(state, pd.read_csv(S / "bets.csv") if len(bets) else bets)
    else:
        print("Nothing new to test yet.")
    v, r1 = write(state, pd.read_csv(S / "bets.csv") if (S / "bets.csv").exists() else bets)
    discord(v, r1, new); print(f"OddsPapi requests used this run: {dc.requests_used}")


if __name__ == "__main__":
    main()
