"""Masking boundary of the limit-triggered step-down rule (steelman round 1, 2026-11-16; internal critique A MAJOR 2).

For each of the 105 fault-study cells (cycle 50, the charges of experiments/rf_aged_faults.py), an undeclared
step-down is injected into a fast step: from throughput q* on, the samples at the declared level are set to 0.91 of
it (the ratio of the recorded 4.55C step-downs to 5C) until the end of that step. The voltage of the last sample
before the step-down is set to v (3.50 to 3.60 V); all other samples are unchanged. Step: step 1 at q* = Q1 - 8 % if
Q1 >= 20 %, otherwise step 2 at q* = (Q1 + 80) / 2. Variant "pause": one zero-current sample is inserted at the
step-down (the current of the first edited sample is set to 0), which exercises PAUSE_TRIG.
Each edited charge goes through the automaton and the decision table (rf_aged_faults.check, paper flags). Outcome:
deviation (the step-down is reported), insufficient evidence (masked as after-the-limit or cut), taper, conforming.
The edit is unphysical by construction (one voltage sample is moved); it isolates the rule.
Output: results/MASKING_BOUNDARY.md, results/masking_boundary.csv
usage: F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/masking_boundary.py [--workers 4]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import abstraction_causal as A
import fault_injection as FI
from declared_protocol import observable
from rf_aged_faults import check

VS = [3.50, 3.55, 3.58, 3.59, 3.592, 3.594, 3.5944, 3.5946, 3.595, 3.597, 3.599, 3.600]
RATIO = 0.91


def edit(C1, Q1, C2, raw, v, pause):
    t, V, I, T = (x.copy() for x in raw)
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    if Q1 >= 20:
        lev, qs, qe = C1, Q1 - 8.0, Q1
    else:
        lev, qs, qe = C2, (Q1 + 80.0) / 2, 80.0
    on = (np.abs(I - lev) <= FI.TOL * lev) & (q >= qs) & (q < qe) & (V < 3.59)
    idx = np.flatnonzero(on)
    if idx.size < 5 or idx[0] == 0:
        raise IndexError
    k = idx[0]
    V[k - 1] = v
    I[idx] = RATIO * lev
    if pause:
        I[k] = 0.0
    return (t, V, I, T), (1 if Q1 >= 20 else 2)


def job(r):
    z = np.load(os.path.join(ROOT, "data/processed", r["batch"], f"cell{int(r['cell']):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    j = nos.index(FI.CYCLE)
    raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
    raw = [x[FI.charge_window(*raw)] for x in raw]
    C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
    _, bcat, _ = check(FI.CYCLE, raw, C1, Q1, C2)
    rows = []
    for pause in (False, True):
        for v in VS:
            try:
                ed, step = edit(C1, Q1, C2, raw, v, pause)
            except IndexError:
                continue
            _, cat, vstep = check(FI.CYCLE, ed, C1, Q1, C2)
            rows.append({"batch": r["batch"], "cell": int(r["cell"]), "step": step, "v": v, "pause": pause,
                         "base_cat": bcat[0] if bcat else "conforming",
                         "cat": cat[0] if cat else "conforming", "cause": cat[1] if cat else None, "vlim_step": vstep})
    return rows


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rs = [dict(batch=r.batch, cell=int(r.cell), C1=r.C1, Q1=r.Q1, C2=r.C2) for r in d.itertuples()
          if not (abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05)]
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    with Pool(w) as p:
        R = pd.DataFrame([x for o in p.map(job, rs) for x in o])
    R.to_csv(os.path.join(ROOT, "results/masking_boundary.csv"), index=False)
    R0 = R[R.base_cat == "conforming"]
    t = (R0.groupby(["pause", "v"]).cat.value_counts(normalize=True).unstack(fill_value=0).round(3))
    t["n"] = R0.groupby(["pause", "v"]).size()
    L = ["# Masking boundary of the limit-triggered step-down rule (experiments/masking_boundary.py)", "",
         f"cycle {FI.CYCLE}; {R.groupby(['batch', 'cell']).ngroups} cells; edits on charges whose unedited category is "
         f"conforming ({R0.groupby(['batch', 'cell']).ngroups} cells); threshold VMAX - DV_TRIG = {A.VMAX - A.DV_TRIG:.4f} V; "
         f"step-down to {RATIO} of the declared level", "",
         "Share of edited charges by category (deviation = reported, insufficient = masked):", "", t.to_markdown(), "",
         "Causes (pause = False):", "",
         R0[~R0.pause].groupby("v").cause.value_counts().unstack(fill_value=0).to_markdown()]
    open(os.path.join(ROOT, "results/MASKING_BOUNDARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
