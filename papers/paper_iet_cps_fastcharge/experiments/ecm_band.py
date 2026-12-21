"""E1 stage 1b (after the freeze, exploratory): set-valued voltage curve and per-cell parameter intervals.

U_obs(q) = V - I R0(q) - vp(t) on the fast-step samples (I > 1.05C, including the samples at the voltage limit;
CENSORED=1 keeps only V < 3.59 V, the band before the deep review, which is biased low where cells reach the limit) of cycles 2 to 5, with vp simulated from
the measured current (one RC, vp(0) = 0) and R0(q) linear in q between the switch value (at the switch) and
the rest value (at 80 %). The third batch's polarisation is not identifiable from its 10 s rests (ecm_identify),
so it takes the batch 1-2 values as an interval.

For each cell the band U_lo(q), U_hi(q) is built from the cells of the same batch whose policy differs from the
cell's own (leave-one-policy-out), as the 1st and 99th percentile per 1 % bin of q. Parameter intervals are the
min and max over cycles 2 to 5, widened by WIDEN on each side.

Output: data/processed/ecm/specs.json (one entry per cell, read by experiments/julia/e1_reach.jl) and
data/processed/ecm/U_obs.csv.gz.
usage: .venv/bin/python experiments/ecm_band.py
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
E = os.path.join(ROOT, "data/processed/ecm")
WIDEN = float(os.environ.get("WIDEN", "0.05"))
UQ = float(os.environ.get("UQ", "0.01"))          # band percentiles UQ and 1 - UQ
TAG = os.environ.get("TAG", "")
CENSORED = os.environ.get("CENSORED", "0") == "1"   # 1: only samples below 3.59 V (the band before the deep review)
QGRID = np.arange(0.0, 81.0, 1.0)
B3 = "2018-04-12"


def vp_sim(t, I, Rp, tau):
    vp = np.zeros_like(t)
    for i in range(1, len(t)):
        a = np.exp(-(t[i] - t[i - 1]) / tau)
        vp[i] = vp[i - 1] * a + (1 - a) * I[i] * Rp
    return vp


def r0_of_q(q, r0s, qs, r0r):
    return np.interp(q, [min(qs, 79.0), 80.0], [r0s, r0r])


def main():
    p = pd.read_csv(os.path.join(E, "params.csv"))
    if CENSORED:
        s = np.load(os.path.join(E, "samples_c2-5.npz"))
        S = pd.DataFrame({k: s[k] for k in s.files})
    else:
        # fast-step samples of cycles 2-5 including those at the voltage limit: there the cycler holds 3.6 V and
        # tapers the current, the current is measured, so V - I R0 - vp is an observation of U like any other
        s = np.load(os.path.join(E, "charge_c1-100.npz"))
        S = pd.DataFrame({k: s[k] for k in s.files})
        S = S[S.cycle.between(2, 5) & (S.I > 1.05)].reset_index(drop=True)
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    cal = p[p.cycle.between(2, 5)]
    med = cal.groupby(["batch", "cell"]).median(numeric_only=True)
    lo = cal.groupby(["batch", "cell"]).min(numeric_only=True)
    hi = cal.groupby(["batch", "cell"]).max(numeric_only=True)
    b12 = cal[cal.batch != B3]
    pool = {"Rp": (float(b12.Rp.quantile(0.05)), float(b12.Rp.quantile(0.95))),
            "tau": (float(cal[cal.batch == "2017-06-30"].tau.quantile(0.05)), float(cal[cal.batch == "2017-06-30"].tau.quantile(0.95))),
            "Rp_med": float(b12.Rp.median()), "tau_med": float(cal[cal.batch == "2017-06-30"].tau.median()),
            "R0s": (float(cal.R0_switch.quantile(0.05)), float(cal.R0_switch.quantile(0.95)))}
    # U_obs per sample
    parts = []
    for (b, c, n), g in S.groupby(["batch", "cell", "cycle"]):
        m = med.loc[(b, c)]
        Rp = pool["Rp_med"] if b == B3 else m.Rp
        tau = pool["tau_med"] if b == B3 or np.isnan(m.tau) else m.tau
        g = g.sort_values("t")
        r0s = m.R0_switch if not np.isnan(m.R0_switch) else float(np.mean(pool["R0s"]))
        qs = m.q_switch if not np.isnan(m.q_switch) else 0.0
        U = g.V.values - g.I.values * r0_of_q(g.q.values, r0s, qs, m.R0_rest) - vp_sim(g.t.values, g.I.values, Rp, tau)
        parts.append(pd.DataFrame({"batch": b, "cell": c, "cycle": n, "q": g.q.values, "I": g.I.values, "U": U}))
    U = pd.concat(parts, ignore_index=True)
    U = U.merge(d[["batch", "cell", "policy"]], on=["batch", "cell"])
    U["qb"] = np.floor(U.q).clip(0, 80)
    if not TAG:
        U.to_csv(os.path.join(E, "U_obs.csv.gz"), index=False)
    specs = []
    for r in d.itertuples():
        tr = U[(U.batch == r.batch) & (U.policy != r.policy)]
        qlo = tr.groupby("qb").U.quantile(UQ).reindex(QGRID).interpolate(limit_direction="both")
        qhi = tr.groupby("qb").U.quantile(1 - UQ).reindex(QGRID).interpolate(limit_direction="both")
        key = (r.batch, int(r.cell))
        w = lambda a, b: (float(a) * (1 - WIDEN), float(b) * (1 + WIDEN))
        R0s = w(lo.loc[key].R0_switch, hi.loc[key].R0_switch) if not np.isnan(med.loc[key].R0_switch) else pool["R0s"]
        R0r = w(lo.loc[key].R0_rest, hi.loc[key].R0_rest)
        Rp = pool["Rp"] if r.batch == B3 else w(lo.loc[key].Rp, hi.loc[key].Rp)
        tau = pool["tau"] if r.batch == B3 or r.batch == "2017-05-12" else w(lo.loc[key].tau, hi.loc[key].tau)
        two = abs(r.C1 - r.C2) > 1e-9
        modes = [{"I": r.C1, "q0": 0.0, "q1": r.Q1 if two else 80.0}]
        if two:
            modes.append({"I": r.C2, "q0": r.Q1, "q1": 80.0})
        qs = float(med.loc[key].q_switch) if not np.isnan(med.loc[key].q_switch) else 0.0
        specs.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "modes": modes,
                      "R0s": R0s, "q_switch": qs, "R0r": R0r, "Rp": Rp, "tau": tau, "vp0": [-0.03, 0.0],
                      "qgrid": QGRID.tolist(), "U_lo": qlo.tolist(), "U_hi": qhi.tolist()})
    json.dump(specs, open(os.path.join(E, f"specs{TAG}.json"), "w"))
    w = U[U.q > 10].groupby("qb").U.agg(lambda u: 1e3 * (u.quantile(0.99) - u.quantile(0.01)))
    print("pooled band width (mV), q bins 10..79:", w.round(0).describe().to_dict())
    print("pool", pool)


if __name__ == "__main__":
    main()
