"""Tennis pricing engine: two serve-point win rates -> every match market.

Points are independent; every set has a tiebreak at 6-6. Built once on a grid of
(serve % of player 1, serve % of player 2) and interpolated.
"""
import numpy as np

GRID = np.round(np.arange(0.40, 0.8001, 0.01), 2)
N = len(GRID)
MIN_SUM = 1.04                           # combined serve-point rate: tour matches sit near 1.10-1.35
MAXG, MOFF = 66, 20                      # total games 0..65; margin index = margin + 20


def hold(p):
    q = 1 - p
    return p**4 * (1 + 4*q + 10*q*q) + 20 * p**3 * q**3 * p*p / (p*p + q*q)


def tiebreak(a, b):
    """P(player 1 wins a tiebreak he serves first in)."""
    s = {(0, 0): np.ones_like(a)}
    win = np.zeros_like(a)
    for n in range(12):
        w = a if ((n + 1) // 2) % 2 == 0 else 1 - b
        nxt = {}
        for (x, y), pr in s.items():
            for (u, v), q in (((x + 1, y), w), ((x, y + 1), 1 - w)):
                if u == 7:
                    win = win + pr * q
                elif v < 7:
                    nxt[(u, v)] = nxt.get((u, v), 0) + pr * q
        s = nxt
    x, y = a * (1 - b), (1 - a) * b
    return win + s[(6, 6)] * x / (x + y)


def set_scores(a, b, p1_first):
    ha, hb = hold(a), hold(b)
    tb = tiebreak(a, b) if p1_first else 1 - tiebreak(b, a)
    s, out = {(0, 0): np.ones_like(a)}, {}
    for n in range(12):
        w = ha if (n % 2 == 0) == p1_first else 1 - hb
        nxt = {}
        for (x, y), pr in s.items():
            for k, q in (((x + 1, y), w), ((x, y + 1), 1 - w)):
                hi, lo = max(k), min(k)
                tgt = out if hi >= 6 and hi - lo >= 2 else nxt
                tgt[k] = tgt.get(k, 0) + pr * q
        s = nxt
    out[(7, 6)], out[(6, 7)] = s[(6, 6)] * tb, s[(6, 6)] * (1 - tb)
    return out


def build(best_of):
    A, B = (g.ravel() for g in np.meshgrid(GRID, GRID, indexing="ij"))
    ss = {f: set_scores(A, B, f) for f in (True, False)}
    need = best_of // 2 + 1
    z = np.zeros((len(A), MAXG, 2 * MOFF + 1), dtype=np.float32)
    st = {}
    for f in (True, False):
        z0 = z.copy(); z0[:, 0, MOFF] = .5
        st[(0, 0, f)] = z0
    done = {}
    for _ in range(best_of):
        nxt = {}
        for (sa, sb, f), arr in st.items():
            for (x, y), pr in ss[f].items():
                g, m = x + y, x - y
                k = (sa + (x > y), sb + (x < y))
                new = np.zeros_like(arr)
                lo, hi = max(0, m), min(0, m)
                new[:, g:, lo:arr.shape[2] + hi] = arr[:, :MAXG - g, max(0, -m):arr.shape[2] - max(0, m)]
                new *= np.asarray(pr, dtype=np.float32)[:, None, None]
                tgt, kk = (done, k) if max(k) == need else (nxt, (*k, f if g % 2 == 0 else not f))
                if kk in tgt:
                    tgt[kk] += new
                else:
                    tgt[kk] = new
        st = nxt
    sets = {k: v.sum((1, 2)).reshape(N, N) for k, v in done.items()}
    tot = sum(v.sum(2) for v in done.values()).reshape(N, N, -1)
    mar = sum(v.sum(1) for v in done.values()).reshape(N, N, -1)
    return {"sets": sets, "tot": tot, "mar": mar, "ml": sum(v for k, v in sets.items() if k[0] == need)}


def blur(tab, sd):
    """Average over match-day form: player 1 +d and player 2 -d serve points, d ~ Normal(0, sd)."""
    if not sd:
        return tab
    k = np.arange(-15, 16); w = np.exp(-.5 * (k * .01 / sd)**2); w /= w.sum()
    i, j = np.meshgrid(np.arange(N), np.arange(N), indexing="ij")
    f = lambda x: sum(wk * x[np.clip(i + kk, 0, N - 1), np.clip(j - kk, 0, N - 1)] for kk, wk in zip(k, w) if wk > 1e-5)
    return {"sets": {a: f(b) for a, b in tab["sets"].items()}, "tot": f(tab["tot"]), "mar": f(tab["mar"]), "ml": f(tab["ml"])}


_base = {}


class Engine:
    """form_sd: day-to-day swing in serve points won. Chosen by fitting sharp prices, never results."""
    def __init__(self, form_sd=0.0):
        for bo in (3, 5):
            if bo not in _base: _base[bo] = build(bo)
        self.t = {bo: blur(_base[bo], form_sd) for bo in (3, 5)}
        self.g = np.arange(MAXG)
        self.m = np.arange(2 * MOFF + 1) - MOFF

    def cond(self, bo, market, line):
        """Grid of P(side 1 wins | no push). Side 1 = player 1, or Over."""
        t = self.t[bo]
        if market == "Moneyline":
            return t["ml"]
        if market == "Total games":
            w, l = t["tot"][..., self.g > line].sum(-1), t["tot"][..., self.g < line].sum(-1)
        elif market == "Game spread":
            w, l = t["mar"][..., self.m + line > 0].sum(-1), t["mar"][..., self.m + line < 0].sum(-1)
        else:
            val = (lambda k: k[0] + k[1] - line) if market == "Total sets" else (lambda k: k[0] - k[1] + line)
            zero = np.zeros((N, N))
            w = sum((v for k, v in t["sets"].items() if val(k) > 0), zero)
            l = sum((v for k, v in t["sets"].items() if val(k) < 0), zero)
        return w / np.maximum(w + l, 1e-9)

    @staticmethod
    def interp(grid, a, b):
        x, y = (a - GRID[0]) / .01, (b - GRID[0]) / .01
        i, j = np.clip(np.floor(x).astype(int), 0, N - 2), np.clip(np.floor(y).astype(int), 0, N - 2)
        u, v = x - i, y - j
        return ((1-u)*(1-v)*grid[i, j] + u*(1-v)*grid[i+1, j] + (1-u)*v*grid[i, j+1] + u*v*grid[i+1, j+1])

    def fit(self, bo, ml, line, over):
        """Serve rates that reproduce a fair moneyline and a fair total."""
        G1, G2 = self.t[bo]["ml"], self.cond(bo, "Total games", line)
        lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
        err = lambda x, y: (lg(x) - lg(ml))**2 + (lg(y) - lg(over))**2
        # Low-serve and high-serve matches can give the same total; only the realistic branch is allowed.
        ok = np.add.outer(GRID, GRID) >= MIN_SUM
        i, j = np.unravel_index(np.argmin(np.where(ok, err(G1, G2), 99)), G1.shape)
        d = np.linspace(-.01, .01, 21)
        a, b = np.meshgrid(np.clip(GRID[i] + d, .4, .8), np.clip(GRID[j] + d, .4, .8), indexing="ij")
        e = err(self.interp(G1, a, b), self.interp(G2, a, b)) + np.where(a + b >= MIN_SUM - .001, 0, 99)
        k = np.unravel_index(np.argmin(e), e.shape)
        return float(a[k]), float(b[k]), float(e[k]) ** .5
