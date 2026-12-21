"""Red-team 2026-11-18, item 6: split conformal calibration with one score per cell.

Scores, intervals and population as in s5_calibrate.py. The score of a cell is the largest score over its predicted
cycles (> 25), so a margin k calibrated on half of the cells covers every cycle of a new cell with probability at least
1 - alpha when cells are exchangeable (split conformal on cell-level scores; cycles within a cell may be dependent).
Five random splits by cell, seed 20261118. Reported per predictor: k, the share of test cells with every cycle
covered, per-cycle miscoverage and width by cycle range. Writes results/S5_CELLCONF.md.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s5_calibrate as C

ROOT = os.path.join(HERE, "..")
R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
R["q_lo"] = R.q_lo.astype(float)
R["band"] = R.cycle.map(C.band)
iv, y = C.intervals(R)
S = {k: np.array([C.score(a, b, c) for a, b, c in zip(lo, hi, y)]) for k, (lo, hi) in iv.items()}
key = (R.batch + "|" + R.cell.astype(str)).to_numpy()
cells = np.unique(key)
rng = np.random.default_rng(20261118)
rows, summ = [], []
for meth in S:
    cs = pd.Series(S[meth]).groupby(key).max()
    for rep in range(5):
        idx = rng.permutation(len(cells))
        cal, te = cells[idx[: len(cells) // 2]], cells[idx[len(cells) // 2:]]
        s = np.sort(cs[cal].to_numpy())
        r = int(np.ceil((len(s) + 1) * (1 - C.ALPHA)))
        kq = s[r - 1] if r <= len(s) else np.inf
        summ.append({"method": meth, "rep": rep, "k": kq, "cells_covered": float((cs[te] <= kq + 1e-9).mean())})
        tsel = np.isin(key, te)
        for b in R.band.unique():
            ii = np.flatnonzero(tsel & (R.band == b).to_numpy())
            rows.append({"method": meth, "band": b, "mis": float((S[meth][ii] > kq + 1e-9).mean()),
                         "width": float(np.mean([C.width(iv[meth][0][i], iv[meth][1][i], min(kq, C.CAP)) for i in ii]))})
Sm = pd.DataFrame(summ).groupby("method").agg(k_mean=("k", "mean"), k_min=("k", "min"), k_max=("k", "max"),
                                              cells_covered=("cells_covered", "mean")).round(3)
T = pd.DataFrame(rows).groupby(["method", "band"]).mean().round(4).unstack("band")
order = [f"{a}-{b if b < 99999 else 'end'}" for a, b in C.BANDS]
T = T.reindex(columns=[(v, b) for v in ("mis", "width") for b in order if (v, b) in T.columns])
L = ["# Split conformal with one score per cell (experiments/rf_s5_cellconf.py)", "",
     f"{len(R)} cycles of {len(cells)} cells; alpha {C.ALPHA}; cell score = max over its cycles; five splits by cell.",
     "cells_covered = share of test cells whose every cycle is covered (guarantee >= 0.9 under exchangeable cells).", "",
     Sm.to_markdown(), "", "Per-cycle miscoverage and width (mean over splits):", "", T.to_markdown()]
open(os.path.join(ROOT, "results/S5_CELLCONF.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
