"""Tennis-Edge, Phase 0: is there enough free data to backtest sets/games markets?

Samples finished 2026 ATP/WTA singles matches, pulls their stored odds from OddsPapi,
checks the free match-data files, and writes reports/data_check.md.
Quota cost: about 10 of the 250 free monthly requests (stored odds are free).
"""
import io, os, random, re, sys, time, unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

BASE = os.environ.get("ODDSPAPI_BASE", "https://api.oddspapi.io/v4")
TML = os.environ.get("TML_BASE", "https://stats.tennismylife.org/data")
TDUK = os.environ.get("TDUK_BASE", "http://www.tennis-data.co.uk")
KEY = os.environ.get("ODDSPAPI_KEY", "").strip()
GAP = float(os.environ.get("HIST_GAP", "3.2"))       # API minimum is 3 s between calls
PER_TOUR = int(os.environ.get("PER_TOUR", "4"))      # matches per tour per window
OUT = Path(os.environ.get("REPORT_DIR", "reports"))

TENNIS = 12
MY_BOOKS = {"draftkings": "DraftKings", "fanduel": "FanDuel", "betmgm": "BetMGM", "bet365": "bet365",
            "caesars": "Caesars", "thescore": "theScore", "fanatics": "Fanatics"}
SHARP = ["pinnacle", "pinnacle+30", "betfair-ex"]    # first one with data becomes the anchor
WINDOWS = ["2026-01-19", "2026-02-16", "2026-03-09", "2026-04-20",
           "2026-05-25", "2026-06-15", "2026-08-31", "2026-10-12"]
# Documented market IDs; every other line in the same family is found through them.
FAMILIES = {"Moneyline": [121], "Total sets": [12231, 12233, 12235], "Set spread": [12237, 12239],
            "Total games": [127, 129], "Game spread": [12149]}
UTC = timezone.utc
requests_used = 0


def stop(msg):
    print(f"\nSTOPPED: {msg}")
    sys.exit(1)


def api(path, quota=True, **params):
    """Returns (status, json or None). Never prints the URL, because it holds the key."""
    global requests_used
    params["apiKey"] = KEY
    status = 0
    for attempt in range(4):
        time.sleep(0.7 if quota else GAP)
        try:
            r = requests.get(f"{BASE}/{path}", params=params, timeout=40)
        except requests.RequestException as e:
            print(f"  {path}: network problem ({type(e).__name__}), retrying")
            time.sleep(5)
            continue
        status = r.status_code
        if quota:
            requests_used += 1
        if status == 200:
            try:
                return 200, r.json()
            except ValueError:
                return -1, None
        if status == 429 or status >= 500:
            time.sleep(6 * (attempt + 1))
            continue
        return status, None
    return status, None


def ts(s):
    if not s:
        return None
    try:
        d = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=UTC)


# ---------- markets ----------
def fam_key(m):
    name = re.sub(r"[-+]?\d+(\.\d+)?", "", str(m.get("marketName", ""))).lower()
    return re.sub(r"\s+", " ", name).strip(), m.get("period"), m.get("marketType")


def classify(markets):
    tennis = [m for m in markets if m.get("sportId") == TENNIS and not m.get("playerProp")]
    by_id = {int(m["marketId"]): m for m in tennis}
    out, missing = {}, []
    for fam, ids in FAMILIES.items():
        keys = {fam_key(by_id[i]) for i in ids if i in by_id}
        if not keys:
            missing.append(fam)
        for m in tennis:
            if fam_key(m) in keys and len(m.get("outcomes", [])) == 2:
                out[int(m["marketId"])] = (fam, m.get("handicap"), [str(o["outcomeId"]) for o in m["outcomes"]])
    return out, missing


# ---------- prices ----------
def price_at_start(entries, start):
    """Last price on the board before the match. None if the line had been taken down."""
    rows = sorted(((ts(e.get("createdAt")), e) for e in entries if ts(e.get("createdAt"))), key=lambda x: x[0])
    rows = [r for r in rows if r[0] <= start]
    if not rows:
        return None
    if not rows[-1][1].get("active", True):
        if rows[-1][0] < start - timedelta(minutes=30):
            return None                               # pulled well before the match
        rows = [r for r in rows if r[1].get("active", True)]
        if not rows:
            return None
    p = rows[-1][1].get("price") or 0
    return (float(p), rows[0][0], len(rows)) if p > 1.0 else None


def board(book_json, mk, start):
    """{market_id: (price_a, price_b, first_seen, n_snapshots)} for two-sided pre-match markets."""
    out = {}
    for mid, m in (book_json.get("markets") or {}).items():
        info = mk.get(int(mid)) if str(mid).isdigit() else None
        if not info:
            continue
        got = []
        for oid in info[2]:
            entries = ((((m.get("outcomes") or {}).get(oid) or {}).get("players") or {}).get("0")) or []
            got.append(price_at_start(entries, start))
        if all(got):
            a, b = got
            out[int(mid)] = (a[0], b[0], min(a[1], b[1]), a[2] + b[2])
    return out


def no_vig(a, b):
    """Power method: does not overstate longshots the way simple scaling does."""
    pa, pb = 1 / a, 1 / b
    lo, hi = 0.3, 3.0
    for _ in range(60):
        k = (lo + hi) / 2
        if pa ** k + pb ** k > 1:
            lo = k
        else:
            hi = k
    s = pa ** k + pb ** k
    return pa ** k / s, pb ** k / s


# ---------- names ----------
def toks(name):
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return frozenset(t for t in re.split(r"[^a-z]+", s) if t)


def same_player(a, b):
    if not a or not b:
        return False
    if a <= b or b <= a:
        return True
    return any(len(t) > 3 for t in a & b) and len({t[0] for t in a} & {t[0] for t in b}) >= 2


# ---------- steps ----------
def get_fixtures():
    found, seen = [], Counter()
    for w in WINDOWS:
        d = datetime.fromisoformat(w).replace(tzinfo=UTC)
        if d + timedelta(days=9) > datetime.now(UTC) and not os.environ.get("ODDSPAPI_BASE"):
            continue
        st, js = api("fixtures", sportId=TENNIS, **{"from": f"{w}T00:00:00Z",
                     "to": (d + timedelta(days=9)).strftime("%Y-%m-%dT00:00:00Z"), "statusId": 2})
        if st == 429:
            stop("OddsPapi says the request limit is used up. Try again after it resets.")
        rows = js if isinstance(js, list) else []
        keep = [f for f in rows if f.get("categoryName") in ("ATP", "WTA")
                and "double" not in str(f.get("tournamentName", "")).lower()
                and "/" not in str(f.get("participant1Name", ""))]
        for f in keep:
            f["window"] = w
            seen[(w, f["categoryName"])] += 1
        print(f"  {w}: HTTP {st}, {len(rows)} finished tennis matches, {len(keep)} ATP/WTA singles")
        found += keep
    return found, seen


def sample(found):
    """Spread the sample over windows, tours and tournaments."""
    rng, picks = random.Random(7), []
    groups = defaultdict(lambda: defaultdict(list))
    for f in found:
        groups[(f["window"], f["categoryName"])][f.get("tournamentName")].append(f)
    for key in sorted(groups):
        pools = [groups[key][t] for t in sorted(groups[key], key=str)]
        for p in pools:
            rng.shuffle(p)
        n = 0
        while n < PER_TOUR and any(pools):
            for p in pools:
                if p and n < PER_TOUR:
                    picks.append(p.pop())
                    n += 1
    return picks


def probe(picks):
    """Which book IDs does the free plan accept? One ID per call on a few matches."""
    ok, status = {}, {}
    step = max(1, len(picks) // 3)
    for slug in list(MY_BOOKS) + SHARP:
        codes, data = [], 0
        for f in picks[::step][:3]:
            st, js = api("historical-odds", quota=False, fixtureId=f["fixtureId"], bookmakers=slug)
            codes.append(st)
            data += bool(((js or {}).get("bookmakers") or {}).get(slug, {}).get("markets"))
        status[slug] = (codes, data)
        ok[slug] = 200 in codes
        print(f"  {slug}: HTTP {codes}, prices on {data} of {len(codes)}")
    sharp = max(SHARP, key=lambda s: (status[s][1], -SHARP.index(s)))
    return [s for s in MY_BOOKS if ok[s]], (sharp if status[sharp][1] else None), status


def pull(picks, books, mk):
    recs, info = [], []
    groups = [books[i:i + 3] for i in range(0, len(books), 3)]
    for i, f in enumerate(picks, 1):
        start = ts(f.get("trueStartTime")) or ts(f.get("startTime"))
        true = bool(ts(f.get("trueStartTime")))
        info.append({"tour": f["categoryName"], "true_start": true})
        if not start:
            continue
        for g in groups:
            st, js = api("historical-odds", quota=False, fixtureId=f["fixtureId"], bookmakers=",".join(g))
            for slug, bj in (((js or {}).get("bookmakers")) or {}).items():
                for mid, (a, b, first, n) in board(bj, mk, start).items():
                    recs.append({"fx": f["fixtureId"], "tour": f["categoryName"], "window": f["window"],
                                 "book": slug, "market": mk[mid][0], "line": mk[mid][1], "mid": mid,
                                 "a": a, "b": b, "hold": 1 - 1 / (1 / a + 1 / b), "snaps": n,
                                 "hours": (start - first).total_seconds() / 3600})
        if i % 8 == 0:
            print(f"  {i}/{len(picks)} matches")
    cols = ["fx", "tour", "window", "book", "market", "line", "mid", "a", "b", "hold", "snaps", "hours"]
    return pd.DataFrame(recs, columns=cols), pd.DataFrame(info, columns=["tour", "true_start"])


def get(url):
    try:
        r = requests.get(url, timeout=60, headers={"User-Agent": "Mozilla/5.0 (Tennis-Edge data check)"})
        return (r.content, "OK") if r.status_code == 200 else (None, f"HTTP {r.status_code}")
    except requests.RequestException as e:
        return None, type(e).__name__


def match_files(found):
    rows = []
    for tour, name in (("ATP", "2026.csv"), ("WTA", "2026_wta.csv")):
        raw, note = get(f"{TML}/{name}")
        r = {"src": f"TennisMyLife {tour} 2026", "note": note, "ok": False}
        if raw:
            try:
                d = pd.read_csv(io.BytesIO(raw), low_memory=False)
                day = pd.to_datetime(d["tourney_date"].astype(str), format="%Y%m%d", errors="coerce")
                idx = [(toks(w), toks(l), t) for w, l, t in zip(d["winner_name"], d["loser_name"], day)]
                fx = [f for f in found if f["categoryName"] == tour]
                fx = random.Random(3).sample(fx, min(150, len(fx)))
                hit = 0
                for f in fx:
                    p, q = toks(f.get("participant1Name")), toks(f.get("participant2Name"))
                    s = pd.Timestamp(ts(f.get("startTime")).date())
                    hit += any(-4 <= (s - t).days <= 21 and ((same_player(p, w) and same_player(q, l)) or
                               (same_player(p, l) and same_player(q, w))) for w, l, t in idx if t is not pd.NaT)
                r.update(ok=True, note=f"{len(d):,} matches, latest event {day.max():%b %d, %Y}, serve stats on "
                         f"{d['w_svpt'].notna().mean():.0%}, joined to odds {hit}/{len(fx)}")
            except Exception as e:
                r["note"] = f"downloaded but unreadable ({type(e).__name__})"
        rows.append(r)
    for tour, sfx in (("ATP", ""), ("WTA", "w")):
        for yr in (2025, 2026):
            raw, note = get(f"{TDUK}/{yr}{sfx}/{yr}.xlsx")
            r = {"src": f"tennis-data.co.uk {tour} {yr}", "note": note, "ok": False}
            if raw:
                try:
                    d = pd.read_excel(io.BytesIO(raw))
                    odds = [f"{c[:-1]} {d[c].notna().mean():.0%}" for c in ("PSW", "B365W", "MaxW", "AvgW") if c in d]
                    r.update(ok=True, note=f"{len(d):,} matches, latest {pd.to_datetime(d['Date']).max():%b %d, %Y}, "
                             f"odds filled: {', '.join(odds) or 'none'}")
                except Exception as e:
                    r["note"] = f"downloaded but unreadable ({type(e).__name__})"
            rows.append(r)
        time.sleep(1)
    return rows


def report(df, info, seen, sharp, status, files, missing, n):
    L = ["# Tennis-Edge data check", "", f"Run {datetime.now(UTC):%b %d, %Y %H:%M} UTC. {n} sampled matches. "
         f"About {requests_used} of 250 monthly requests used.", ""]
    s = df[df.book == sharp] if sharp else df.iloc[0:0]
    sharp_ids, verdicts, rows = set(zip(s.fx, s.mid)), {}, []
    mine = df[df.book.isin(MY_BOOKS)].copy()
    mine["shared"] = [(f, m) in sharp_ids for f, m in zip(mine.fx, mine.mid)]
    for fam in FAMILIES:
        sh = s[s.market == fam].fx.nunique() / n if n else 0
        cover = mine[(mine.market == fam) & mine.shared].groupby("book").fx.nunique() / n if n else pd.Series(dtype=float)
        good = int((cover >= 0.5).sum())
        any_book = mine[(mine.market == fam) & mine.shared].fx.nunique() / n if n else 0
        v = "GO" if sh >= .6 and good >= 2 else "PARTIAL" if sh >= .3 and any_book >= .3 else "NO"
        verdicts[fam] = v
        rows.append(f"| {fam} | **{v}** | {sh:.0%} | {any_book:.0%} | {good} |")
    side = [f for f in FAMILIES if f != "Moneyline"]
    go = [f for f in side if verdicts[f] == "GO"]
    part = [f for f in side if verdicts[f] == "PARTIAL"]
    head = ("GO: build the backtest for " + ", ".join(go) if go else
            "PARTIAL: thin coverage; send this to Claude before building" if part else
            "NO: free odds do not cover these markets")
    L += [f"## Verdict: {head}", "", f"Sharp anchor: **{sharp or 'none found'}**", "",
          "| Market | Verdict | Sharp has it | Any of your books on the same line | Books at 50%+ |",
          "|---|---|---|---|---|"] + rows
    L += ["", "GO = sharp price on 60%+ of matches and 2+ of your books on the same line in 50%+. "
          "All counts are two-sided prices still on the board at match start.", ""]

    L += ["## Coverage by book (share of matches with a two-sided pre-match price)", "",
          "| Book | API reply | " + " | ".join(FAMILIES) + " |", "|---|---|" + "---|" * len(FAMILIES)]
    for b in list(MY_BOOKS) + SHARP:
        d = df[df.book == b]
        cells = [f"{d[d.market == f].fx.nunique() / n:.0%}" if n and len(d) else "-" for f in FAMILIES]
        L.append(f"| {MY_BOOKS.get(b, b)} | {'/'.join(map(str, sorted(set(status[b][0]))))} | " + " | ".join(cells) + " |")

    L += ["", "## Average hold (the book's cut)", "", "| Book | " + " | ".join(FAMILIES) + " |",
          "|---|" + "---|" * len(FAMILIES)]
    for b in [x for x in list(MY_BOOKS) + SHARP if (df.book == x).any()]:
        m = df[df.book == b].groupby("market").hold.mean()
        L.append(f"| {MY_BOOKS.get(b, b)} | " + " | ".join(f"{m[f]:.1%}" if f in m else "-" for f in FAMILIES) + " |")

    L += ["", "## ATP vs. WTA (matches with a sharp price)", "", "| Tour | Sampled | " + " | ".join(FAMILIES) + " |",
          "|---|---|" + "---|" * len(FAMILIES)]
    for t in ("ATP", "WTA"):
        k = int((info.tour == t).sum())
        L.append(f"| {t} | {k} | " + " | ".join(
            f"{s[(s.tour == t) & (s.market == f)].fx.nunique() / k:.0%}" if k else "-" for f in FAMILIES) + " |")

    L += ["", "## Preview: your books vs. the sharp fair price", "",
          "**Not a backtest.** It ignores results and is a small sample. It only shows whether gaps exist to test.", "",
          "| Market | Sides compared | Best of your books is 2%+ above fair | 5%+ above fair (often a bad price) |",
          "|---|---|---|---|"]
    fair = {(r.fx, r.mid): no_vig(r.a, r.b) for r in s.itertuples()}
    for fam in FAMILIES:
        best = {}
        for r in mine[(mine.market == fam) & mine.shared].itertuples():
            for i, price in enumerate((r.a, r.b)):
                k = (r.fx, r.mid, i)
                best[k] = max(best.get(k, -9), fair[(r.fx, r.mid)][i] * price - 1)
        v = list(best.values())
        L.append(f"| {fam} | {len(v)} | {sum(x >= .02 for x in v)} | {sum(x >= .05 for x in v)} |")

    med = df.groupby("fx").hours.max().median() if len(df) else float("nan")
    L += ["", "## Data health", "", "| Check | Result |", "|---|---|",
          f"| Actual start time known | {info.true_start.mean() if len(info) else 0:.0%} of matches (low = some \"closing\" prices may be in-play or early) |",
          f"| First price seen | {med:.0f} hours before the match (median) |",
          f"| Market families not found | {', '.join(missing) or 'none'} |"]
    for w in WINDOWS:
        L.append(f"| Finished singles, 9 days from {w} | ATP {seen[(w, 'ATP')]}, WTA {seen[(w, 'WTA')]} |")
    L += [f"| {f['src']} | {'✅' if f['ok'] else '❌'} {f['note']} |" for f in files]
    L += ["", "**Next:** send Claude this whole page."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "data_check.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n" + "\n".join(L))


def main():
    if not KEY:
        stop("no key found. Add a repository secret named ODDSPAPI_KEY (Settings > Secrets and variables > Actions).")
    print("1. Market list")
    st, markets = api("markets", sportId=TENNIS)
    if st in (401, 403):
        stop("OddsPapi rejected the key. Check the ODDSPAPI_KEY secret for typos or spaces.")
    if not isinstance(markets, list) or not markets:
        stop(f"OddsPapi's market list did not load (HTTP {st}). Try again later.")
    mk, missing = classify(markets)
    print("  lines found:", dict(Counter(v[0] for v in mk.values())))
    if missing:
        names = sorted({fam_key(m)[0] for m in markets if m.get("sportId") == TENNIS})
        print("  NOT FOUND:", missing, "| names available:", names[:60])
    print("2. Finished matches")
    found, seen = get_fixtures()
    picks = sample(found)
    if not picks:
        stop("no finished ATP/WTA singles came back. Send Claude the lines above.")
    print("3. Which books the free plan returns")
    books, sharp, status = probe(picks)
    print(f"4. Stored odds for {len(picks)} matches")
    use = books + ([sharp] if sharp else [])
    df, info = pull(picks, use, mk) if use else (pd.DataFrame(
        columns=["fx", "tour", "window", "book", "market", "line", "mid", "a", "b", "hold", "snaps", "hours"]),
        pd.DataFrame([{"tour": f["categoryName"], "true_start": False} for f in picks]))
    print("5. Match-data files")
    report(df, info, seen, sharp, status, match_files(found), missing, len(picks))


if __name__ == "__main__":
    main()
