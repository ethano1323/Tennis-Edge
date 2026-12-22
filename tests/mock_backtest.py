"""End-to-end test on SIMULATED tennis with a known edge. Run: python tests/mock_backtest.py [edge|none] [matches]
edge: books misprice sets/games by random noise, so the reported ROI should land near the average EV at bet.
none: books copy the sharp price and add their cut, so there should be no bets.
      It also reverses the spread signs, which the backtest must detect."""
import json, os, random, shutil, subprocess, sys, threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "scripts"))
from engine import Engine, hold
MODE, NM = (sys.argv[1:2] or ["edge"])[0], int((sys.argv[2:3] or [900])[0])
rng, nr, SD = random.Random(1), np.random.default_rng(1), .045
eng = Engine(SD)
FAM = {"Winner": ("Moneyline", [(121, 0)]), "Total Sets Over Under": ("Total sets", [(12231, 2.5), (12233, 3.5), (12235, 4.5)]),
       "Set Handicap": ("Set spread", [(12237, -2.5), (12239, -1.5), (12241, 1.5), (12243, 2.5)]),
       "Total Games Over Under": ("Total games", [(127 + 2*k, 15 + k/2) for k in range(72)]),
       "Game Handicap": ("Game spread", [(12149 + 2*k, -10 + k/2) for k in range(41)])}
MK, INFO = [], {}
for nm, (fam, ls) in FAM.items():
    for i, ln in ls:
        o = [("Over", "Under"), ("1", "2")]["Total" not in nm]
        MK.append(dict(marketId=i, marketName=nm, period="fulltime", marketType=nm[:4], handicap=-ln if MODE == "none" and "Handicap" in nm else ln, sportId=12, playerProp=False,
                       outcomes=[{"outcomeId": i + 1, "outcomeName": o[1]}, {"outcomeId": i, "outcomeName": o[0]}]))
        INFO[i] = (fam, ln)

def tb(a, b, f, to=7):
    x = y = n = 0
    while max(x, y) < to or abs(x - y) < 2:
        s1 = f if ((n + 1) // 2) % 2 == 0 else not f
        w = rng.random() < (a if s1 else 1 - b); x += w; y += not w; n += 1
    return x > y

def play(a, b, bo):
    d = rng.gauss(0, SD); a, b = np.clip([a + d, b - d], .3, .9); ha, hb = hold(a), hold(b)
    f, sets = rng.random() < .5, []
    while max(sum(x > y for x, y in sets), sum(x < y for x, y in sets)) < bo // 2 + 1:
        x = y = 0
        while not ((max(x, y) >= 6 and abs(x - y) >= 2)):
            if x == y == 6:
                w = tb(a, b, f); x += w; y += not w; f = not f; break
            w = rng.random() < (ha if f else 1 - hb); x += w; y += not w; f = not f
        sets.append((x, y))
    return sets

FX, ODDS, CSV = {}, {}, {"ATP": [], "WTA": []}
def pr(p, h): return max(1.01, round(1 / (p * h), 3))
for n in range(NM):
    tour = ("ATP", "WTA")[n % 2]; bo = 5 if tour == "ATP" and n % 10 == 0 else 3
    day = datetime(2026, 1, 5) + timedelta(days=(n * 330) // NM); st = day + timedelta(hours=30 + n % 9)
    a, b = np.clip(nr.normal(.64 if tour == "ATP" else .565, .025, 2), .47, .76); fid = f"id{n}"
    c = lambda k: chr(97 + k // 26 % 26) + chr(97 + k % 26)
    N1, N2 = ("Ana", f"Zor{c(n)}"), ("Bo", f"Quil{c(n)}")
    sets = play(a, b, bo); w1 = sum(x > y for x, y in sets) > bo // 2; ret = rng.random() < .03
    sc = " ".join(f"{x}-{y}" + ("(4)" if x + y == 13 else "") for x, y in [(s if w1 else s[::-1]) for s in sets][:2 if ret else 9]) + (" RET" if ret else "")
    W, L = (N1, N2) if w1 else (N2, N1)
    CSV[tour].append(dict(tourney_name=f"Ev{n % 40}", surface="Hard", tourney_level="A", tourney_date=day.strftime("%Y%m%d"), best_of=bo, round="R32", minutes=95,
                          winner_name=" ".join(W), loser_name=" ".join(L), winner_entry="", loser_entry="Q", score=sc, w_svpt=60))
    FX[fid] = dict(fixtureId=fid, categoryName=tour, tournamentName="T Singles", startTime=day.isoformat() + "Z", trueStartTime=st.isoformat() + "Z", statusId=2,
                   participant1Name=f"{N1[1]}, {N1[0]}", participant2Name=f"{N2[1]}, {N2[0]}")
    P = {}
    for i, (fam, ln) in INFO.items():
        if fam in ("Total sets", "Set spread") and abs(ln) > (2.5 if fam == "Set spread" and bo == 5 else 1.5 if fam == "Set spread" else 4.5 if bo == 5 else 2.5): continue
        if fam == "Total sets" and bo == 5 and ln < 3: continue
        q = float(eng.interp(eng.cond(bo, fam, ln), np.array(a), np.array(b)))
        if .25 < q < .75 or (fam == "Moneyline" and .03 < q < .97): P[i] = q
    bk = {}
    tg = sorted([i for i in P if INFO[i][0] == "Total games"], key=lambda i: abs(P[i] - .5))
    for s in ("pinnacle", "draftkings", "fanduel", "betmgm", "caesars", "thescore", "bet365", "fanatics"):
        ms = {}
        for i, q in P.items():
            fam = INFO[i][0]
            if s == "pinnacle" and fam == "Total games" and i not in tg[:3]: continue
            if s != "pinnacle" and fam != "Moneyline" and rng.random() < .5: continue
            z = 0 if s == "pinnacle" or MODE == "none" or fam == "Moneyline" else rng.gauss(0, .16)
            k = 1 / (1 + (1 - q) / q * np.exp(-z)); h = 1.03 if s == "pinnacle" else 1.06
            e = lambda m, x, act=True: dict(createdAt=(st - timedelta(minutes=m)).isoformat() + "+00:00", price=x, active=act)
            sd = lambda x: {"players": {"0": [e(-9, 1.01), e(900, pr(x, h)), e(30, pr(x, h)), e(1, pr(x, h), False)]}}
            ms[str(i)] = {"outcomes": {str(i): sd(k), str(i + 1): sd(1 - k)}}
        bk[s] = {"markets": ms}
    ODDS[fid] = bk

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}; f = u.path
        if f == "/markets": r = MK
        elif f == "/fixtures": r = [x for x in FX.values() if q["from"][:10] <= x["startTime"][:10] < q["to"][:10]]
        elif f == "/historical-odds": r = {"bookmakers": {s: ODDS[q["fixtureId"]][s] for s in q["bookmakers"].split(",")}}
        else: r = pd.DataFrame(CSV["WTA" if "wta" in f else "ATP"]).to_csv(index=False).encode()
        self.send_response(200); self.end_headers(); self.wfile.write(r if isinstance(r, bytes) else json.dumps(r).encode())
srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
base, tmp = f"http://127.0.0.1:{srv.server_port}", ROOT / "raw/mock2"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
env = {**os.environ, "ODDSPAPI_BASE": base, "TML_BASE": base, "HIST_GAP": "0", "ODDSPAPI_KEY": "x", "CACHE_DIR": str(tmp), "REPORT_DIR": str(tmp), "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
def run(f, **k):
    r = subprocess.run([sys.executable, f"scripts/{f}.py"], cwd=ROOT, env={**env, **k}, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-3000:]; return r.stdout
print(run("pull", TIME_BUDGET_MIN="0.5")[-160:]); print(run("pull")[-260:])          # stop early, then resume
rows = [json.loads(x) for x in open(tmp / "odds.jsonl")]; assert len({(r["fx"], r["pass"]) for r in rows}) == len(rows) == 3 * NM
t = run("backtest"); print(t)
if MODE == "none":
    assert t.count("(line sign was reversed)") == 2 and "no proven edge" in t
    assert not (tmp / "backtest_bets.csv").exists() or len(pd.read_csv(tmp / "backtest_bets.csv")) < NM * .02
else:
    b = pd.read_csv(tmp / "backtest_bets.csv"); b = b[(b.rule == "R1 (main)") & b.result.notna()]
    se = b.pnl.std() / len(b)**.5 * 1.3; print(f"ROI {b.pnl.mean():+.3f} vs true EV {b.ev.mean():+.3f}"); assert abs(b.pnl.mean() - b.ev.mean()) < 3 * se
print("ALL TESTS PASSED")
