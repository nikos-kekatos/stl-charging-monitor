"""S2a F9 check (r1 review, 2026-11-15): why are some runs with one injected 3.62 V sample satisfied? For each satisfied
run, test whether the spike sample is ever held on the 1 s grid (the hold shows the last raw sample at or before a grid
point, so a raw sample followed by another in the same second is never seen).
Output: results/S2A_F9_HIDDEN.md
usage: VLIM_MIN=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2a_f9_hidden.py
"""
import sys, os
os.environ["F2B_EXACT"] = "1"; os.environ["DEADLINE_FIX"] = "1"; os.environ["VLIM_MIN"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import numpy as np, pandas as pd, stl_monitor as M
sys.path.insert(1, os.path.join(M.IET, "experiments"))
import fault_injection as FI
R = pd.read_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz"))
F = R[(R.fault == "F9") & R.mag.isna()]
out = [f"F9 verdicts: {F.stl.value_counts().to_dict()}"]
hidden = 0
d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
cnt = {}
for r in F[F.stl == "sat"].itertuples():
    x = d[(d.batch == r.batch) & (d.cell == r.cell)].iloc[0]
    z = np.load(os.path.join(M.IET, "data/processed", r.batch, f"cell{r.cell:03d}.npz")); o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(r.cycle)
    raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]; w = FI.charge_window(*raw); raw = [a[w] for a in raw]
    (t, V, I, T), t0 = FI.inject("F9", x.C1, x.Q1, x.C2, *raw)
    cr = M.charge_raw(t, V, I); S = M.grid(*cr)
    k = int(np.argmax(cr[1])); ts = cr[0]
    gi = np.flatnonzero(S["V"] >= 3.61)
    why = "held at grid" if gi.size else "not on grid"
    if gi.size: why += f", G={S['G'][gi].tolist()}, age={np.round(S['age'][gi],2).tolist()}"
    dts = np.diff(ts)
    hidden += why == "not on grid"
    out.append(f"{r.batch}/{r.cell} cycle {r.cycle}: next raw sample after {round(dts[k], 3) if k < len(dts) else None} s; {why}")
n = int((F.stl == "sat").sum())
out.insert(1, f"satisfied F9 runs: {n}; spike never held on the 1 s grid: {hidden}")
open(os.path.join(ROOT, "results/S2A_F9_HIDDEN.md"), "w").write("# S2a F9 runs that are satisfied (experiments/s2a_f9_hidden.py)\n\n" + "\n".join("- " + x for x in out) + "\n")
print("\n".join(out[:2]))
