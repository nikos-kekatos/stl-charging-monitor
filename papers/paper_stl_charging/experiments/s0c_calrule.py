"""S0c (steelman review r1, MAJOR 5, 2026-11-16): a written per-cycler calibration rule for the two constants that the
data set, V_S and T_R, computed on each dataset's own development cycles 1-25. Sensitivity analysis only: the frozen
specification (Table tab:constants) is unchanged; adopting the rule is an AUTHOR decision.

Rule (written to reproduce the frozen Severson values; HUST's constant-voltage level was already known when the rule
was written, see main.tex):
  V_S = floor(q_0.01%(V_cv) to 0.1 mV) - 0.1 mV, V_cv = grid voltage of the constant-voltage phase of the tail
        (q >= 82 %, 0.1C < I < 0.9C), cycles 1-25 of every cell (as experiments/s0_dev_constants.py);
  T_R = round(q_99%(dt_fast)) + 1 s (first version ceil(...) + 1 s gave 7 s on Severson, which does not reproduce the
        frozen 6 s, and was replaced by rounding; both are reported), dt_fast = raw sampling intervals inside the fast steps (I > 1.05C, q < 78 %),
        cycles 1-25 of every cell.
Output: results/S0C_CALRULE.md, results/s0c_calrule.json (the constants per dataset). The S1 reruns of Attia and HUST
with the rule's constants are made by attia_stl.py / hust_stl.py with VL_S and T_R in the environment
(experiments/run_calrule.sh) and summarised by --compare.
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s0c_calrule.py [--compare]
"""
import glob
import json
import math
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
DEV = 25
DATA = {"severson": None,
        "attia": os.path.join(M.IET, "data/processed_attia/2019-01-24"),
        "hust": os.path.join(M.IET, "data/processed_hust/hust")}


def cycles_npz(path):
    z = np.load(path)
    o, nos = z["offsets"], z["cycle_no"]
    for j, n in enumerate(nos):
        if 1 <= n <= DEV:
            yield int(n), [z[k][o[j]:o[j + 1]].astype(float) for k in "tVI"]


def dataset_cycles(name):
    if name == "severson":
        d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
        for r in d.itertuples():
            for n, (t, V, I, T) in M.cell_cycles(r.batch, r.cell):
                if n > DEV:
                    break
                yield (t, V, I)
    else:
        for f in sorted(glob.glob(os.path.join(DATA[name], "cell*.npz"))):
            for n, x in cycles_npz(f):
                yield tuple(x)


def measure(name):
    vcv, dts = [], []
    for t, V, I in dataset_cycles(name):
        raw = M.charge_raw(np.asarray(t, float), np.asarray(V, float), np.asarray(I, float))
        if raw is None or len(raw[0]) < 10:
            continue
        ts, Vr, Ir, qr = raw
        S = M.grid(*raw)
        cv = (S["q"] >= 82) & (S["I"] < 0.9) & (S["I"] > 0.1)
        vcv.append(S["V"][cv])
        f = (Ir > 1.05) & (qr < 78)
        d = np.diff(ts)
        dts.append(d[f[1:] & f[:-1]])
    vcv, dts = np.concatenate(vcv), np.concatenate(dts)
    q001 = float(np.percentile(vcv, 0.01))
    q99 = float(np.percentile(dts, 99))
    vs = math.floor(q001 * 10000 + 1e-9) / 10000 - 0.0001
    tr = int(math.floor(q99 + 0.5)) + 1
    tr_ceil = int(math.ceil(q99 - 1e-9)) + 1
    return {"n_vcv": int(vcv.size), "V_cv_q0.01": q001, "V_cv_q1": float(np.percentile(vcv, 1)),
            "V_cv_q50": float(np.median(vcv)), "n_dt": int(dts.size), "dt_fast_q50": float(np.median(dts)),
            "dt_fast_q99": q99, "dt_fast_max": float(dts.max()), "V_S": round(vs, 4), "T_R": tr, "T_R_first_version_ceil": tr_ceil}


def compare():
    out = json.load(open(os.path.join(ROOT, "results/s0c_calrule.json")))
    L = ["", "## S1 under the rule's constants (Attia, HUST; integrated throughput)", ""]
    rows = []
    for name, base, rule in (("attia", "attia_s1_cycles.csv.gz", "calrule/attia_s1_cycles.csv.gz"),
                             ("hust", "hust_s1_cycles.csv.gz", "hust_s1_cycles_calrule.csv.gz")):
        fb, fr = os.path.join(ROOT, "results", base), os.path.join(ROOT, "results", rule)
        if not os.path.exists(fr):
            continue
        B, Rr = pd.read_csv(fb), pd.read_csv(fr)
        for lab, D in (("frozen", B), ("rule", Rr)):
            v = D.adv_verdict.value_counts(normalize=True)
            rows.append({"dataset": name, "constants": lab, "charges": len(D),
                         "viol_pct": 100 * v.get("viol", 0), "inc_pct": 100 * (v.get("inc", 0) + v.get("inc_gap", 0)),
                         "inc_readings_pct": 100 * v.get("inc", 0), "vac_pct": 100 * v.get("vac", 0),
                         "sat_pct": 100 * v.get("sat", 0), "viol_n": int((D.adv_verdict == "viol").sum())})
    if rows:
        L.append(pd.DataFrame(rows).round(3).to_markdown(index=False))
    for name, base, rule in (("attia", "attia_s2a_runs.csv.gz", "calrule/attia_s2a_runs.csv.gz"),
                             ("hust", "hust_s2a_runs.csv.gz", "hust_s2a_runs_calrule.csv.gz")):
        fr = os.path.join(ROOT, "results", rule)
        if os.path.exists(fr):
            L += ["", f"S2a under the rule ({name}): see results/calrule/ATTIA_S2A.md (attia) or results/HUST_S2A_CALRULE.md (hust)"]
    open(os.path.join(ROOT, "results/S0C_CALRULE.md"), "a").write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    out = {name: measure(name) for name in DATA}
    json.dump(out, open(os.path.join(ROOT, "results/s0c_calrule.json"), "w"), indent=1)
    T = pd.DataFrame(out).T
    L = ["# S0c: per-cycler calibration rule for V_S and T_R (experiments/s0c_calrule.py; steelman r1 MAJOR 5)", "",
         "Rule: V_S = floor(q_0.01% of the constant-voltage grid voltage, to 0.1 mV) - 0.1 mV; T_R = round(q_99% of the "
         "raw sampling interval in the fast steps) + 1 s (first version with ceil reported in the last column); cycles 1-25 of every cell of the dataset. Frozen constants: "
         f"V_S = 3.5995 V, T_R = 6 s. Sensitivity analysis only.", "", T.to_markdown()]
    open(os.path.join(ROOT, "results/S0C_CALRULE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    compare() if "--compare" in sys.argv else main()
