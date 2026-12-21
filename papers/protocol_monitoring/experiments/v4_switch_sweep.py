"""Red team v4 R2-R4 (2026-11-14): switch-shift sweep with the late shift defined in edited throughput, conclusive
detections, alarms on in-band shifts, and the run-length allowance of the throughput-aware checker.

fault_injection.py defines F2b ("C1 held to Q1 + s") on the throughput of the unedited current, so the edited
switch lies at about Q1 + s C1/C2. Here F2b holds C1 until the throughput of the edited current reaches Q1 + s, so
s is the real shift. F2a is unchanged (its edit does not change the throughput before the switch).
Shifts up to the start tolerance eps = 2 % lie inside the band: an alarm there is a false alarm.

For every run: PROTO (any new verdict), PROTO_conclusive (a new verdict other than startInconclusive), and the
throughput-aware checker QSTATIC at run-length allowances of 0, 1, 2, 3, 5 and 8 s (credited only if the unedited
charge raises no alarm at the same allowance). The level and plateau faults of fault_injection.SWEEP are run for
QSTATIC at every allowance as well.
Output: results/v4_switch_sweep.json, results/V4_SWITCH_SWEEP.md
usage: .venv/bin/python experiments/v4_switch_sweep.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import e1_qstatic as E
import fault_injection as FI
from declared_protocol import DEADLINE_FIX, observable
SUF = "_dl" if DEADLINE_FIX else ""

SHIFTS = [0.5, 1.0, 1.5, 1.75, 2.0, 2.25, 2.5, 3.0, 4.0, 5.0]
ALLOW = [0.0, 1.0, 2.0, 3.0, 5.0, 8.0]
EPS = 2.0


def f2b_exact(C1, Q1, C2, t, V, I, T, s):
    t, V, I, T = t.copy(), V.copy(), I.copy(), T.copy()
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    s2 = (q > Q1 + 0.3) & (q < 79.7) & ((np.abs(I - C2) <= FI.TOL * C2 + 0.1) | (V >= 3.59))
    idx = np.flatnonzero(s2)
    if idx.size == 0:
        raise IndexError
    qe = q[idx[0] - 1]
    prev_t = ts[idx[0] - 1]
    # ramp samples between Q1 and the first s2 sample keep their value; hold C1 from the first s2 sample on
    for j in range(idx[0], len(I)):
        if not s2[j] or qe >= Q1 + s:
            break
        I[j] = C1
        qe += 100.0 * C1 * (ts[j] - prev_t) / 3600.0
        prev_t = ts[j]
    return (t, V, I, T), ts[idx[0]]


def qs_all(C1, Q1, C2, tr):
    out = {}
    for a in ALLOW:
        E.TRANSIENT_S = a
        out[a] = E.run_qstatic(C1, Q1, C2, *tr) is not None
    return out


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows, base_rows = [], []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        j = list(nos).index(FI.CYCLE)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        bh, _ = FI.run_proto(r.C1, r.Q1, r.C2, *raw)
        bkeys = {(h["obligation"], h["step"]) for h in bh}
        bq = qs_all(r.C1, r.Q1, r.C2, raw)
        base_rows.append({"batch": r.batch, "cell": int(r.cell), **{f"QS_{a:g}": v for a, v in bq.items()}})
        runs = [("F2a", s, lambda s=s: FI.inject("F2a", r.C1, r.Q1, r.C2, *raw, mag=s)) for s in SHIFTS]
        runs += [("F2b", s, lambda s=s: f2b_exact(r.C1, r.Q1, r.C2, *raw, s)) for s in SHIFTS]
        runs += [(f, m, lambda f=f, m=m: FI.inject(f, r.C1, r.Q1, r.C2, *raw, mag=m))
                 for f in ("F1a", "F1b", "F6") for m in FI.SWEEP[f]]
        for f, m, fn in runs:
            try:
                ed, _ = fn()
            except IndexError:
                continue
            hits, _ = FI.run_proto(r.C1, r.Q1, r.C2, *ed)
            new = [h for h in hits if (h["obligation"], h["step"]) not in bkeys]
            q = qs_all(r.C1, r.Q1, r.C2, ed)
            rows.append({"batch": r.batch, "cell": int(r.cell), "fault": f, "mag": m, "PROTO": bool(new),
                         "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in new),
                         "PROTO_deadline": any(h["obligation"] == "switchDeadline" for h in new),
                         **{f"QS_{a:g}": bool(v and not bq[a]) for a, v in q.items()}})
        print(r.batch, r.cell, flush=True)
    R, B = pd.DataFrame(rows), pd.DataFrame(base_rows)
    cols = ["PROTO", "PROTO_conclusive", "PROTO_deadline"] + [f"QS_{a:g}" for a in ALLOW]
    t = R.groupby(["fault", "mag"])[cols].mean().round(3)
    t["n"] = R.groupby(["fault", "mag"]).size()
    fa = B[[f"QS_{a:g}" for a in ALLOW]].mean().round(3)
    inband = R[R.fault.isin(["F2a", "F2b"]) & (R.mag <= EPS)]
    ib = inband.groupby("fault")[cols].mean().round(3)
    out = {"cells": len(B), "runs": len(R), "qstatic_false_alarm_unedited": fa.to_dict(), "table": t.reset_index().to_dict("records"),
           "in_band_alarm_rate": ib.reset_index().to_dict("records"), "runs_detail": rows}
    json.dump(out, open(os.path.join(ROOT, f"results/v4_switch_sweep{SUF}.json"), "w"), indent=1, default=str)
    L = ["# Switch sweep with the late shift in edited throughput (experiments/v4_switch_sweep.py, red team v4 R2-R4)", "",
         f"cycle {FI.CYCLE}, {len(B)} cells, {len(R)} runs. Shifts <= {EPS} % lie inside the start band (alarms are false alarms).",
         "QS_a: throughput-aware checker with run-length allowance a seconds, credited only if the unedited charge has no alarm.", "",
         "False alarms of QSTATIC on the unedited charges, by allowance:", "", fa.to_frame("false_alarm").to_markdown(), "",
         t.to_markdown(), "", "Alarm rate on in-band shifts (<= 2 %), pooled over sizes:", "", ib.to_markdown()]
    open(os.path.join(ROOT, f"results/V4_SWITCH_SWEEP{SUF}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
