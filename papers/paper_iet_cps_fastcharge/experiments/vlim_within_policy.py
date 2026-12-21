"""Idea 3 (after the freeze, exploratory): is a voltage-limited fast step informative about cycle life
within a policy? Counts the cycles (1..100) with a vlim event per cell from the conformance logs, finds
policies (and policy x batch strata) that contain both affected and unaffected cells, and lists the cells
whose first vlim cycle is later than cycle 5 (onset during cycling, a candidate early-warning event).
Output: results/vlim_within_policy.json
usage: .venv/bin/python experiments/vlim_within_policy.py
"""
import json
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOGS = os.path.join(ROOT, os.environ.get("VWP_LOGS", "experiments/out/conformance_logs_c1-100"))  # 2026-11-15: VWP_LOGS=experiments/out/protocol_logs_dl for VLIM_MIN=2


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        cyc, vc = 0, set()
        for line in open(os.path.join(LOGS, f"{r.batch}_cell{r.cell:03d}.csv")):
            x = line.strip().split(",")
            if x[0] == "cycle":
                cyc = int(x[1])
            elif x[0] == "vlim":
                vc.add(cyc)
        rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "life": r.cycle_life,
                     "vlim_cycles": len(vc), "first_vlim": min(vc) if vc else None})
    x = pd.DataFrame(rows)
    x["v"] = x.vlim_cycles > 0
    g = x.groupby("policy").v.agg(["sum", "size"])
    mixed = g[(g["sum"] > 0) & (g["sum"] < g["size"])].index.tolist()
    gb = x.groupby(["policy", "batch"]).v.agg(["sum", "size"])
    mixed_strata = [list(i) for i in gb[(gb["sum"] > 0) & (gb["sum"] < gb["size"])].index]
    late = x[x.first_vlim.notna() & (x.first_vlim > 5)]
    out = {"affected_cells": int(x.v.sum()), "policies_with_affected": int((g["sum"] > 0).sum()),
           "mixed_policies": mixed, "mixed_policy_batch_strata": mixed_strata,
           "mixed_policy_cells": x[x.policy.isin(mixed)].to_dict("records"),
           "late_onset_cells": late.to_dict("records")}
    # batch-matched comparison: every late-onset cell is in one batch; compare with that batch's other cells
    for b in sorted(late.batch.unique()):
        xb = x[x.batch == b]
        is_late = xb.index.isin(late.index)
        out[f"life_median_{b}"] = {"late_onset": float(xb[is_late].life.median()), "others": float(xb[~is_late].life.median()),
                                   "n_late": int(is_late.sum()), "n_others": int((~is_late).sum())}
    json.dump(out, open(os.path.join(ROOT, "results/vlim_within_policy.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in out.items() if k != "mixed_policy_cells"}, indent=1, default=str))


if __name__ == "__main__":
    main()
