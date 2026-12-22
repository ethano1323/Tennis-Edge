"""Phase 1, step 2: do your books' prices beat the sharp fair price, and does it pay? Writes reports/backtest.md."""
import json, os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from data_check import MY_BOOKS, no_vig
from engine import Engine

C, OUT = Path(os.environ.get("CACHE_DIR", "cache")), Path(os.environ.get("REPORT_DIR", "reports"))
FAMS = ["Moneyline", "Total sets", "Set spread", "Total games", "Game spread"]
OFF = {720: 0, 120: 1, 15: 2, 0: 3}
SPLIT = pd.Timestamp("2026-07-01", tz="UTC")
CAP = .10                                # bigger gaps are treated as bad prices
# ---- RULES, fixed before any real result was seen ----
# name: (source of the fair price, minutes before start, minimum EV)
RULES = {"R1 (main)": ("sharp", 15, .03), "R2": ("sharp", 15, .02), "R3": ("sharp", 15, .05), "R4": ("sharp", 120, .03),
         "M1": ("model", 15, .03), "M2": ("model", 15, .05)}
# Moneyline retirement rules: set1 = action after one set; loser_void = losing ticket refunded; full = refund.
# Unconfirmed books use "full", which neither helps nor hurts.
ML_RET = {"fanduel": "set1", "betmgm": "set1", "draftkings": "dk"}
lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
sig = lambda x: 1 / (1 + np.exp(-x))


def settle(m, fam, line, side, book):
    """1 win, 0 loss, None = void or push."""
    if fam == "Moneyline":
        win = m.p1won == (side == 0)
        if m.ret:
            rule = ML_RET.get(book, "full")
            if rule == "dk": rule = "loser_void" if m.tour == "ATP" else "full"
            if not m.set1 or rule == "full" or (rule == "loser_void" and not win): return None
        return int(win)
    if m.ret: return None
    v = {"Total sets": m.s1 + m.s2 - line, "Total games": m.g1 + m.g2 - line,
         "Set spread": m.s1 - m.s2 + line, "Game spread": m.g1 - m.g2 + line}[fam]
    return None if v == 0 else int((v > 0) == (side == 0))


def load():
    mk = json.loads((C / "mk.json").read_text())
    m = pd.read_csv(C / "matches.csv"); m["start"] = pd.to_datetime(m.start, utc=True, format="ISO8601")
    odds = defaultdict(dict)
    for ln in open(C / "odds.jsonl"):
        r = json.loads(ln); odds[r["fx"]].update(r["books"])
    return mk, m[m.fx.isin([k for k, v in odds.items() if v.get("pinnacle")])].reset_index(drop=True), odds


def two(sides, off):
    a, b = sides[0][OFF[off]], sides[1][OFF[off]]
    return (a[0], b[0], a[1], b[1]) if a and b else None


def main_lines(mk, f):
    """Fair moneyline plus the total closest to 50/50."""
    ml = [p for k, p in f.items() if mk[k][0] == "Moneyline"]
    tot = [(abs(p - .5), mk[k][1], p) for k, p in f.items() if mk[k][0] == "Total games" and (2 * mk[k][1]) % 1 == 0]
    return (ml[0], min(tot)[1], min(tot)[2]) if ml and tot and min(tot)[0] < .2 else None


def fair_tables(mk, m, odds):
    """Sharp fair price of side 1, per match and time."""
    fair = {}
    for r in m.itertuples():
        pin = odds[r.fx]["pinnacle"]
        for off in OFF:
            f = {}
            for mid, sides in pin.items():
                t = two(sides, off)
                if t and 1/t[0] + 1/t[1] > 1:
                    f[mid] = no_vig(t[0], t[1])[0]
            fair[(r.fx, off)] = f
    return fair


def choose_engines(mk, m, fair):
    """Per tour and format, pick the form swing whose total-sets prices best match the sharp ones."""
    grid, out, sds = {sd: Engine(sd) for sd in (0, .02, .03, .035, .04, .045, .05, .055, .06)}, {}, {}
    for key, g in m.groupby(["tour", "bo"]):
        g = g.sample(min(200, len(g)), random_state=5); e = {}
        for sd, eng in grid.items():
            v = []
            for r in g.itertuples():
                f = fair[(r.fx, 15)]; x = main_lines(mk, f)
                ts_ = [(mk[k][1], p) for k, p in f.items() if mk[k][0] == "Total sets"]
                if x and ts_:
                    a, b, er = eng.fit(r.bo, *x)
                    v += [abs(float(eng.interp(eng.cond(r.bo, "Total sets", ln), np.array(a), np.array(b))) - p) for ln, p in ts_]
            e[sd] = np.mean(v) if len(v) >= 10 else 9
        sds[key] = min(e, key=e.get) if min(e.values()) < 9 else .045
        out[key] = grid[sds[key]]
    return out, sds


def fit_all(mk, m, fair, engs):
    fit = {}
    for r in m.itertuples():
        for off in (0, 15, 120):
            x = main_lines(mk, fair[(r.fx, off)])
            if x:
                a, b, e = engs[(r.tour, r.bo)].fit(r.bo, *x)
                if e < .15: fit[(r.fx, off)] = (a, b)
    return fit


def bets_for(rule, mk, m, odds, fair, model):
    src, off, thr = RULES[rule]
    out = []
    for r in m.itertuples():
        best, okay = {}, defaultdict(set)
        F = fair[(r.fx, off)]
        for book in MY_BOOKS:
            for mid, sides in odds[r.fx].get(book, {}).items():
                t = two(sides, off)
                if not t or 1/t[0] + 1/t[1] < 1: continue
                fam, line = mk[mid][0], mk[mid][1]
                if src == "sharp": p = F.get(mid)
                else: p = None if mid in F else model(r, off, fam, line)
                if p is None: continue
                for s, pp in ((0, p), (1, 1 - p)):
                    ev = pp * t[s] - 1
                    if ev >= 0: okay[(fam, s)].add(book)
                    if thr <= ev <= CAP and ev > best.get(fam, (0,))[0]:
                        end = sides[s][OFF[0]]
                        pin = odds[r.fx]["pinnacle"].get(mid) if src == "sharp" else None
                        best[fam] = (ev, book, mid, line, s, t[s], t[2 + s], pp, bool(end and end[0] >= t[s] - 1e-6),
                                     max(x[OFF[off]][1] for x in pin) if pin else np.nan)
        for fam, (ev, book, mid, line, s, price, age, pp, held, sharp_age) in best.items():
            res = settle(r, fam, line, s, book)
            c = fair[(r.fx, 0)].get(mid)
            if c is None and src == "model": c = model(r, 0, fam, line)
            out.append(dict(rule=rule, fx=r.fx, date=r.start, tour=r.tour, event=r.event, p1=r.p1, p2=r.p2, market=fam,
                            side=("P1", "P2")[s] if fam in ("Moneyline", "Set spread", "Game spread") else ("Over", "Under")[s],
                            line=-line if s == 1 and "spread" in fam else line, book=book, price=price, fair=pp, ev=ev, age=age, sharp_age=sharp_age, held=held, backed=len(okay[(fam, s)]) > 1, result=res,
                            pnl=0. if res is None else price - 1 if res else -1.,
                            close_ev=None if c is None else (c if s == 0 else 1 - c) * price - 1))
    return pd.DataFrame(out)


def stats(d):
    """Bets, ROI, standard error (clustered by match), z."""
    d = d[d.result.notna()]
    if len(d) < 2: return len(d), np.nan, np.nan, np.nan
    roi = d.pnl.mean()
    g = (d.pnl - roi).groupby(d.fx).sum()
    se = np.sqrt((g**2).sum()) / len(d)
    return len(d), roi, se, roi / se if se else np.nan


pc = lambda x, s="+": "-" if x is None or np.isnan(x) else f"{x:{s}.1%}"


zf = lambda z: "too few" if np.isnan(z) else f"{z:+.1f}"


def signals(m, fair, mk, res):
    """Does anything about schedule or form predict winners AFTER the sharp price is accounted for?"""
    r = m.sort_values("start").copy()
    mins = res["minutes"] if "minutes" in res else pd.Series(np.nan, index=res.index)
    hist, X, keep = defaultdict(list), [], []
    for x in r.itertuples():
        row, f = res.iloc[int(x.row)], []
        ent = (str(row.get("winner_entry")), str(row.get("loser_entry")))
        ent = ent if x.p1won else ent[::-1]
        for i, p in enumerate((x.p1, x.p2)):
            h = hist[p]; last = h[-1] if h else None
            rest = (x.start - last[0]).total_seconds() / 86400 if last else None
            f.append([sum(k[1] for k in h if (x.start - k[0]).total_seconds() < 3 * 86400) / 60,
                      float(rest is not None and rest > 21), float(bool(last and last[3])),
                      float(bool(last and last[2] != x.surface)),
                      float(ent[i] == "Q" and x.rnd in ("R128", "R64", "R32", "R56", "R48", "R96"))])
        mn = mins.iloc[int(x.row)]; mn = 95. if pd.isna(mn) else float(mn)
        for i, p in enumerate((x.p1, x.p2)):
            hist[p].append((x.start, mn, x.surface, bool(x.ret and (x.p1won != (i == 0)))))
        p = [v for k, v in fair[(x.fx, 0)].items() if mk[k][0] == "Moneyline"]
        if p and not x.ret:
            X.append(np.array(f[0]) - np.array(f[1])); keep.append((lg(p[0]), x.p1won, x.start < SPLIT))
    names = ["Hours on court, last 3 days", "Back after 21+ days off", "Retired in last match", "First match after a surface change", "Qualifier in an early round"]
    X, out = np.array(X), []
    if not len(X): return []
    o, y, h1 = (np.array(v) for v in zip(*keep)); y = y.astype(float); h1 = h1.astype(bool)
    for j, nm in enumerate(names):
        zs = []
        for mask in (h1, ~h1):
            x, b = X[mask, j], 0.
            if (x != 0).sum() < 30: zs.append((np.nan, np.nan)); continue
            for _ in range(25):
                q = sig(o[mask] + b * x); info = (x*x*q*(1-q)).sum(); b += np.clip((x*(y[mask]-q)).sum() / info, -1, 1)
            zs.append((b, b * info**.5) if info > 1e-6 else (np.nan, np.nan))
        out.append((nm, int((X[:, j] != 0).sum()), zs))
    return out


def main():
    mk, m, odds = load(); state = json.loads((C / "state.json").read_text()); jn = json.loads((C / "join.json").read_text())
    if len(m) < 30:
        print("STOPPED: fewer than 30 matches with sharp prices so far. Run the workflow again."); raise SystemExit(1)
    # Which way does a spread line point? Learn it from the sharp prices instead of assuming.
    fair = fair_tables(mk, m, odds)
    engs, sds = choose_engines(mk, m, fair); fit = fit_all(mk, m, fair, engs)
    chk = {}
    for fam in ("Set spread", "Game spread"):
        e = {1: [], -1: []}
        for r in m.itertuples():
            if (r.fx, 15) not in fit: continue
            eng = engs[(r.tour, r.bo)]
            for mid, p in fair[(r.fx, 15)].items():
                if mk[mid][0] == fam and mk[mid][1]:
                    for sg in (1, -1):
                        e[sg].append(abs(p - float(eng.interp(eng.cond(r.bo, fam, sg * mk[mid][1]), *map(np.array, fit[(r.fx, 15)])))))
        if e[1]:
            sg = 1 if np.mean(e[1]) < np.mean(e[-1]) else -1
            chk[fam] = (sg, np.mean(e[sg]), np.mean(e[-sg]))
            if sg == -1:
                for k in mk:
                    if mk[k][0] == fam: mk[k][1] = -mk[k][1]
    # Engine price for a line, with a correction fitted to sharp prices only (never to results).
    grid = {}
    def raw(r, off, fam, line):
        if (r.fx, off) not in fit: return None
        eng, k = engs[(r.tour, r.bo)], (r.tour, r.bo, fam, line)
        if k not in grid: grid[k] = eng.cond(*k[1:])
        return float(eng.interp(grid[k], *map(np.array, fit[(r.fx, off)])))
    pts, dropped = defaultdict(list), 0
    for r in m.itertuples():
        for off in OFF:
            for mid in list(fair[(r.fx, off)]):
                fam, line = mk[mid][0], mk[mid][1]
                q = raw(r, min(off, 120), fam, line)
                if q is None or fam == "Moneyline": continue
                if off in (15, 0) and abs(q - fair[(r.fx, off)][mid]) > .20:
                    del fair[(r.fx, off)][mid]; dropped += 1; continue
                if off == 15 and .03 < q < .97: pts[(r.tour, r.bo, fam)].append((lg(q), lg(fair[(r.fx, off)][mid])))
    cal, err = {}, defaultdict(list)
    for k, v in pts.items():
        x, y = np.array(v).T
        if len(x) >= 30:
            b, a = np.polyfit(x, y, 1); cal[k] = (a, b); err[k[2]] += list(np.abs(sig(a + b*x) - sig(y)))
    def model(r, off, fam, line):
        q, c = raw(r, off, fam, line), cal.get((r.tour, r.bo, fam))
        return None if q is None or c is None or not .03 < q < .97 else float(sig(c[0] + c[1] * lg(q)))
    allb = pd.concat([b for b in (bets_for(k, mk, m, odds, fair, model) for k in RULES) if len(b)] or [pd.DataFrame()], ignore_index=True)

    def line_for(d):
        h1, h2, al = stats(d[d.date < SPLIT]), stats(d[d.date >= SPLIT]), stats(d)
        ce = d.close_ev.astype(float).mean()
        ok = al[0] >= 100 and h1[1] > 0 and h2[1] > 0
        v = "**STRONG**" if ok and al[3] >= 2.5 and ce > 0 else "**PROMISING**" if ok and al[3] >= 1.5 and ce > 0 else "too few" if al[0] < 100 else "no"
        return (f"{al[0]} | {pc(h1[1])} ({h1[0]}) | {pc(h2[1])} ({h2[0]}) | {pc(al[1])} ± {pc(al[2], '')} | "
                f"{al[3]:+.1f} | {pc(d.ev.mean())} | {pc(ce)} | {v}"), v
    L, hits, main_v = [], [], "no bets"
    for k in RULES:
        d = allb[allb.rule == k] if len(allb) else allb
        if not len(d): continue
        t, v = line_for(d)
        L.append(f"| **{k}** | **All markets** | {t} |")
        if k.startswith("R1"): main_v = v
        for fam in FAMS:
            x = d[d.market == fam]
            if len(x):
                t, v = line_for(x); L.append(f"| {k} | {fam} | {t} |")
                if "PROM" in v or "STRONG" in v: hits.append(f"{k} {fam}")
    good = "PROM" in main_v or "STRONG" in main_v
    head = ("PRELIMINARY (pull not finished): " if not state["finished"] else "") + (
        f"the main rule is {main_v.strip('*')}" if good else "the main rule shows no proven edge") + (f". Side results: {', '.join(hits)}" if hits else "")
    H = ["# Tennis-Edge backtest, 2026 season", "", f"Run {datetime.now(timezone.utc):%b %d, %Y %H:%M} UTC. {len(m):,} matches with sharp prices"
         f" ({(m.tour == 'ATP').sum():,} ATP, {(m.tour == 'WTA').sum():,} WTA). {'Pull complete.' if state['finished'] else 'Pull still running.'}", "",
         f"## Verdict: {head}", "", "One season can never prove an edge; the best possible result is a paper-trading candidate.", "",
         "## Rules", "", "| Rule | Fair price from | Bet placed | Min EV |", "|---|---|---|---|"]
    H += [f"| {k} | {'Pinnacle, same line, vig removed' if s == 'sharp' else 'Serve model fitted to Pinnacle (lines Pinnacle does not post)'} | {o} min before | {t:.0%} |" for k, (s, o, t) in RULES.items()]
    H += ["", "Flat 1u, best price across your books, one bet per match per market, gaps over 10% skipped as bad prices. Retirements void every market except moneyline.", "",
          "## Results", "", "| Rule | Market | Bets | Jan-Jun ROI | Jul-Dec ROI | All ROI ± SE | z | Avg EV at bet | EV vs. close | Verdict |", "|---|---|---|---|---|---|---|---|---|---|"] + L
    H += ["", "**EV vs. close** compares your price with Pinnacle's last price. It is far less noisy than ROI. Near zero or negative means Pinnacle moved to your book's side, so there was no edge. "
          "It cannot spot a frozen or wrong price at your book; the price-age and one-book-off rows below are the check for that.",
          "PROMISING = 100+ bets, both halves profitable, z 1.5+, positive vs. close. STRONG = the same with z 2.5+.", ""]
    d = allb[allb.rule == "R1 (main)"] if len(allb) else allb
    if len(d):
        g = d[d.result.notna()]
        if len(g) > 1:
            z = (g.result.sum() - g.fair.sum()) / np.sqrt((g.fair * (1 - g.fair)).sum())
            top = g.pnl.sort_values().iloc[:-5].mean() if len(g) > 20 else np.nan
            H += ["## Skill or luck? (main rule)", "", "| Check | Result |", "|---|---|",
                  f"| Wins: actual vs. expected from Pinnacle's fair price | {g.result.sum():.0f} vs. {g.fair.sum():.1f} (z {z:+.1f}) |",
                  f"| ROI you could plan on (average EV at bet) | {pc(g.ev.mean())} |", f"| ROI you got | {pc(g.pnl.mean())} |",
                  f"| ROI without the 5 biggest wins | {pc(top)} |", "",
                  "Actual ROI far above the planned ROI is good luck, not extra edge.", ""]
        H += ["## Main rule breakdown", "", "| Split | Bets | ROI ± SE | EV vs. close |", "|---|---|---|---|"]
        cuts = [(MY_BOOKS[b], d.book == b) for b in MY_BOOKS] + [(t, d.tour == t) for t in ("ATP", "WTA")] + [
            ("Another of your books also at fair or better", d.backed), ("Only one book off (likelier a bad price)", ~d.backed), ("Same price or better still there at the start", d.held), ("Price gone or worse at the start", ~d.held),
            ("Pinnacle price under 1 hour old", d.sharp_age < 60), ("Pinnacle price 1+ hours old (gap may be fake)", d.sharp_age >= 60), ("Price under 1 hour old", d.age < 60), ("Price 1-6 hours old", (d.age >= 60) & (d.age < 360)), ("Price 6+ hours old", d.age >= 360),
            ("Underdog price (over 2.00)", d.price > 2), ("Favorite price (2.00 or less)", d.price <= 2)]
        for nm, mask in cuts:
            s = stats(d[mask]); H.append(f"| {nm} | {s[0]} | {pc(s[1])} ± {pc(s[2], '')} | {pc(d[mask].close_ev.astype(float).mean())} |")
        H.append("")
    x = allb[allb.rule == "M1"] if len(allb) else allb
    if len(x):
        H += ["## Serve-model bets (M1) by price", "", "| Price | Bets | ROI ± SE | EV vs. close |", "|---|---|---|---|"]
        for nm, mask in (("Under 1.60", x.price < 1.6), ("1.60 to 3.00", (x.price >= 1.6) & (x.price <= 3)), ("Over 3.00 (small model errors look like big edges)", x.price > 3)):
            s = stats(x[mask]); H.append(f"| {nm} | {s[0]} | {pc(s[1])} ± {pc(s[2], '')} | {pc(x[mask].close_ev.astype(float).mean())} |")
        H.append("")
    H += ["## Is Pinnacle's fair price accurate? (at the close)", "", "| Market | Side | Lines | Fair | Actual |", "|---|---|---|---|---|"]
    B = []
    for r in m.itertuples():
        for mid, p in fair[(r.fx, 0)].items():
            fam, line = mk[mid][0], mk[mid][1]
            fav = 0 if p >= .5 else 1
            s = fav if fam not in ("Total sets", "Total games") else 0
            y = settle(r, fam, line, s, "")
            if y is not None: B.append((fam, p if s == 0 else 1 - p, y))
    B = pd.DataFrame(B, columns=["f", "p", "y"])
    for fam in FAMS:
        x = B[B.f == fam]
        if len(x): H.append(f"| {fam} | {'Over' if 'Total' in fam else 'Favored side'} | {len(x):,} | {x.p.mean():.1%} | {x.y.mean():.1%} |")
    H += ["", "## Situational signals (moneyline, after the sharp close)", "", "| Signal (player 1 minus player 2) | Matches | Jan-Jun z | Jul-Dec z |", "|---|---|---|---|"]
    H += [f"| {n} | {c} | {zf(a[1])} | {zf(b[1])} |" for n, c, (a, b) in signals(m, fair, mk, pd.read_pickle(C / "results.pkl"))]
    H += ["", "A signal matters only if z has the same sign and is beyond about 2 in both halves.", "", "## Data health", "", "| Check | Result |", "|---|---|",
          f"| Finished singles listed / joined to a result | {jn['fixtures']:,} / {jn['joined']:,} |"]
    H += [f"| Dropped: {k} | {v:,} |" for k, v in jn["dropped"].items()]
    H += [f"| Most common events not joined | {', '.join(f'{a} ({b})' for a, b in jn['events'][:6])} |",
          f"| Sharp lines dropped as inconsistent | {dropped:,} |"]
    H += [f"| {k} direction | error {a:.1%} as used, {b:.1%} if flipped {'(line sign was reversed)' if s < 0 else ''} |" for k, (s, a, b) in chk.items()]
    H += [f"| Serve model vs. Pinnacle, {k} | off by {np.mean(v):.1%} on average |" for k, v in err.items()]
    H += [f"| Form swing fitted, {t} best of {b} | {sd:.1%} of serve points |" for (t, b), sd in sds.items()]
    for b in MY_BOOKS:
        H.append(f"| {MY_BOOKS[b]}: matches with prices | {sum(bool(odds[f].get(b)) for f in m.fx) / len(m):.0%} |")
    H += ["", "**Next:** send Claude this whole page. The bets are in `reports/backtest_bets.csv`."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "backtest.md").write_text("\n".join(H) + "\n", encoding="utf-8")
    if len(allb): allb.round(4).to_csv(OUT / "backtest_bets.csv", index=False)
    print("\n".join(H))


if __name__ == "__main__":
    main()
