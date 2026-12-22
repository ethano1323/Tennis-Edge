"""Offline test: a fake OddsPapi with FAKE prices. Run: python tests/mock_api.py"""
import io, json, os, random, subprocess, sys, threading
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
from pathlib import Path
import pandas as pd

MK = [dict(marketId=121, marketName="Winner", period="fulltime", marketType="1x2", handicap=0, o=(121, 122)),
      dict(marketId=123, marketName="First Set Winner", period="p1", marketType="1x2", handicap=0, o=(123, 124)),
      dict(marketId=12263, marketName="Total Games First Set", period="p1", marketType="totals", handicap=6.5, o=(12263, 12264))]
for i, ln in ((12231, 2.5), (12233, 3.5)):
    MK.append(dict(marketId=i, marketName="Total Sets Over Under", period="fulltime", marketType="totals", handicap=ln, o=(i, i + 1)))
for i, ln in ((12237, -2.5), (12239, -1.5), (12241, 1.5)):
    MK.append(dict(marketId=i, marketName="Set Handicap", period="fulltime", marketType="spreads", handicap=ln, o=(i, i + 1)))
for k in range(20):
    MK.append(dict(marketId=127 + 2 * k, marketName="Total Games Over Under", period="fulltime", marketType="totals", handicap=15 + k / 2, o=(127 + 2 * k, 128 + 2 * k)))
MK.append(dict(marketId=12149, marketName="Game Handicap", period="fulltime", marketType="spreads", handicap=-10, o=(12149, 12150)))
MARKETS = [{**{k: v for k, v in m.items() if k != "o"}, "sportId": 12, "playerProp": False,
            "outcomes": [{"outcomeId": x, "outcomeName": str(x)} for x in m["o"]]} for m in MK]
HAS = {"pinnacle+30": [121, 12231, 12239, 147, 149, 12149], "draftkings": [121, 12231, 12239, 147], "fanduel": [121, 149, 12231],
       "betmgm": [121], "bet365": [121, 12231, 147, 12239, 12149], "caesars": [121, 147], "fanatics": []}
STARTS = {}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, code, obj):
        b = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        self.send_response(code); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        u = urlparse(self.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if u.path == "/markets":
            return self.out(200 if q.get("apiKey") == "good" else 401, MARKETS)
        if u.path == "/fixtures":
            d0 = datetime.fromisoformat(q["from"][:10]); r = []
            for i in range(30):
                s = d0 + timedelta(hours=5 * i); fid = f"id{q['from'][:10]}-{i}"; STARTS[fid] = s
                r.append(dict(fixtureId=fid, categoryName=["ATP", "WTA", "Challenger"][i % 3], tournamentName=f"T{i % 2} Singles",
                              startTime=s.isoformat() + "Z", trueStartTime=(s.isoformat() + "Z") if i % 4 else None, statusId=2,
                              participant1Name=f"Garc\u00eda Lopez{chr(97 + i)}, Ana", participant2Name=f"Smith{chr(97 + i)}, Bo"))
            return self.out(200, r)
        if u.path == "/historical-odds":
            slugs = q["bookmakers"].split(",")
            if "thescore" in slugs or "pinnacle" in slugs: return self.out(403, {"error": "plan"})
            rng = random.Random(q["fixtureId"]); s = STARTS[q["fixtureId"]]; bk = {}
            for b in slugs:
                ms = {}
                for mid in HAS.get(b, []):
                    p = .3 + .4 * rng.random(); hold = 1.03 if "pinn" in b else 1.07
                    def e(h, pr, act=True): return dict(createdAt=(s - timedelta(hours=h)).isoformat() + "+00:00", price=pr, active=act)
                    def side(x): return {"players": {"0": [e(-1, 50.0), e(20, round(1 / (x * hold), 2)), e(2, round(1 / (x * hold), 2)), e(0.05, 1.01, False)]}}
                    ms[str(mid)] = {"outcomes": {str(mid): side(p), str(mid + 1): side(1 - p)}}
                bk[b] = {"markets": ms}
            return self.out(200, {"fixtureId": q["fixtureId"], "bookmakers": bk})
        if u.path.endswith(".csv"):
            rows = [dict(tourney_date=int(k[2:12].replace("-", "")), winner_name=f"Ana Garcia Lopez{chr(97 + int(k[13:]))}",
                         loser_name=f"Bo Smith{chr(97 + int(k[13:]))}", w_svpt=60) for k in STARTS]
            return self.out(200, pd.DataFrame(rows).to_csv(index=False).encode())
        if u.path.endswith("2025.xlsx"):
            b = io.BytesIO(); pd.DataFrame({"Date": ["2025-11-01"], "PSW": [1.5], "B365W": [1.5]}).to_excel(b, index=False)
            return self.out(200, b.getvalue())
        self.out(404, {})

srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{srv.server_port}"
env = {**os.environ, "ODDSPAPI_BASE": base, "TML_BASE": base, "TDUK_BASE": base, "HIST_GAP": "0", "REPORT_DIR": "raw/mock",
       "NO_PROXY": "127.0.0.1", "no_proxy": "127.0.0.1"}
root = Path(__file__).resolve().parents[1]
run = lambda k: subprocess.run([sys.executable, "scripts/data_check.py"], cwd=root, env={**env, "ODDSPAPI_KEY": k}, capture_output=True, text=True)
for k, want in (("", "no key found"), ("bad", "rejected the key")):
    r = run(k); assert r.returncode == 1 and want in r.stdout, r.stdout + r.stderr
r = run("good"); print(r.stdout[-5200:], r.stderr); t = r.stdout
assert r.returncode == 0 and "Sharp anchor: **pinnacle+30**" in t
assert "| Moneyline | **GO** | 100%" in t and "| Total sets | **GO** | 100%" in t and "| Game spread | **PARTIAL** | 100% | 100% | 1 |" in t
assert "joined to odds 80/80" in t and "good" not in Path(root / "raw/mock/data_check.md").read_text()
print("ALL TESTS PASSED")
