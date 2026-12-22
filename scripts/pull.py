"""Phase 1, step 1: match list + stored odds. Resumable; everything lives in cache/ (never committed)."""
import io, json, os, random, re, sys, time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import data_check as dc
from data_check import api, ts, toks, stop, UTC, TENNIS

C = Path(os.environ.get("CACHE_DIR", "cache")); C.mkdir(exist_ok=True)
BUDGET = float(os.environ.get("TIME_BUDGET_MIN", "300")) * 60
T0 = time.time()
SEASON = datetime(2026, 1, 1, tzinfo=UTC)
PASSES = [["pinnacle", "draftkings", "fanduel"], ["betmgm", "caesars", "thescore"], ["bet365", "fanatics"]]
OFFSETS = [720, 120, 15, 0]              # minutes before the actual start


def out_flag(**k):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a") as f:
            f.writelines(f"{a}={b}\n" for a, b in k.items())


def load_markets():
    p = C / "markets.json"
    if not p.exists():
        st, js = api("markets", sportId=TENNIS)
        if st in (401, 403):
            stop("OddsPapi rejected the key. Check the ODDSPAPI_KEY secret.")
        if not isinstance(js, list) or not js:
            stop(f"OddsPapi's market list did not load (HTTP {st}). Run again later.")
        p.write_text(json.dumps([m for m in js if m.get("sportId") == TENNIS]))
    raw = json.loads(p.read_text())
    mk, missing = dc.classify(raw)
    if missing:
        stop(f"market families not found: {missing}")
    names = {str(o["outcomeId"]): str(o["outcomeName"]).strip().lower() for m in raw for o in m.get("outcomes", [])}
    out = {}
    for mid, (fam, line, oids) in mk.items():
        def rank(o):
            n = names[o]
            if n.startswith("over") or n in ("1", "home", "player 1", "participant 1", "p1", "w1", "o"): return 0
            if n.startswith("under") or n in ("2", "away", "player 2", "participant 2", "p2", "w2", "u"): return 1
            return None
        r = [rank(o) for o in oids]
        if sorted(r, key=str) != [0, 1]:
            stop(f"unknown side names for {fam}: {[names[o] for o in oids]}. Send this line to Claude.")
        out[str(mid)] = (fam, float(line or 0), [o for _, o in sorted(zip(r, oids))])
    return out


def load_fixtures():
    p = C / "fixtures.json"
    store = json.loads(p.read_text()) if p.exists() else {}
    d, now = SEASON, datetime.now(UTC)
    while d < now:
        e, k = d + timedelta(days=9), d.strftime("%Y-%m-%d")
        if k not in store:
            st, js = api("fixtures", sportId=TENNIS, statusId=2, **{"from": f"{k}T00:00:00Z", "to": e.strftime("%Y-%m-%dT00:00:00Z")})
            if not isinstance(js, list):
                print(f"  fixtures {k}: HTTP {st}; will retry next run")
                if st == 429:
                    stop("OddsPapi's monthly request limit is used up. Run again after it resets.")
            else:
                keep = [{x: f.get(x) for x in ("fixtureId", "categoryName", "tournamentName", "startTime", "trueStartTime",
                                               "participant1Name", "participant2Name")} for f in js
                        if f.get("categoryName") in ("ATP", "WTA") and "double" not in str(f.get("tournamentName", "")).lower()
                        and "/" not in str(f.get("participant1Name", ""))]
                print(f"  fixtures {k}: {len(keep)} singles")
                if e < now - timedelta(days=2):
                    store[k] = keep
                    p.write_text(json.dumps(store))
                else:
                    store["_open"] = keep
        d = e
    return list({f["fixtureId"]: f for w in store.values() for f in w}.values())


def parse_score(s):
    """[(winner games, loser games)], retired?  or None if unusable."""
    s = str(s).upper()
    if "W/O" in s or "WALK" in s or s in ("NAN", ""):
        return None
    ret = bool(re.search(r"RET|DEF|ABD|ABN|UNF", s))
    sets = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", re.sub(r"\(\d+(-\d+)?\)|\[.*?\]", " ", s))]
    return (sets, ret) if sets else None


def full_set(x):
    hi, lo = max(x), min(x)
    return (hi == 6 and lo <= 4) or (hi == 7 and lo in (5, 6))


def load_results():
    frames = []
    for tour, name in (("ATP", "2026.csv"), ("WTA", "2026_wta.csv")):
        raw, note = dc.get(f"{dc.TML}/{name}")
        p = C / name
        if raw:
            p.write_bytes(raw)
        elif not p.exists():
            stop(f"TennisMyLife {tour} file did not download ({note}). Run again later.")
        d = pd.read_csv(p, low_memory=False); d["tour"] = tour
        frames.append(d)
    d = pd.concat(frames, ignore_index=True)
    d["day"] = pd.to_datetime(d.tourney_date.astype(str).str[:8], format="%Y%m%d", errors="coerce")
    d = d[d.day.notna() & (d.tourney_level.astype(str) != "D")].reset_index(drop=True)
    return d


def join(fx, res):
    """Attach results by tour + date window + both names. Ambiguous or unusable matches are dropped."""
    why, rows = Counter(), []
    R = [(t, d, toks(w), toks(l)) for t, d, w, l in zip(res.tour, res.day, res.winner_name, res.loser_name)]
    by = {}
    for i, (t, d, w, l) in enumerate(R):
        for tok in w:
            if len(tok) > 2:
                by.setdefault((t, tok), set()).add(i)
        for tok in l:
            if len(tok) > 2:
                by.setdefault((t, tok), set()).add(i)
    score = lambda a, b: sum(len(t) for t in a & b if len(t) > 2)
    unj = Counter()
    for f in fx:
        t, start = f["categoryName"], ts(f.get("trueStartTime"))
        if not start:
            why["no actual start time"] += 1; continue
        a, b = toks(f["participant1Name"]), toks(f["participant2Name"])
        A = set().union(*[by.get((t, x), set()) for x in a]); B = set().union(*[by.get((t, x), set()) for x in b])
        best = []
        for i in A & B:
            _, d, w, l = R[i]
            gap = (pd.Timestamp(start.date()) - d).days
            if not -4 <= gap <= 16:
                continue
            for p1w, s in ((True, (score(a, w), score(b, l))), (False, (score(a, l), score(b, w)))):
                if min(s) >= 3:
                    best.append((sum(s), -abs(gap), i, p1w))
        if not best:
            why["not in results file (mostly qualifying)"] += 1; unj[f["tournamentName"]] += 1; continue
        best.sort(reverse=True)
        if len(best) > 1 and best[0][:2] == best[1][:2]:
            why["ambiguous name match"] += 1; continue
        _, _, i, p1w = best[0]
        r = res.iloc[i]; sc = parse_score(r.score)
        bo = int(r.best_of) if str(r.best_of) not in ("nan", "") else 3
        if not sc:
            why["walkover / no score"] += 1; continue
        sets, ret = sc
        ws, ls = sum(x > y for x, y in sets), sum(x < y for x, y in sets)
        if not ret and (not all(map(full_set, sets)) or ws != bo // 2 + 1 or ls >= ws or bo not in (3, 5)):
            why["odd format or bad score"] += 1; continue
        rows.append(dict(fx=f["fixtureId"], row=i, tour=t, bo=bo, start=start.isoformat(), p1won=bool(p1w), ret=ret,
                         set1=bool(full_set(sets[0])), s1=ws if p1w else ls, s2=ls if p1w else ws,
                         g1=sum(x[0 if p1w else 1] for x in sets), g2=sum(x[1 if p1w else 0] for x in sets),
                         event=str(r.tourney_name), surface=str(r.surface), rnd=str(r["round"]),
                         p1=str(r.winner_name if p1w else r.loser_name), p2=str(r.loser_name if p1w else r.winner_name)))
    d = pd.DataFrame(rows)
    dup = d.duplicated("row", keep=False)
    if dup.any():
        why["two fixtures for one result"] += int(dup.sum())
    return d[~dup], why, unj


def snap(entries, start):
    rows = sorted(((ts(e.get("createdAt")), e) for e in entries if ts(e.get("createdAt"))), key=lambda x: x[0])
    out = []
    for off in OFFSETS:
        t = start - timedelta(minutes=off)
        past = [r for r in rows if r[0] <= t]
        v = None
        if past:
            last = past[-1]
            if not last[1].get("active", True):
                act = [r for r in past if r[1].get("active", True)]
                last = act[-1] if off == 0 and act and last[0] >= t - timedelta(minutes=30) else None
            if last and (last[1].get("price") or 0) > 1:
                v = [round(float(last[1]["price"]), 4), int((t - last[0]).total_seconds() // 60)]
        out.append(v)
    return out


def compact(js, mk, start):
    out = {}
    for slug, bj in ((js or {}).get("bookmakers") or {}).items():
        m = {}
        for mid, x in (bj.get("markets") or {}).items():
            if str(mid) in mk:
                sides = [snap(((((x.get("outcomes") or {}).get(o) or {}).get("players") or {}).get("0")) or [], start) for o in mk[str(mid)][2]]
                if any(a and b for a, b in zip(*sides)):
                    m[str(mid)] = sides
        out[slug] = m
    return out


def main():
    if not dc.KEY:
        stop("no key found. Add the ODDSPAPI_KEY secret.")
    mk = load_markets(); (C / "mk.json").write_text(json.dumps(mk))
    fx, res = load_fixtures(), load_results()
    j, why, unj = join(fx, res)
    j.to_csv(C / "matches.csv", index=False); res.to_pickle(C / "results.pkl")
    (C / "join.json").write_text(json.dumps({"fixtures": len(fx), "joined": len(j), "dropped": why, "events": unj.most_common(12)}))
    print(f"{len(fx)} finished singles, {len(j)} joined to results. Dropped: {dict(why)}")
    path, done, pinn = C / "odds.jsonl", set(), set()
    if path.exists():
        lines = path.read_text().splitlines()
        good = []
        for ln in lines:
            try: r = json.loads(ln)
            except ValueError: continue
            good.append(ln); done.add((r["fx"], r["pass"]))
            if r["books"].get("pinnacle"): pinn.add(r["fx"])
        if len(good) < len(lines): path.write_text("\n".join(good) + "\n")
    todo = list(j[["fx", "start"]].itertuples(index=False)); random.Random(11).shuffle(todo)
    n = bad = 0; finished = True
    with open(path, "a") as f:
        for pi, books in enumerate(PASSES):
            left = [r for r in todo if (r.fx, pi) not in done and (pi == 0 or r.fx in pinn)]
            print(f"pass {pi + 1} ({', '.join(books)}): {len(left)} matches to go", flush=True)
            for r in left:
                if time.time() - T0 > BUDGET or bad >= 8:
                    finished = False; break
                st, js = api("historical-odds", quota=False, fixtureId=r.fx, bookmakers=",".join(books))
                if st in (200, 404):
                    bad = 0
                    b = compact(js, mk, ts(r.start))
                    if b.get("pinnacle"): pinn.add(r.fx)
                    f.write(json.dumps({"fx": r.fx, "pass": pi, "books": b}, separators=(",", ":")) + "\n"); n += 1
                    if n % 100 == 0:
                        f.flush(); print(f"  {n} pulled, {(time.time() - T0) / 60:.0f} min", flush=True)
                else:
                    bad += 1; print(f"  HTTP {st}", flush=True)
            if not finished: break
    if bad >= 8:
        print("OddsPapi stopped answering. What was pulled is kept; run the workflow again later.")
    more = not finished and bad < 8 and n > 0
    print(f"Pulled {n} this run. {'More to pull.' if not finished else 'Pull complete.'}")
    (C / "state.json").write_text(json.dumps({"finished": finished, "used": dc.requests_used}))
    out_flag(more=str(more).lower())


if __name__ == "__main__":
    main()
