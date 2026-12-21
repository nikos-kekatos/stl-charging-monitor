"""Calibration target for the P1 simulator (2026-10-30), fixed before any calibration run.

From the recorded data only: for each cell with an observable two-step policy and C1 > 1.05C (the P1 policy set),
cycle 50 (as in fault_injection.py), the charge throughput q at which the voltage first reaches 3.6 V
before q = 80 % (the end of the fast steps), or none. The simulator is calibrated so that its nominal charges
match these statistics; the protocol monitor is never run during calibration.
"""
import json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
from declared_protocol import observable

d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
e = d[(abs(d.C1 - d.C2) > 1e-9) & (d.C1 > 1.05)]
e = e[[observable(a, b) for a, b in zip(e.C1, e.C2)]]
rows = []
for r in e.itertuples():
    z = np.load(os.path.join(ROOT, f"data/processed/{r.batch}/cell{int(r.cell):03d}.npz"))
    cyc = list(z["cycle_no"])
    if 50 not in cyc:
        continue
    o = z["offsets"]; j = cyc.index(50)
    t, V, I = [z[k][o[j]:o[j + 1]] for k in ("t", "V", "I")]
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    hit = np.flatnonzero((V >= 3.599) & (q < 80.0))
    rows.append({"policy": r.policy, "C1": r.C1, "Q1": r.Q1, "C2": r.C2, "batch": r.batch, "cell": int(r.cell),
                 "limited": bool(hit.size), "q_hit": float(q[hit[0]]) if hit.size else None})
R = pd.DataFrame(rows)
P = R.groupby(["policy", "C1", "Q1", "C2"]).agg(limited=("limited", "mean"), q_hit=("q_hit", "median")).reset_index()
out = {"cells": len(R), "policies": len(P), "share_cells_limited": float(R.limited.mean()),
       "share_policies_limited_majority": float((P.limited > 0.5).mean()),
       "q_hit_quantiles_limited": R.q_hit.dropna().quantile([0.1, 0.25, 0.5, 0.75, 0.9]).round(1).to_dict(),
       "per_policy": P.to_dict("records"), "per_cell": rows}
json.dump(out, open(os.path.join(HERE, "target.json"), "w"), indent=1)
print({k: v for k, v in out.items() if not k.startswith("per_")})
