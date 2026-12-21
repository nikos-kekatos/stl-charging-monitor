"""S5 conformal lower bound (steelman review r3, internal critique A M3, 2026-11-16): is the enclosure's lower bound on the
first-limit throughput tighter than a one-sided conformal bound built from recent outcomes of the same cell?

Population: results/s4_predictions.csv.gz rows used by s5_split.py / s5_calibrate.py (cycles > 25, q_lo defined,
4.36C cells excluded). Outcome y = q_lim, censored at 78 (no limit before 78 %). A lower bound L misses when
L - TOL > y (TOL = 1 %, s5_calibrate.TOL). Slack on a limited charge: y - L (percentage points).
Bounds:
  REACH          q_lo of the sound enclosure (no calibration)
  PERSIST-k      q_lim(n - 1) - k (78 if the previous cycle reached no limit)
  ROLLMIN-k      min of q_lim over cycles n-10 .. n-1 of the cell (78 where none) - k
k is set two ways, both targeting the enclosure's lower-side miss rate on limited charges (alpha_R, which is 0):
  matched        the smallest k whose miss rate on all limited charges is at most alpha_R (set on the evaluation
                 data, as the headroom threshold of S4c)
  split          five random half splits by cell: k is the ceil((1 - alpha_R)(n + 1))-th smallest score
                 max(0, L0 - TOL - y) of the limited charges of the calibration cells; applied to the other cells
For context also the matched k at miss rates 0.01 and 0.05 (the enclosure misses none).
Cell-clustered 95 % intervals from 1,000 bootstrap resamples of cells for the miss rate and the median slack (matched).
Output: results/S5_CONFORMAL_LB.md, results/s5_conformal_lb.json
usage: ../protocol_monitoring/.venv/bin/python experiments/s5_conformal_lb.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s5_calibrate as C

ROOT = os.path.join(HERE, "..")
W = 10


def load():
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz")).sort_values(["batch", "cell", "cycle"])
    R["y"] = np.minimum(R.q_lim.fillna(np.inf), C.CAP)
    g = R.groupby(["batch", "cell"]).y
    R["persist"] = g.shift(1).fillna(C.CAP)
    R["rollmin"] = g.transform(lambda s: s.shift(1).rolling(W, min_periods=1).min()).fillna(C.CAP)
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R["q_lo"] = R.q_lo.astype(float)
    R["band"] = R.cycle.map(C.band)
    R["lim"] = R.y < C.CAP
    # first episodes: limited cycles with no limited cycle among the previous 10 of the cell (s5_calibrate)
    fo = np.zeros(len(R), bool)
    for _, g in R.groupby(["batch", "cell"]):
        lm = g.lim.to_numpy()
        for j in range(10, len(g)):
            if lm[j] and not lm[j - 10:j].any():
                fo[g.index[j]] = True
    R["first"] = fo
    return R


def miss(L, y):
    return (L - C.TOL) > y


def summary(R, L, name):
    lim = R.lim.to_numpy()
    y = R.y.to_numpy()
    m = miss(L, y)
    sl = (y - L)[lim]
    out = {"bound": name, "miss_limited": float(m[lim].mean()), "miss_limited_k": int(m[lim].sum()),
           "slack_med": float(np.median(sl)), "slack_p90": float(np.percentile(sl, 90)),
           "first_miss": float(m[R["first"].to_numpy()].mean()), "first_slack_med": float(np.median((y - L)[R["first"].to_numpy()]))}
    for b, gi in R.groupby("band").groups.items():
        gi = np.asarray(gi)
        gl = gi[lim[gi]]
        if len(gl):
            out[f"slack_med_{b}"] = float(np.median(y[gl] - L[gl]))
            out[f"miss_{b}"] = float(m[gl].mean())
    return out


def kmatch(L0, y, lim, target):
    s = np.maximum(0.0, L0 - C.TOL - y)[lim]
    for k in np.arange(0, 78.01, 0.1):
        if (s > k + 1e-9).mean() <= target:
            return float(round(k, 1))
    return 78.0


def ci(R, L, nb=1000, seed=0):
    rng = np.random.default_rng(seed)
    cells = R[["batch", "cell"]].drop_duplicates().apply(tuple, axis=1).to_list()
    idx = {c: np.flatnonzero((R.batch.to_numpy() == c[0]) & (R.cell.to_numpy() == c[1])) for c in cells}
    y, lim = R.y.to_numpy(), R.lim.to_numpy()
    ms, sm = [], []
    for _ in range(nb):
        pick = rng.integers(0, len(cells), len(cells))
        ii = np.concatenate([idx[cells[p]] for p in pick])
        ii = ii[lim[ii]]
        ms.append(miss(L[ii], y[ii]).mean())
        sm.append(np.median(y[ii] - L[ii]))
    return [float(np.percentile(ms, 2.5)), float(np.percentile(ms, 97.5))], [float(np.percentile(sm, 2.5)), float(np.percentile(sm, 97.5))]


def main():
    R = load()
    y, lim = R.y.to_numpy(), R.lim.to_numpy()
    Lr = R.q_lo.to_numpy()
    rows = [summary(R, Lr, "REACH")]
    alpha = rows[0]["miss_limited"]
    mci, sci = ci(R, Lr)
    rows[0].update(miss_ci=mci, slack_med_ci=sci, k=0.0)
    for nm in ("persist", "rollmin"):
        L0 = R[nm].to_numpy()
        k = kmatch(L0, y, lim, alpha)
        L = L0 - k
        d = summary(R, L, f"{nm.upper()} matched")
        d["k"] = k
        d["miss_ci"], d["slack_med_ci"] = ci(R, L)
        rows.append(d)
        # split conformal by cell
        cells = R[["batch", "cell"]].drop_duplicates().apply(tuple, axis=1).to_numpy()
        res = []
        for sd in range(5):
            rng = np.random.default_rng(sd)
            cal = set(map(tuple, rng.permutation(cells)[: len(cells) // 2]))
            isc = R[["batch", "cell"]].apply(tuple, axis=1).isin(cal).to_numpy()
            s = np.sort(np.maximum(0.0, L0 - C.TOL - y)[isc & lim])
            n = len(s)
            q = s[min(n - 1, int(np.ceil((1 - alpha) * (n + 1))) - 1)]
            Rt = R[~isc].reset_index(drop=True)
            dd = summary(Rt, Rt[nm].to_numpy() - q, nm)
            dd["k"] = float(q)
            res.append(dd)
        D = pd.DataFrame(res)
        for a in (0.01, 0.05):
            ka = kmatch(L0, y, lim, a)
            da = summary(R, L0 - ka, f"{nm.upper()} at miss {a:g}")
            da["k"] = ka
            da["miss_ci"], da["slack_med_ci"] = ci(R, L0 - ka)
            rows.append(da)
        rows.append({"bound": f"{nm.upper()} split (mean of 5)", "k": float(D.k.mean()),
                     "miss_limited": float(D.miss_limited.mean()), "slack_med": float(D.slack_med.mean()),
                     "slack_p90": float(D.slack_p90.mean()), "first_miss": float(D.first_miss.mean()),
                     "first_slack_med": float(D.first_slack_med.mean())})
    T = pd.DataFrame(rows)
    bands = [c for c in T.columns if c.startswith("slack_med_") and c != "slack_med_ci"]
    L = ["# S5 conformal lower bound (experiments/s5_conformal_lb.py; steelman r3 M3)", "",
         f"{len(R)} predicted charges (cycles > 25), {int(lim.sum())} limited, {int(R['first'].sum())} first episodes. "
         f"Enclosure lower-side miss rate on limited charges alpha_R = {alpha:.4f}. A bound misses when L - 1 > y; "
         "slack = y - L on limited charges (points of throughput).", "",
         T[["bound", "k", "miss_limited", "miss_ci", "slack_med", "slack_med_ci", "slack_p90", "first_miss",
            "first_slack_med"]].round(4).to_markdown(index=False), "", "## Median slack by age band (limited charges)", "",
         T[["bound"] + sorted(bands)].round(2).to_markdown(index=False), "", "## Miss rate by age band", "",
         T[["bound"] + sorted(c for c in T.columns if c.startswith("miss_") and c[5].isdigit())].round(4).to_markdown(index=False)]
    open(os.path.join(ROOT, "results/S5_CONFORMAL_LB.md"), "w").write("\n".join(L) + "\n")
    json.dump(rows, open(os.path.join(ROOT, "results/s5_conformal_lb.json"), "w"), indent=1, default=float)
    print("\n".join(L))


if __name__ == "__main__":
    main()
