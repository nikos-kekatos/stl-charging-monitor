"""Edit positions of the exact late-switch fault (steelman round 1, 2026-11-16; audit item U2).

For the cycle-50 charges of experiments/v4_switch_sweep.py (same cells, same f2b_exact edit), the share of runs whose
last sample at the old level C1 lies past the start band edge Q1 + eps (eps = 2 %), in integrated throughput of the
edited current, by nominal shift s. Output: results/EDIT_POSITIONS.md
usage: .venv/bin/python experiments/edit_positions.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
from declared_protocol import observable
from v4_switch_sweep import f2b_exact, EPS


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        j = list(nos).index(FI.CYCLE)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        for s in (0.5, 1.0, 1.5, 1.75, 2.0):
            try:
                (t, V, I, T), _ = f2b_exact(r.C1, r.Q1, r.C2, *raw, s)
            except IndexError:
                continue
            ts = 60.0 * t
            q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
            old = np.flatnonzero((np.abs(I - r.C1) <= FI.TOL * r.C1) & (q < 80))
            ql = q[old[-1]] if old.size else np.nan
            rows.append({"batch": r.batch, "cell": int(r.cell), "s": s, "q_last_old": ql, "past_band": bool(ql > r.Q1 + EPS)})
    R = pd.DataFrame(rows)
    t = R.groupby("s").agg(n=("cell", "size"), past_band=("past_band", "mean")).round(3)
    L = ["# Edit positions of the exact late-switch fault (experiments/edit_positions.py)", "",
         f"cycle {FI.CYCLE}, {R.cell.size and R.groupby(['batch','cell']).ngroups} cells; past_band = last sample at C1 lies past Q1 + {EPS} %", "",
         t.to_markdown()]
    open(os.path.join(ROOT, "results/EDIT_POSITIONS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
