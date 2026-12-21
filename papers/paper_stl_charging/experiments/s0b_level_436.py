"""S0b (r1 review, 2026-11-15): plateau current of the four excluded 4.8C(80%)-4.8C cells (2018-04-12 cells 7, 10, 16,
45), so that the paper can name them by their measured level. Per charge: median current of the fast-step samples
below VL_P (q between 5 and 75 %); per cell: median over cycles 1-25 and over all cycles.
Output: results/S0B_LEVEL_436.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s0b_level_436.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
L = ["# S0b: measured fast-step level of the four excluded cells (experiments/s0b_level_436.py)", "",
     "| cell | cycles | median level cycles 1-25 (C) | median level all cycles (C) | min | max | in A (x 1.1 Ah) |",
     "|---|---|---|---|---|---|---|"]
for c in (7, 10, 16, 45):
    lev = []
    for n, (t, V, I, T) in M.cell_cycles("2018-04-12", c):
        raw = M.charge_raw(t, V, I)
        if raw is None:
            continue
        ts, Vr, Ir, q = raw
        m = (q > 5) & (q < 75) & (Vr < M.VL_P) & (Ir > 1.05)
        if m.sum() >= 5:
            lev.append((n, float(np.median(Ir[m]))))
    a = np.array([x[1] for x in lev]); d = np.array([x[1] for x in lev if x[0] <= 25])
    L.append(f"| 2018-04-12/{c} | {len(lev)} | {np.median(d):.4f} | {np.median(a):.4f} | {a.min():.4f} | {a.max():.4f} | "
             f"{1.1 * np.median(a):.3f} |")
open(os.path.join(ROOT, "results/S0B_LEVEL_436.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
