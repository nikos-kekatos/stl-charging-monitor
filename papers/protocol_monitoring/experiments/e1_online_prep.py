"""E1 online (after the freeze, exploratory): problems for predicting, at the C1 -> C2 switch of each cycle, whether
step 2 can reach 3.6 V before 80 %. Only information available at the switch is used:

  R0 at the switch   : measured at the one-sample pause of this cycle (+-5 %),
  R0 at 80 %         : the rest value of the previous cycle (+-5 %),
  vp at the switch   : the one-RC response to this cycle's measured current from the start of the charge,
                       taken over the corners of the cell's Rp and tau intervals,
  U band, Rp, tau    : as in specs{TAG}.json (cycles 2-5, own policy left out).

Cells: observable two-step policies; cycles 6..100 with a switch pause. Writes data/processed/ecm/online_problems.json
(online_problems{TAG}.json, read by experiments/julia/e1_online.jl) and the observed step-2 voltage-limit events per cycle.
usage: TAG=_C .venv/bin/python experiments/e1_online_prep.py
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from declared_protocol import observable, vlim_step

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
E = os.path.join(ROOT, "data/processed/ecm")
LOGS = os.path.join(ROOT, "experiments/out/protocol_logs")
TAG = os.environ.get("TAG", "_C")
TOL = 0.05
END_MARGIN = 0.5      # a limit counts as observed when it occurs before 80 % - END_MARGIN, as the verdicts are defined


def vp_at(t, I, Rp, tau):
    vp = 0.0
    for i in range(1, len(t)):
        a = np.exp(-(t[i] - t[i - 1]) / tau)
        vp = vp * a + (1 - a) * I[i] * Rp
    return vp


def observed(b, c, C1, Q1, C2):
    """{cycle: (vlim in declared step 2, q of the event)} from the protocol log."""
    out, cyc = {}, 0
    for line in open(os.path.join(LOGS, f"{b}_cell{c:03d}.csv")):
        x = line.strip().split(",")
        if x[0] == "cycle":
            cyc = int(x[1]); out[cyc] = (False, None)
        elif (x[0] == "vlim" and vlim_step(int(x[1]), int(x[2]) / 10, C1, Q1, C2) == 2 and int(x[2]) / 10 < 80.0 - END_MARGIN
              and not out[cyc][0]):
            out[cyc] = (True, int(x[2]) / 10)
    return out


def main():
    specs = {(s["batch"], s["cell"]): s for s in json.load(open(os.path.join(E, f"specs{TAG}.json")))}
    p = pd.read_csv(os.path.join(E, "params.csv")).set_index(["batch", "cell", "cycle"]).sort_index()
    C = np.load(os.path.join(E, "charge_c1-100.npz"))
    C = pd.DataFrame({k: C[k] for k in C.files})
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    probs, bands = [], {}
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2):
            continue
        key = (r.batch, int(r.cell))
        s = specs[key]
        bands[f"{r.batch}_{int(r.cell)}"] = {"qgrid": s["qgrid"], "U_lo": s["U_lo"], "U_hi": s["U_hi"]}
        obs = observed(*key, r.C1, r.Q1, r.C2)
        g = C[(C.batch == r.batch) & (C.cell == r.cell)]
        for n in range(6, 101):
            if (r.batch, r.cell, n) not in p.index or (r.batch, r.cell, n - 1) not in p.index:
                continue
            pr, prev = p.loc[(r.batch, r.cell, n)], p.loc[(r.batch, r.cell, n - 1)]
            if np.isnan(pr.R0_switch) or np.isnan(prev.R0_rest) or n not in obs:
                continue
            gc = g[g.cycle == n]
            before = gc[gc.q <= pr.q_switch]
            if len(before) < 3:
                continue
            t, I = before.t.values.astype(float), before.I.values.astype(float)
            vps = [vp_at(t, I, a, b) for a in s["Rp"] for b in s["tau"]]
            probs.append({"band": f"{r.batch}_{int(r.cell)}", "batch": r.batch, "cell": int(r.cell), "cycle": n,
                          "policy": r.policy, "I": r.C2, "q0": float(pr.q_switch), "q1": 80.0,
                          "R0s": [pr.R0_switch * (1 - TOL), pr.R0_switch * (1 + TOL)], "q_switch": float(pr.q_switch),
                          "R0r": [prev.R0_rest * (1 - TOL), prev.R0_rest * (1 + TOL)], "Rp": s["Rp"], "tau": s["tau"],
                          "vp0": [min(vps) - 0.002, max(vps) + 0.002],
                          "obs_vlim": bool(obs[n][0]), "obs_q": obs[n][1],
                          "obs_vlim_prev": bool(obs.get(n - 1, (False,))[0])})
        print(r.batch, r.cell, len(probs), flush=True)
    json.dump({"bands": bands, "problems": probs}, open(os.path.join(E, f"online_problems{TAG}.json"), "w"))
    print(len(probs), "problems")


if __name__ == "__main__":
    main()
