"""Rater helper for the deviation sample of steelman round 2 (2026-11-16): raw samples of one charge, without any
monitor verdict. Columns: k, time from charge start (s), throughput q (% of 1.1 Ah), current (C-rate), voltage (V),
dt to next sample (s).
usage: .venv/bin/python experiments/dev_r2_trace.py D007 [q_from q_to]   (default: every sample)
       .venv/bin/python experiments/dev_r2_trace.py D007 --steps        (current changes > 0.1C and gaps > 60 s)
       .venv/bin/python experiments/dev_r2_trace.py D007 --cycle 650     (same cell, another cycle)"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI

a = sys.argv[1:]
S = pd.read_csv(os.path.join(ROOT, "results/adjudication_dev_r2/SAMPLE.csv")).set_index("ID")
r = S.loc[a[0]]
if r.dataset == "Severson":
    path = os.path.join(ROOT, "data/processed", r.cell_id.split("/")[0], f"cell{int(r.cell):03d}.npz")
else:
    path = os.path.join(ROOT, {"HUST": "data/processed_hust/hust", "Attia": "data/processed_attia/2019-01-24"}[r.dataset],
                        f"cell{int(r.cell):03d}.npz")
cyc = int(a[a.index("--cycle") + 1]) if "--cycle" in a else int(r.cycle)
z = np.load(path)
o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(cyc)
t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
ts = 60.0 * t; ts = ts - ts[0]
q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
dt = np.append(np.diff(ts), np.nan)
print(f"{a[0]} {r.dataset} cell {r.cell_id} cycle {cyc} declared {r.policy_decl}; {len(t)} samples; max V {V.max():.4f}")
print("k\tt_s\tq_pct\tI_C\tV\tdt_next_s")
if "--steps" in a:
    keep = sorted(set(np.flatnonzero(np.abs(np.diff(I)) > 0.1).tolist()) | set(np.flatnonzero(dt > 60).tolist()))
    keep = sorted({k + d for k in keep for d in (-2, -1, 0, 1, 2) if 0 <= k + d < len(t)})
else:
    lo, hi = (float(a[1]), float(a[2])) if len(a) >= 3 and not a[1].startswith("--") else (-1, 1e9)
    keep = [k for k in range(len(t)) if lo <= q[k] <= hi]
for k in keep:
    print(f"{k}\t{ts[k]:.1f}\t{q[k]:.2f}\t{I[k]:.3f}\t{V[k]:.4f}\t{dt[k]:.1f}")
