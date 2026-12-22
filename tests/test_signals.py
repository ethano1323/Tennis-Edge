"""Signals test: plant a fatigue effect the sharp price misses, and check that only fatigue is flagged."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from backtest import signals, sig, lg
r, rows, res, fair, H = np.random.default_rng(2), [], [], {}, {}
for n in range(5000):
    st = pd.Timestamp("2026-01-05", tz="UTC") + pd.Timedelta(minutes=95 * n); a, b = r.choice(150, 2, replace=False)
    hrs = [sum(m for t, m in H.get(p, []) if (st - t).total_seconds() < 3 * 86400) / 60 for p in (a, b)]
    p = r.uniform(.2, .8); won = r.random() < sig(lg(p) - .25 * (hrs[0] - hrs[1])); mn = float(r.integers(60, 200))
    for q in (a, b): H.setdefault(q, []).append((st, mn))
    rows.append(dict(fx=n, row=n, start=st, p1=f"p{a}", p2=f"p{b}", p1won=won, ret=bool(r.random() < .03), surface=["Hard", "Clay"][n // 40 % 2], rnd="R32"))
    res.append(dict(minutes=mn, winner_entry="Q" if r.random() < .15 else "", loser_entry=""))
    fair[(n, 0)] = {"121": p}
out = signals(pd.DataFrame(rows), fair, {"121": ["Moneyline", 0, []]}, pd.DataFrame(res))
for n, c, z in out: print(n, c, [round(x[1], 1) for x in z])
assert all(x[1] < -3 for x in out[0][2]) and all(np.isnan(x[1]) or abs(x[1]) < 3 for o in out[1:4] for x in o[2])
print("SIGNALS TEST PASSED")
