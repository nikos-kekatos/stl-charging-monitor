"""E1 online evaluation (after the freeze, exploratory): verdicts computed at the C1 -> C2 switch of each cycle
(experiments/julia/e1_online.jl) against the voltage-limit event observed later in the same cycle's step 2.
Baseline: persistence (step 2 was voltage-limited in the previous cycle). First occurrences: cycles whose step 2
is voltage-limited while the previous cycle's was not, where persistence cannot warn.
Output: results/e1_online{TAG}.json, results/E1_ONLINE{TAG}.md (TAG _C by default)
usage: TAG=_C .venv/bin/python experiments/e1_online_eval.py
"""
import json
import os

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
TAG = os.environ.get("TAG", "_C")
RNG = np.random.default_rng(20261025)


def auc_cluster_ci(R, col, B=2000):
    """95 % interval of the AUC from a bootstrap over cells (cycles of one cell are not independent)."""
    keys = R.batch + "|" + R.cell.astype(str)
    ids = keys.unique()
    idx = {k: np.flatnonzero(keys.to_numpy() == k) for k in ids}
    y, x, est = R.obs_vlim.to_numpy(), R[col].to_numpy(), []
    for _ in range(B):
        ii = np.concatenate([idx[k] for k in RNG.choice(ids, ids.size)])
        if 0 < y[ii].sum() < ii.size:
            est.append(roc_auc_score(y[ii], x[ii]))
    return [float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))]


def main():
    J = json.load(open(os.path.join(ROOT, f"data/processed/ecm/online_results{TAG}.json")))
    R = pd.DataFrame(J["results"])
    R["margin"] = np.where(R.q_possible.isna(), -1.0, 80.0 - R.q_possible.fillna(0))
    R["alarm"] = R.verdict != "excluded"
    ct = pd.crosstab(R.verdict, R.obs_vlim)
    first = R[R.obs_vlim & ~R.obs_vlim_prev]
    persist = {"tp": int((R.obs_vlim_prev & R.obs_vlim).sum()), "fp": int((R.obs_vlim_prev & ~R.obs_vlim).sum()),
               "fn": int((~R.obs_vlim_prev & R.obs_vlim).sum())}
    reach = {"tp": int((R.alarm & R.obs_vlim).sum()), "fp": int((R.alarm & ~R.obs_vlim).sum()),
             "fn": int((~R.alarm & R.obs_vlim).sum())}
    hi = R.verdict == "unavoidable"
    out = {"cycles": len(R), "cells": int(R.drop_duplicates(["batch", "cell"]).shape[0]), "seconds_julia": J["seconds"],
           "verdict_vs_observed": ct.to_dict(),
           "excluded_but_observed": R[(R.verdict == "excluded") & R.obs_vlim][["batch", "cell", "cycle", "obs_q"]].to_dict("records"),
           "unavoidable_precision": float(R[hi].obs_vlim.mean()) if hi.any() else None,
           "auc_margin": float(roc_auc_score(R.obs_vlim, R.margin)) if R.obs_vlim.any() else None,
           "auc_margin_cell_bootstrap": auc_cluster_ci(R, "margin"),
           "reach_alarm": reach, "persistence": persist,
           "first_occurrences": int(len(first)),
           "first_occurrences_flagged": int(first.alarm.sum()),
           "first_occurrences_unavoidable": int((first.verdict == "unavoidable").sum()),
           "lead_q_median_pct": float((R[R.obs_vlim & R.alarm].obs_q - R[R.obs_vlim & R.alarm].q0).median())}
    # margin threshold chosen leave-one-policy-out: smallest threshold with false-alarm rate <= FA_MAX on training cycles
    FA_MAX = 0.01
    grid = np.linspace(0, 60, 241)
    R["pred_lopo"] = False
    for p in R.policy.unique():
        tr, te = R[R.policy != p], R.policy == p
        neg = tr[~tr.obs_vlim].margin.to_numpy()
        th = next((g for g in grid if np.mean(neg >= g) <= FA_MAX), grid[-1])
        R.loc[te, "pred_lopo"] = R.loc[te, "margin"] >= th
    first = R[R.obs_vlim & ~R.obs_vlim_prev]
    out["margin_lopo_fa_max"] = FA_MAX
    out["margin_lopo"] = {"tp": int((R.pred_lopo & R.obs_vlim).sum()), "fp": int((R.pred_lopo & ~R.obs_vlim).sum()),
                          "fn": int((~R.pred_lopo & R.obs_vlim).sum()),
                          "first_occurrences_flagged": int(first.pred_lopo.sum())}
    out["either_persistence_or_margin"] = {"tp": int(((R.pred_lopo | R.obs_vlim_prev) & R.obs_vlim).sum()),
                                           "fp": int(((R.pred_lopo | R.obs_vlim_prev) & ~R.obs_vlim).sum())}
    json.dump(out, open(os.path.join(ROOT, f"results/e1_online{TAG}.json"), "w"), indent=1, default=str)
    L = ["# E1 online: prediction at the C1 -> C2 switch (exploratory), experiments/e1_online_eval.py", "",
         f"{out['cycles']} cycles of {out['cells']} cells; JuliaReach {out['seconds_julia']:.0f} s", "",
         ct.to_markdown(), "",
         f"- excluded but observed: {len(out['excluded_but_observed'])} {out['excluded_but_observed'][:10]}",
         f"- unavoidable precision: {out['unavoidable_precision']}",
         f"- AUC of the margin (80 % minus first possible throughput): {out['auc_margin']:.3f} {out['auc_margin_cell_bootstrap']} (cell bootstrap)",
         f"- reachability alarm (possible or unavoidable): {reach}; persistence baseline: {persist}",
         f"- first occurrences: {out['first_occurrences']}, flagged at the switch: {out['first_occurrences_flagged']} "
         f"(unavoidable: {out['first_occurrences_unavoidable']})",
         f"- median throughput between the switch and the observed limit (% SOC): {out['lead_q_median_pct']:.1f}",
         f"- margin threshold (leave-one-policy-out, FA <= {FA_MAX}): {out['margin_lopo']}",
         f"- persistence or margin: {out['either_persistence_or_margin']}"]
    open(os.path.join(ROOT, f"results/E1_ONLINE{TAG}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
