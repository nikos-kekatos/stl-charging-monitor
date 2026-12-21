"""Holm adjustment of the pre-specified 13-test secondary family with the corrected R2 partial-Spearman p
(deep review 2026-10-25: the value 0.32 in the paper was computed but not recorded).
Inputs: results/rq1.json (secondary family p values as frozen), results/review3.json (corrected R2 p values).
Output: results/holm_family.json
usage: .venv/bin/python experiments/holm_family.py
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def holm(ps):
    order = sorted(ps, key=ps.get)
    m, adj, run = len(ps), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        adj[k] = run
    return adj


def main():
    sec = json.load(open(os.path.join(ROOT, "results/rq1.json")))["secondary"]
    ps = {k: v.get("p_one_sided", v.get("p_two_sided")) for k, v in sec.items()}
    r2 = json.load(open(os.path.join(ROOT, "results/review3.json")))["partial_spearman"]["R2"]["all_cells"]
    key = "partial Spearman R2 given policy and batch"
    out = {"family_size": len(ps), "frozen_p_R2": ps[key]}
    for name, p in (("t_53df", r2["p_t_residual_df"]), ("perm_within_policy_batch", r2["p_perm_within_policy_batch"])):
        q = dict(ps); q[key] = p
        out[f"R2_p_{name}"] = p
        out[f"R2_holm_{name}"] = holm(q)[key]
    json.dump(out, open(os.path.join(ROOT, "results/holm_family.json"), "w"), indent=1)
    print(out)


if __name__ == "__main__":
    main()
