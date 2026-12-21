"""Phase 3 pilot (after the freeze, exploratory): online warning of the capacity knee.

Signals (causal, per cycle j >= 30 up to the end of life): z(j) = cv(j) - median(cv, cycles 2..5) from the frozen
abstraction run over the full life (data/processed/rv_signals_fulllife.csv), and the summary discharge capacity
Q(j) for the capacity baseline. Knee labels: data/processed/knee_labels.csv (retrospective, never seen online).

Detectors (alarm = first cycle j >= 30 where the statistic exceeds theta):
  STL      past-time property  H_[0,9] ( z(j') - z(j'-25) > theta ): the 25-cycle rise of the constant-voltage
           duration has exceeded theta for 10 consecutive cycles (robustness = min over the last 10 cycles)
  SLOPE    least-squares slope of z over the last 25 cycles
  CUSUM    one-sided CUSUM of the increments of z, drift k = theta / 2 over the mean increment of cycles 6..30,
           alarm when the sum exceeds 20 theta
  EWMA     exponentially weighted mean (lambda 0.1) of z minus its value at cycle 30
  CAPSLOPE minus the least-squares slope of Q over the last 25 cycles (capacity-fade rate; discharge side)
Threshold: per held-out policy, chosen on the other policies as the smallest theta whose early-alarm rate
(alarm before half the knee cycle) is at most EARLY_MAX; leave-one-policy-out. Reported on held-out cells:
warned before the knee, lead time (knee - alarm, cycles and fraction of the knee cycle), early alarms, no alarm.

Output: results/knee_warning.json, results/KNEE.md
usage: .venv/bin/python experiments/knee_warning.py
"""
import json
import os

import h5py
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EARLY_MAX = 0.10
START = 30


def load():
    s = pd.read_csv(os.path.join(ROOT, "data/processed/rv_signals_fulllife.csv"))
    k = pd.read_csv(os.path.join(ROOT, "data/processed/knee_labels.csv"))
    fs, cells = {}, {}
    for r in k.itertuples():
        g = s[(s.batch == r.batch) & (s.cell == r.cell)].set_index("cycle").sort_index()
        n_max = int(min(r.life, g.index.max()))
        cyc = np.arange(1, n_max + 1)
        # causal fill (deep review m9): a gap cycle takes the last valid value, never a later one
        cv = g.cv_s.where(g.gaps == 0).reindex(cyc).ffill().to_numpy(float)
        z = cv - np.nanmedian(cv[1:5])
        f = fs.setdefault(r.batch, h5py.File(os.path.join(ROOT, "data/raw", f"{r.batch}_batchdata_updated_struct_errorcorrect.mat"), "r"))
        Q = np.asarray(f[f["batch"]["summary"][int(r.cell), 0]]["QDischarge"]).ravel()
        Qc = pd.Series(Q[1:n_max + 1] if Q.size > n_max else np.pad(Q[1:], (0, n_max + 1 - Q.size), constant_values=np.nan))
        Qc = Qc.where((Qc > 0.5) & (Qc < 1.2)).ffill().to_numpy(float)
        cells[(r.batch, int(r.cell))] = {"policy": r.policy, "knee": r.knee, "life": r.life, "z": z, "Q": Qc}
    return cells


def stat(method, x, Q):
    n = len(x)
    out = np.full(n, -np.inf)
    if method == "STL":
        rise = np.full(n, np.nan)
        rise[25:] = x[25:] - x[:-25]
        for j in range(START + 9, n):
            out[j] = np.nanmin(rise[j - 9:j + 1])
    elif method in ("SLOPE", "CAPSLOPE"):
        y = x if method == "SLOPE" else -Q
        t = np.arange(25) - 12.0
        for j in range(START, n):
            out[j] = float(np.dot(t, y[j - 24:j + 1] - y[j - 24:j + 1].mean()) / np.dot(t, t))
    elif method == "EWMA":
        e = x[START]
        for j in range(START, n):
            e = 0.9 * e + 0.1 * x[j]
            out[j] = e - x[START]
    return out


def alarm(method, c, theta):
    x, Q = c["z"], c["Q"]
    if method == "CUSUM":
        d = np.diff(x, prepend=x[0])
        mu = np.nanmean(d[5:START])
        S = 0.0
        for j in range(START, len(x)):
            S = max(0.0, S + d[j] - mu - theta / 2)
            if S > 20 * theta:
                return j + 1
        return None
    s = c.setdefault("stat", {}).get(method)
    if s is None:
        s = stat(method, x, Q); c["stat"][method] = s
    i = np.flatnonzero(s > theta)
    return int(i[0] + 1) if i.size else None


GRIDS = {"STL": np.linspace(-20, 60, 161), "SLOPE": np.linspace(-1, 3, 161), "CUSUM": np.linspace(0.1, 10, 100),
         "EWMA": np.linspace(-40, 120, 161), "CAPSLOPE": np.linspace(-4e-4, 4e-4, 161)}
# grids include negative thresholds so that no detector is held back by the lower end of its grid


def evaluate(cells):
    pols = sorted({c["policy"] for c in cells.values()})
    res = {}
    for m, grid in GRIDS.items():
        al = {k: [alarm(m, c, th) for th in grid] for k, c in cells.items()}
        rows = []
        for p in pols:
            tr = [k for k, c in cells.items() if c["policy"] != p]
            te = [k for k, c in cells.items() if c["policy"] == p]
            th_i = None
            for i in range(len(grid)):
                early = np.mean([al[k][i] is not None and al[k][i] < 0.5 * cells[k]["knee"] for k in tr])
                if early <= EARLY_MAX:
                    th_i = i; break
            for k in te:
                a = al[k][th_i] if th_i is not None else None
                kn = cells[k]["knee"]
                rows.append({"cell": "|".join(map(str, k)), "alarm": a, "knee": kn, "life": cells[k]["life"],
                             "early": a is not None and a < 0.5 * kn, "warned": a is not None and 0.5 * kn <= a <= kn,
                             "late": a is not None and a > kn, "none": a is None,
                             "lead": (kn - a) if a is not None else None, "lead_frac": ((kn - a) / kn) if a is not None else None,
                             "theta": float(grid[th_i]) if th_i is not None else None})
        R = pd.DataFrame(rows)
        R["policy"] = [cells[tuple([x.split("|")[0], int(x.split("|")[1])])]["policy"] for x in R.cell]
        w = R[R.warned]
        res[m] = {"cells": len(R), "warned_before_knee": float(R.warned.mean()), "early": float(R.early.mean()),
                  "late": float(R.late.mean()), "no_alarm": float(R.none.mean()),
                  "lead_median_cycles": float(w.lead.median()) if len(w) else None,
                  "lead_median_frac_of_knee": float(w.lead_frac.median()) if len(w) else None,
                  "alarm_frac_of_life_median": float((R.alarm / R.life).median()) if R.alarm.notna().any() else None,
                  "theta_median": float(R.theta.median()) if R.theta.notna().any() else None,
                  "theta_at_grid_floor": float((R.theta == grid[0]).mean()) if R.theta.notna().any() else None,
                  "theta_at_grid_end": float(((R.theta == grid[0]) | (R.theta == grid[-1])).mean()) if R.theta.notna().any() else None,
                  "no_threshold_folds": int(R.theta.isna().sum()),
                  "rows": R[["cell", "policy", "warned", "early", "late", "none", "lead"]].to_dict("records")}
    return res


def mcnemar(res):
    """Exact McNemar test (two-sided binomial on discordant cells) of 'warned before the knee', STL against the
    other detectors, paired over the same held-out cells."""
    from scipy.stats import binomtest
    W = {m: pd.DataFrame(r["rows"]).set_index("cell").warned for m, r in res.items()}
    out = {}
    for m in W:
        if m == "STL":
            continue
        a, b = W["STL"], W[m].reindex(W["STL"].index)
        n10, n01 = int((a & ~b).sum()), int((~a & b).sum())
        out[f"STL_vs_{m}"] = {"stl_only": n10, "other_only": n01,
                              "p": float(binomtest(n10, n10 + n01, 0.5).pvalue) if n10 + n01 else 1.0}
    return out


def main():
    cells = load()
    res = evaluate(cells)
    out = {"early_max": EARLY_MAX, "start": START, "methods": res, "mcnemar_warned": mcnemar(res),
           "knee_median": float(np.median([c["knee"] for c in cells.values()]))}
    json.dump(out, open(os.path.join(ROOT, "results/knee_warning.json"), "w"), indent=1)
    t = pd.DataFrame({m: {k: v for k, v in r.items() if k != "rows"} for m, r in res.items()}).T
    L = ["# Knee early-warning pilot (Phase 3, exploratory), experiments/knee_warning.py", "",
         f"cells {len(cells)}; thresholds leave-one-policy-out with early alarms (before half the knee) <= {EARLY_MAX}", "",
         t.round(3).to_markdown(), "", f"McNemar (warned before the knee, paired over cells): {out['mcnemar_warned']}"]
    open(os.path.join(ROOT, "results/KNEE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
