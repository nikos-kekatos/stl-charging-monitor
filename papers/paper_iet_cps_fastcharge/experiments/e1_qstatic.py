"""Experiment E1 (red team v3 A-M1, 2026-11-01, exploratory): a throughput-aware per-sample checker (QSTATIC).

QSTATIC is the per-sample checker of fault_injection.py (STATIC) given the logged throughput q (per cent of
nominal capacity, integrated from the logged current since the charge start, as in the fault editor and the
monitor). It keeps no state other than q and has no notion of steps, confirmation or order. Each charging sample
must be within the level band max(3 % of C, 0.05C) of a level allowed at its q:
    q <  Q1 - eps_Q            {C1}
    |q - Q1| <= eps_Q          {C1, C2}
    Q1 + eps_Q < q < 80 - eps_Q {C2}
    |q - 80| <= eps_Q          {C2, 1C}
    q >  80 + eps_Q            {1C}
with eps_Q = 2 % (the monitor's transition band) and the exemptions of STATIC: I <= 0.05C, the voltage-limited
taper (V >= 3.59 V), ramp samples (|dI| > 0.2C to a neighbour), runs of out-of-band samples shorter than 3 s;
sampling gaps > 60 s are flagged.

Runs on
  R  the recorded fault set (cycle 50, 105 cells, F1-F9) and the recorded size sweep, edited by fault_injection.inject;
  S  the calibrated simulator traces of P1 (experiments/phys/out/traces.npz, onsets from p1_jobs), and the
     uncalibrated ones (traces_uncal.npz) for false alarms.
Credited as for STATIC: a detection on a run counts only if the unedited (nominal) charge raises no QSTATIC alarm.
Output: results/e1_qstatic.json, results/E1_QSTATIC.md
usage: .venv/bin/python experiments/e1_qstatic.py
"""
import glob
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import abstraction_causal as A
import fault_injection as FI
from declared_protocol import EPS_Q, END_FAST, LEVEL_TOL_ABS, LEVEL_TOL_REL, observable

TRANSIENT_S = float(os.environ.get("TRANSIENT_S", FI.TRANSIENT_S))   # E1b: 0 = no run-length allowance
SUFOUT = ("" if TRANSIENT_S == FI.TRANSIENT_S else f"_tr{TRANSIENT_S:g}") + ("_f2bx" if FI.F2B_EXACT else "")


def band(C):
    return max(LEVEL_TOL_REL * C, LEVEL_TOL_ABS)


def run_qstatic(C1, Q1, C2, t, V, I, T, eps=EPS_Q):
    """First alarm time (s) of the throughput-aware per-sample check, or None."""
    return run_qstatic_n([C1, C2], [Q1], t, V, I, T, eps=eps)


def run_qstatic_n(levels, switches, t, V, I, T, eps=EPS_Q, Qc=None):
    """QSTATIC for an N-step plan (2026-11-16): fast step k allowed for S(k-1) - eps <= q <= Sk + eps (step 1:
    q < S1 + eps, as the two-step check; the last fast step ends at 80 %), 1C for q >= 80 - eps. Equal adjacent
    levels need no merging here (the union of their windows is the merged window). With Qc (Ah per sample), q is
    100 (Qc - Qc at the first charging sample) / 1.1 instead of the integrated current."""
    ts = 60.0 * t
    if Qc is not None:
        on = np.flatnonzero(I > 0.05)
        q = 100.0 * (Qc - Qc[on[0] if on.size else 0]) / 1.1
    else:
        q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    b = list(switches) + [END_FAST]
    n = len(levels)
    allowed = []
    for k, L in enumerate(levels):
        if k == 0:
            allowed.append(((q < b[0] + eps) if n > 1 else (q <= b[0] + eps), L))
        else:
            allowed.append(((q >= b[k - 1] - eps) & (q <= b[k] + eps), L))
    allowed.append(((q >= END_FAST - eps), 1.0))
    ok = (I <= 0.05) | (V >= 3.59)
    dI = np.abs(np.diff(I, prepend=I[0])); dIn = np.abs(np.diff(I, append=I[-1]))
    ok |= (dI > 0.2) | (dIn > 0.2)
    for m, L in allowed:
        ok |= m & (np.abs(I - L) <= band(L))
    if FI.CAUSAL_DELAY:
        return FI.causal_first_alarm(ts, ~ok, np.diff(ts, prepend=ts[0]) > A.GAP_S, TRANSIENT_S)
    bad = ~ok
    i = 0
    while i < len(bad):
        if bad[i]:
            k = i
            while k + 1 < len(bad) and bad[k + 1]:
                k += 1
            if ts[k] - ts[i] < TRANSIENT_S:
                bad[i:k + 1] = False
            i = k + 1
        else:
            i += 1
    bad |= np.diff(ts, prepend=ts[0]) > A.GAP_S
    j = np.flatnonzero(bad)
    return None if j.size == 0 else float(ts[j[0]])


def recorded():
    FI.SPECS = {(x["batch"], x["cell"]): x for x in json.load(open(os.path.join(ROOT, "data/processed/ecm/specs_C.json")))}
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows, sw, base_rows = [], [], []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        j = list(nos).index(FI.CYCLE)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        b = run_qstatic(r.C1, r.Q1, r.C2, *raw)
        base_rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "QSTATIC": b is not None,
                          "QSTATIC_t": b})
        for f in FI.FAULTS:
            try:
                ed, t0 = FI.inject(f, r.C1, r.Q1, r.C2, *raw)
            except IndexError:
                continue
            a = run_qstatic(r.C1, r.Q1, r.C2, *ed)
            rows.append({"batch": r.batch, "cell": int(r.cell), "fault": f, "onset": t0,
                         "QSTATIC": a is not None and b is None, "QSTATIC_delay": None if a is None or b is not None else a - t0})
        for f, mags in FI.SWEEP.items():
            for mg in mags:
                try:
                    ed, t0 = FI.inject(f, r.C1, r.Q1, r.C2, *raw, mag=mg)
                except IndexError:
                    continue
                a = run_qstatic(r.C1, r.Q1, r.C2, *ed)
                sw.append({"batch": r.batch, "cell": int(r.cell), "fault": f, "mag": mg, "QSTATIC": a is not None and b is None})
        print("R", r.batch, r.cell, flush=True)
    return pd.DataFrame(base_rows), pd.DataFrame(rows), pd.DataFrame(sw)


def simulated(suf=""):
    Z = np.load(os.path.join(HERE, "phys", "out", f"traces{suf}.npz"))
    meta = {}
    for f in glob.glob(os.path.join(HERE, "phys", "out", f"p1_jobs{suf}", "*.pkl")):
        o, _ = pickle.load(open(f, "rb"))
        for x in o:
            meta[(x["policy"], x["variant"], x["fault"])] = x
    rows = []
    keys = sorted({k.rsplit("|", 1)[0] for k in Z.files})
    nominal = {}
    for key in keys:
        pol, var, f = key.split("|")
        if f != "nominal":
            continue
        m = meta[(pol, int(var), f)]
        tr = [Z[f"{key}|{c}"].astype(float) for c in "tVIT"]
        nominal[(pol, var)] = run_qstatic(m["C1"], m["Q1"], m["C2"], *tr)
    for key in keys:
        pol, var, f = key.split("|")
        m = meta[(pol, int(var), f)]
        tr = [Z[f"{key}|{c}"].astype(float) for c in "tVIT"]
        a = run_qstatic(m["C1"], m["Q1"], m["C2"], *tr)
        b = nominal[(pol, var)]
        if f == "nominal":
            rows.append({"policy": pol, "variant": int(var), "fault": f, "QSTATIC": a is not None, "QSTATIC_delay": None})
        else:
            rows.append({"policy": pol, "variant": int(var), "fault": f, "QSTATIC": a is not None and b is None,
                         "QSTATIC_delay": None if a is None or b is not None else a - m["onset"],
                         "PROTO": m["PROTO"], "PROTO_delay": m.get("PROTO_delay")})
    return pd.DataFrame(rows)


def main():
    out, L = {}, ["# E1: throughput-aware per-sample checker (QSTATIC), experiments/e1_qstatic.py", ""]
    B, R, SW = recorded()
    prev = json.load(open(os.path.join(ROOT, f"results/fault_injection{'_f2bx' if FI.F2B_EXACT else ''}.json")))
    P = pd.DataFrame(prev["runs_detail"])
    R = R.merge(P[["batch", "cell", "fault", "PROTO", "PROTO_delay", "STATIC"]], on=["batch", "cell", "fault"], how="left")
    t = R.groupby("fault").agg(n=("cell", "size"), STATIC=("STATIC", "mean"), QSTATIC=("QSTATIC", "mean"),
                               PROTO=("PROTO", "mean"), QSTATIC_delay_med_s=("QSTATIC_delay", "median"),
                               QSTATIC_delay_max_s=("QSTATIC_delay", "max"), PROTO_delay_med_s=("PROTO_delay", "median"),
                               PROTO_delay_max_s=("PROTO_delay", "max")).round(3)
    fa = int(B.QSTATIC.sum())
    L += [f"## R. Recorded, cycle {FI.CYCLE}, {len(B)} cells, {len(R)} runs", "",
          f"False alarms on the unedited cycle: {fa} of {len(B)} cells; policies {sorted(B[B.QSTATIC].policy.tolist())}", "",
          t.to_markdown(), ""]
    st = SW.groupby(["fault", "mag"]).QSTATIC.mean().round(3).to_frame()
    prevs = pd.DataFrame(json.load(open(os.path.join(ROOT, "results/fault_sweep.json")))["table"]).set_index(["fault", "mag"])
    st = st.join(prevs[["PROTO", "PROTO_conclusive", "STATIC", "n"]])
    L += ["Size sweep (detection fraction; PROTO and STATIC from results/fault_sweep.json):", "", st.to_markdown(), ""]
    out["recorded"] = {"cells": len(B), "false_alarms": fa, "summary": t.reset_index().to_dict("records"),
                       "sweep": st.reset_index().to_dict("records")}
    for suf, name in (("", "calibrated"), ("_uncal", "uncalibrated")):
        S = simulated(suf)
        N, F = S[S.fault == "nominal"], S[S.fault != "nominal"]
        ts = F.groupby("fault").agg(n=("policy", "size"), QSTATIC=("QSTATIC", "mean"), PROTO=("PROTO", "mean"),
                                    QSTATIC_delay_med_s=("QSTATIC_delay", "median"), QSTATIC_delay_max_s=("QSTATIC_delay", "max"),
                                    PROTO_delay_med_s=("PROTO_delay", "median"), PROTO_delay_max_s=("PROTO_delay", "max")).round(3)
        nfa = int(N.QSTATIC.sum())
        L += [f"## S. Simulator ({name}), {len(N)} nominal charges, {len(F)} fault runs", "",
              f"False alarms on nominal charges: {nfa} of {len(N)}", "", ts.to_markdown(), ""]
        out[f"sim_{name}"] = {"nominal": len(N), "false_alarms": nfa, "summary": ts.reset_index().to_dict("records")}
    out["definition"] = __doc__
    json.dump(out, open(os.path.join(ROOT, f"results/e1_qstatic{SUFOUT}.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, f"results/E1_QSTATIC{SUFOUT}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
