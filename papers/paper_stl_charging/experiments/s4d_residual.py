"""S4d (steelman review r2, MAJOR M5, 2026-11-16): whole-life false-alarm rate of the model clause of S4b and a
model-free residual baseline at a matched false-alarm rate.

Model clause (as experiments/s4b_model_clause.py): robustness rho_model = min over the evaluated samples of
V_hi(q) - V, with V_hi the upper enclosure of the one-RC model re-identified on the previous W = 10 observed cycles;
evaluated samples: V < VL_P, 1 < q < QCAP, outside the switching band, current at its declared level. Alarm: rho < 0.
Residual baseline (no model): on the same samples, rho_res = min of Vprev(q) - V, with Vprev(q) the largest voltage
logged at throughput q (0.1 % grid, current at its declared level) over the same previous W observed cycles. Alarm:
rho_res < -m; m is set so that the whole-life false-alarm rate on unedited charges equals the model clause's.
Charges: every cycle after the first W observed cycles of every cell outside the four 4.36C cells (unedited, whole
life), and a voltage-sensor bias b = 10, 20, 30 mV (V + b, capped at 3.6 V) on cycles 50, 300, 600 as in S4b.
Output: results/s4d_residual.csv.gz, results/S4D_RESIDUAL.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s4d_residual.py [--summary]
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


def vgrid(q, V, I, D):
    """Voltage on the 0.1 % grid where the current is at its declared level (NaN elsewhere)."""
    m = (np.abs(I - D) <= M.delta(D)) & (q > 1.0) & (q < P.QCAP)
    out = np.full(P.QG.size, np.nan)
    if m.sum() < 2:
        return out
    qm, Vm = q[m], V[m]
    k = np.clip(np.searchsorted(qm, P.QG), 1, qm.size - 1)
    # nearest logged sample within 0.5 % of throughput
    near = np.where(np.abs(qm[k - 1] - P.QG) < np.abs(qm[k] - P.QG), k - 1, k)
    ok = np.abs(qm[near] - P.QG) <= 0.5
    out[ok] = Vm[near][ok]
    return out


def job(r):
    spec, rows, hist, vh = r["spec"], [], [], []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        raw = M.charge_raw(t, V, I)
        if raw is not None and len(hist) >= P.W:
            ts, Vr, Ir, q = raw
            D = M.levels(q, r["C1"], r["Q1"], r["C2"])[:, 0]
            L = np.vstack([h[1] for h in hist[-P.W:]]); H = np.vstack([h[2] for h in hist[-P.W:]])
            Ulo = pd.Series(np.nanmin(L, axis=0) - P.U_MARGIN).interpolate(limit_direction="both").to_numpy()
            Uhi = pd.Series(np.nanmax(H, axis=0) + P.U_MARGIN).interpolate(limit_direction="both").to_numpy()
            Vprev = np.nanmax(np.vstack(vh[-P.W:]), axis=0) if vh else np.full(P.QG.size, np.nan)
            if np.isfinite(Uhi).all() and np.isfinite(Ulo).all():
                _, _, _, Vlo, Vhi = P.enclosure(r["C1"], r["Q1"], r["C2"], Ulo, Uhi, spec, arrays=True)
                away = np.abs(q - r["Q1"]) > M.EPS if abs(r["C1"] - r["C2"]) > 1e-9 else np.ones(q.size, bool)
                for b in (BIAS if n in CYCLES else (0.0,)):
                    Vb = np.minimum(Vr + b, 3.6)
                    m = (Vb < M.VL_P) & (q < P.QCAP) & (q > 1.0) & away & (np.abs(Ir - D) <= M.delta(D))
                    rob = float(np.min(np.interp(q[m], P.QG, Vhi) - Vb[m])) if m.any() else np.inf
                    vp = np.interp(q[m], P.QG, Vprev) if m.any() else np.array([])
                    ok = np.isfinite(vp)
                    res = float(np.min(vp[ok] - Vb[m][ok])) if ok.any() else np.inf
                    rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "bias_mV": 1000 * b,
                                 "rho_model": rob, "rho_res": res, "n_eval": int(m.sum()), "n_res": int(ok.sum())})
        ob = P.observe(t, V, I, spec)
        if ob is not None and raw is not None:
            hist.append(ob)
            hist = hist[-P.W:]
            ts, Vr, Ir, q = raw
            vh.append(vgrid(q, Vr, Ir, M.levels(q, r["C1"], r["Q1"], r["C2"])[:, 0]))
            vh = vh[-P.W:]
    return rows


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (100 * max(0.0, c - h), 100 * min(1.0, c + h))


def summarise():
    R = pd.read_csv(os.path.join(ROOT, "results/s4d_residual.csv.gz"))
    # steelman r3 (2026-11-16): false alarms counted from cycle 26 (the development split is cycles 1-25), and the
    # residual margin matched on these evaluation charges; the cycle-11 counts are in S4D_RESIDUAL_before_r3steel.md
    U = R[(R.bias_mV == 0) & np.isfinite(R.rho_model) & (R.cycle >= 26)]
    fa_model = (U.rho_model < 0).mean()
    k_model = int((U.rho_model < 0).sum())
    Ur = U[np.isfinite(U.rho_res)]
    # matched margin: smallest m >= 0 with residual false-alarm rate <= the model clause's
    ms = np.round(np.arange(0.0, 0.0601, 0.0005), 4)
    fa_res = {m: (Ur.rho_res < -m).mean() for m in ms}
    m_star = next(m for m in ms if fa_res[m] <= fa_model)
    L = ["# S4d: whole-life false alarms of the model clause and a model-free residual baseline "
         "(experiments/s4d_residual.py; steelman r2 M5)", "",
         f"Unedited charges with an enclosure, cycles 26 to end of life: {len(U):,} (cells {U.groupby(['batch', 'cell']).ngroups}). "
         f"Model-clause false alarms: {k_model:,} ({100 * fa_model:.3f} %, Wilson {wilson(k_model, len(U))[0]:.3f}-"
         f"{wilson(k_model, len(U))[1]:.3f} %).",
         f"Residual baseline evaluated on {len(Ur):,} of them; matched margin m = {1000 * m_star:.1f} mV "
         f"(false alarms {100 * fa_res[m_star]:.3f} %; at m = 0: {100 * fa_res[0.0]:.3f} %).", ""]
    by = U.assign(band=pd.cut(U.cycle, [25, 100, 400, 700, 1000, 3000], labels=["26-100", "101-400", "401-700", "701-1000", ">1000"]))
    t = by.groupby("band", observed=True).agg(n=("cell", "size"), model_fa_pct=("rho_model", lambda x: 100 * (x < 0).mean()),
                                              res_fa_pct=("rho_res", lambda x: 100 * (x < -m_star).mean()))
    L += ["## False alarms on unedited charges by cycle band", "", t.round(3).to_markdown(), ""]
    B = R[R.cycle.isin(CYCLES)]
    rows = []
    for (c, b), g in B.groupby(["cycle", "bias_mV"]):
        g = g[np.isfinite(g.rho_model)]
        km, kr = int((g.rho_model < 0).sum()), int((g.rho_res < -m_star).sum())
        rows.append({"cycle": c, "bias_mV": b, "n": len(g), "model_pct": 100 * km / len(g),
                     "model_ci": "%.1f-%.1f" % wilson(km, len(g)), "residual_pct": 100 * kr / len(g),
                     "residual_ci": "%.1f-%.1f" % wilson(kr, len(g))})
    L += ["## Detection of a voltage-sensor bias (cycles 50, 300, 600)", "",
          "model: rho_model < 0; residual: rho_res < -m at the matched m.", "",
          pd.DataFrame(rows).round(1).to_markdown(index=False), ""]
    open(os.path.join(ROOT, "results/S4D_RESIDUAL.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    specs = {(s["batch"], s["cell"]): s for s in json.load(open(os.path.join(M.IET, "data/processed/ecm/specs_D.json")))}
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2, "spec": specs[(x.batch, int(x.cell))]}
            for x in d.itertuples() if (x.batch, int(x.cell)) not in EXCL]
    if "--cells" in sys.argv:
        jobs = jobs[:int(sys.argv[sys.argv.index("--cells") + 1])]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    pd.DataFrame(out).to_csv(os.path.join(ROOT, "results/s4d_residual.csv.gz"), index=False)
    summarise()


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise()
    else:
        main()
