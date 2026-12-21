"""Baseline for E1 (after the freeze, exploratory): a single nominal simulation instead of reachability.

Same one-RC model and the same specifications as experiments/julia/e1_reach.jl and e1_online.jl, with every
interval replaced by its midpoint and the voltage band by (U_lo + U_hi) / 2. The step is simulated with a 0.5 s
step; the nominal verdict is "limit" when V >= 3.5995 V before q1 - 0.5 %, and the nominal margin is q1 minus the
first throughput at the limit (-1 when it is not reached). Scored like the reachability verdicts: offline per
fast step (variant C specs) and online per cycle at the switch.

Output: results/e1_point{TAG}.json, results/E1_POINT{TAG}.md (TAG _C by default)
usage: TAG=_C .venv/bin/python experiments/e1_point.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from e1_online_eval import auc_cluster_ci

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
E = os.path.join(ROOT, "data/processed/ecm")
V_LIM, END_MARGIN, DT = 3.5995, 0.5, 0.5
TAG = os.environ.get("TAG", "_C")
mid = lambda a: 0.5 * (a[0] + a[1])


def simulate(I, q0, q1, R0s, qs, R0r, Rp, tau, vp0, qgrid, Umid):
    """Returns the first throughput with V >= V_LIM before q1 - END_MARGIN, or None."""
    q, vp = q0, vp0
    a = np.exp(-DT / tau)
    qs = min(qs, 79.0)
    while q < q1 - END_MARGIN:
        R0 = R0s + (R0r - R0s) * np.clip((q - qs) / (80.0 - qs), 0.0, 1.0)
        V = np.interp(q, qgrid, Umid) + I * R0 + vp
        if V >= V_LIM:
            return q
        q += 100.0 * I * DT / 3600.0
        vp = vp * a + (1 - a) * I * Rp
    return None


def offline():
    specs = json.load(open(os.path.join(E, f"specs{TAG}.json")))
    obs = {(r["batch"], r["cell"], r["step"]): r for r in json.load(open(os.path.join(ROOT, f"results/e1_reach{TAG}.json")))["per_step"]}
    rows = []
    for s in specs:
        Umid = 0.5 * (np.array(s["U_lo"]) + np.array(s["U_hi"]))
        vp = mid(s["vp0"])
        for k, m in enumerate(s["modes"], start=1):
            qv = simulate(m["I"], m["q0"], m["q1"], mid(s["R0s"]), s["q_switch"], mid(s["R0r"]), mid(s["Rp"]), mid(s["tau"]),
                          vp, s["qgrid"], Umid)
            o = obs[(s["batch"], s["cell"], k)]
            rows.append({"batch": s["batch"], "cell": s["cell"], "step": k, "point_limit": qv is not None,
                         "point_margin": (m["q1"] - qv) if qv is not None else -1.0,
                         "reach_verdict": o["verdict"], "observed": bool(o["vlim_c2_5"] or o["vlim_c6_100"])})
            vp = mid(s["Rp"]) * m["I"]                      # steady state entering the next step (nominal)
    return pd.DataFrame(rows)


def online():
    J = json.load(open(os.path.join(E, f"online_problems{TAG}.json")))
    R = pd.DataFrame(json.load(open(os.path.join(E, f"online_results{TAG}.json")))["results"])
    rows = []
    for s in J["problems"]:
        b = J["bands"][s["band"]]
        Umid = 0.5 * (np.array(b["U_lo"]) + np.array(b["U_hi"]))
        qv = simulate(s["I"], s["q0"], s["q1"], mid(s["R0s"]), s["q_switch"], mid(s["R0r"]), mid(s["Rp"]), mid(s["tau"]),
                      mid(s["vp0"]), b["qgrid"], Umid)
        rows.append({"batch": s["batch"], "cell": s["cell"], "cycle": s["cycle"], "policy": s["policy"],
                     "point_limit": qv is not None, "point_margin": (s["q1"] - qv) if qv is not None else -1.0,
                     "obs": s["obs_vlim"], "obs_prev": s["obs_vlim_prev"]})
    P = pd.DataFrame(rows).merge(R[["batch", "cell", "cycle", "verdict", "q_possible"]], on=["batch", "cell", "cycle"])
    P["reach_margin"] = np.where(P.q_possible.isna(), -1.0, 80.0 - P.q_possible.fillna(0))
    return P


def lopo(P, col, fa_max=0.01):
    grid = np.linspace(-1, 60, 245)
    pred = pd.Series(False, index=P.index)
    for p in P.policy.unique():
        tr, te = P[P.policy != p], P.policy == p
        neg = tr[~tr.obs][col].to_numpy()
        th = next((g for g in grid if np.mean(neg >= g) <= fa_max), grid[-1])
        pred[te] = P.loc[te, col] >= th
    first = P.obs & ~P.obs_prev
    return {"tp": int((pred & P.obs).sum()), "fp": int((pred & ~P.obs).sum()), "fn": int((~pred & P.obs).sum()),
            "first_occurrences_flagged": int((pred & first).sum())}


def main():
    T = offline()
    P = online()
    out = {
        "offline": {"steps": len(T),
                    "point_vs_observed": pd.crosstab(T.point_limit, T.observed).to_dict(),
                    "point_missed_observed": int((~T.point_limit & T.observed).sum()),
                    "point_false_limit": int((T.point_limit & ~T.observed).sum()),
                    "reach_excluded_but_observed": int(((T.reach_verdict == "excluded") & T.observed).sum()),
                    "auc_point_margin": float(roc_auc_score(T.observed, T.point_margin))},
        "online": {"cycles": len(P),
                   "point_missed_observed": int((~P.point_limit & P.obs).sum()),
                   "point_false_limit": int((P.point_limit & ~P.obs).sum()),
                   "reach_excluded_but_observed": int(((P.verdict == "excluded") & P.obs).sum()),
                   "auc_point_margin": float(roc_auc_score(P.obs, P.point_margin)),
                   "auc_reach_margin": float(roc_auc_score(P.obs, P.reach_margin)),
                   "auc_point_margin_cell_bootstrap": auc_cluster_ci(P.rename(columns={"obs": "obs_vlim"}), "point_margin"),
                   "auc_reach_margin_cell_bootstrap": auc_cluster_ci(P.rename(columns={"obs": "obs_vlim"}), "reach_margin"),
                   "point_lopo_fa1": lopo(P, "point_margin"), "reach_lopo_fa1": lopo(P, "reach_margin")}}
    json.dump(out, open(os.path.join(ROOT, f"results/e1_point{TAG}.json"), "w"), indent=1)
    L = ["# E1 baseline: nominal point simulation vs reachability (exploratory), experiments/e1_point.py", "",
         "```", json.dumps(out, indent=1), "```"]
    open(os.path.join(ROOT, f"results/E1_POINT{TAG}.md"), "w").write("\n".join(L) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
