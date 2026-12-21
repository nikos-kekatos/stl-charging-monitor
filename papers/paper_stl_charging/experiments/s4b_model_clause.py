"""S4b: a model clause that links the prediction to the specification (red-team T4.4).

phi_model = H( (V < VL_P and |I - D(q)| <= delta and away from the switching bands and q > 1 %) -> V <= V_hi(q) ), with V_hi the upper voltage enclosure of s4_predict.enclosure (one-RC model,
band re-identified on the previous W cycles of the cell, declared current profile). Its robustness is
min over samples below VL_P of V_hi(q) - V (in V).
Charges: cycles 50, 300, 600 of every cell outside the four 4.36C cells.
  unedited     the alarm rate of the clause (robustness < 0)
  sensor bias  V + b on every sample (b = 10, 20, 30 mV), capped at 3.6 V: a voltage sensor that reads high. Only the
               part below the limit is meaningful (a real charger would also taper earlier); the clause reads only
               that part. The trace-only STL monitor (stl_monitor.py) runs on the same edit for comparison.
Output: results/S4B_MODEL_CLAUSE.md, results/s4b_model_clause.csv.gz
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s4b_model_clause.py
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s4_predict as P
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
CYCLES = (50, 300, 600)
BIAS = (0.0, 0.010, 0.020, 0.030)
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}


def job(r):
    spec, rows, hist = r["spec"], [], []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        if n > max(CYCLES):
            break
        if n in CYCLES and len(hist) >= P.W:
            L = np.vstack([h[1] for h in hist[-P.W:]]); H = np.vstack([h[2] for h in hist[-P.W:]])
            Ulo = pd.Series(np.nanmin(L, axis=0) - P.U_MARGIN).interpolate(limit_direction="both").to_numpy()
            Uhi = pd.Series(np.nanmax(H, axis=0) + P.U_MARGIN).interpolate(limit_direction="both").to_numpy()
            if np.isfinite(Uhi).all() and np.isfinite(Ulo).all():
                _, _, _, Vlo, Vhi = P.enclosure(r["C1"], r["Q1"], r["C2"], Ulo, Uhi, spec, arrays=True)
                raw = M.charge_raw(t, V, I)
                ts, Vr, Ir, q = raw
                for b in BIAS:
                    Vb = np.minimum(Vr + b, 3.6)
                    D = M.levels(q, r["C1"], r["Q1"], r["C2"])[:, 0]
                    away = np.abs(q - r["Q1"]) > M.EPS if abs(r["C1"] - r["C2"]) > 1e-9 else np.ones(q.size, bool)
                    # the enclosure assumes the declared current: evaluate where the current is at its declared
                    # level, outside the switching bands and after the start-up ramp
                    m = (Vb < M.VL_P) & (q < P.QCAP) & (q > 1.0) & away & (np.abs(Ir - D) <= M.delta(D))
                    rob = float(np.min(np.interp(q[m], P.QG, Vhi) - Vb[m])) if m.any() else np.inf
                    res, _ = M.monitor_charge(t, np.minimum(V + b, 3.6), I, r["C1"], r["Q1"], r["C2"])
                    rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "bias_mV": 1000 * b,
                                 "rho_model": rob, "model_alarm": rob < 0, "stl": res["verdict"] if res else None})
        ob = P.observe(t, V, I, spec)
        if ob is not None:
            hist.append(ob)
            hist = hist[-P.W:]
    return rows


def main():
    specs = {(s["batch"], s["cell"]): s for s in json.load(open(os.path.join(M.IET, "data/processed/ecm/specs_D.json")))}
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2, "spec": specs[(x.batch, int(x.cell))]}
            for x in d.itertuples() if (x.batch, int(x.cell)) not in EXCL]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(ROOT, "results/s4b_model_clause.csv.gz"), index=False)
    T = R.groupby(["cycle", "bias_mV"]).agg(n=("cell", "size"), model_alarm=("model_alarm", "mean"),
                                            rho_median_mV=("rho_model", lambda x: 1000 * np.median(x[np.isfinite(x)])),
                                            stl_viol=("stl", lambda s: (s == "viol").mean()),
                                            stl_inc=("stl", lambda s: s.isin(["inc", "inc_gap"]).mean())).round(3)
    L = ["# S4b: model clause H(V < VL_P -> V <= V_hi(q)) (experiments/s4b_model_clause.py)", "",
         "bias 0 = unedited (alarm rate); bias > 0 = voltage sensor reading high (detection).", "", T.to_markdown()]
    open(os.path.join(ROOT, "results/S4B_MODEL_CLAUSE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
