"""Rater helper for results/adjudication_stl_r1 (2026-11-16): raw samples of one sampled charge, no monitor verdict.
Columns: k, time from charge start (s), throughput q (% of 1.1 Ah, integrated current), current (C-rate), voltage (V),
dt to next sample (s).
usage (from papers/paper_stl_charging):
  ../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py S007 [q_from q_to]
  ../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py S007 --steps
  ../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py S007 --cycle 650"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
IET = os.path.join(ROOT, "..", "paper_iet_cps_fastcharge")

a = sys.argv[1:]
S = pd.read_csv(os.path.join(ROOT, "results/adjudication_stl_r1/SAMPLE.csv")).set_index("ID")
r = S.loc[a[0]]
cyc = int(a[a.index("--cycle") + 1]) if "--cycle" in a else int(r.cycle)
sub = {"severson": os.path.join("data/processed", str(r.batch)), "attia": "data/processed_attia/2019-01-24",
       "hust": "data/processed_hust/hust"}[r.dataset]
z = np.load(os.path.join(IET, sub, f"cell{int(r.cell):03d}.npz"))
o, nos = z["offsets"], list(z["cycle_no"])
j = nos.index(cyc)
t, V, I = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVI")
on = np.flatnonzero(I > 0.05)
a0 = on[0]
neg = np.flatnonzero(I[a0:] < -0.05)
e = a0 + (neg[0] if neg.size else len(I) - a0)
t, V, I = t[a0:e], V[a0:e], I[a0:e]
ts = 60.0 * t
ts = ts - ts[0]
dtp = np.diff(ts, prepend=ts[0])
q = np.cumsum(np.where(dtp <= 60, 100.0 * np.clip(I, 0, None) * dtp / 3600.0, 0.0))
dt = np.append(np.diff(ts), np.nan)
print(f"{a[0]} {r.dataset} cell {int(r.cell)} cycle {cyc} declared {r.declared}; {len(t)} samples; max V {V.max():.4f}")
print("k\tt_s\tq_pct\tI_C\tV\tdt_next_s")
if "--steps" in a:
    keep = sorted(set(np.flatnonzero(np.abs(np.diff(I)) > 0.1).tolist()) | set(np.flatnonzero(dt > 60).tolist()))
    keep = sorted({k + d for k in keep for d in (-2, -1, 0, 1, 2) if 0 <= k + d < len(t)})
else:
    lo, hi = (float(a[1]), float(a[2])) if len(a) >= 3 and not a[1].startswith("--") else (-1, 1e9)
    keep = [k for k in range(len(t)) if lo <= q[k] <= hi]
for k in keep:
    print(f"{k}\t{ts[k]:.1f}\t{q[k]:.2f}\t{I[k]:.3f}\t{V[k]:.4f}\t{dt[k]:.1f}")
