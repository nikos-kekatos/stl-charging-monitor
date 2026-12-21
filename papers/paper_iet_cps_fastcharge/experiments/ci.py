"""95 % intervals for the proportions reported in the Track A tables (after the freeze, exploratory).

Wilson score interval on the runs, and a cluster bootstrap that resamples whole clusters (policies for the fault
and knee tables, replicate groups for the relational table), because runs on one cell or policy are not
independent. Inputs: results/fault_injection.json and fault_injection_phys.json (runs_detail),
results/relational*.json (sweep runs at the thresholds of Table 5), results/knee_warning.json (rows).
Output: results/ci.json, results/CI.md
usage: .venv/bin/python experiments/ci.py
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RNG = np.random.default_rng(20261025)
B = 2000
Z = 1.959964


def wilson(k, n):
    if n == 0:
        return [None, None]
    p = k / n
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * np.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return [float(c - h), float(c + h)]


def cluster_boot(values, clusters):
    values = np.asarray(values, float)
    clusters = np.asarray(clusters)
    ids = np.unique(clusters)
    idx = {c: np.flatnonzero(clusters == c) for c in ids}
    est = []
    for _ in range(B):
        draw = RNG.choice(ids, ids.size)
        ii = np.concatenate([idx[c] for c in draw])
        est.append(values[ii].mean())
    return [float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))]


def summarise(vals, clusters):
    vals = np.asarray(vals, bool)
    pol = pd.Series(vals).groupby(np.asarray(clusters)).all()      # a cluster counts only if all its runs agree
    return {"p": float(vals.mean()), "k": int(vals.sum()), "n": int(vals.size),
            "wilson": wilson(int(vals.sum()), int(vals.size)), "cluster_boot": cluster_boot(vals, clusters),
            "clusters": int(len(set(clusters))),
            "wilson_clusters_all_runs": wilson(int(pol.sum()), int(pol.size)), "clusters_all_runs": int(pol.sum())}


def faults(path):
    f = json.load(open(os.path.join(ROOT, path)))
    R = pd.DataFrame(f["runs_detail"])
    out = {}
    for fault, g in R.groupby("fault"):
        out[fault] = {m: summarise(g[m], g.policy) for m in ("BMS", "STATIC", "PROTO")}
    cells = R.drop_duplicates(["batch", "cell"])
    out["false_alarm"] = {m: summarise(cells[f"base_{m}"], cells.policy) for m in ("BMS", "STATIC", "PROTO")}
    return out


def relational(path, picks):
    r = json.load(open(os.path.join(ROOT, path)))
    out = {}
    for x in r["sweep"]:
        if (x["monitor"], x["factor"]) not in picks:
            continue
        runs = pd.DataFrame(x["runs"], columns=["monitor", "slope", "group", "hit"])
        out[x["monitor"]] = {str(sl): summarise(g.hit, g.group) for sl, g in runs.groupby("slope")}
        out[x["monitor"]]["threshold_factor"] = x["factor"]
        out[x["monitor"]]["false_alarm_cells"] = x["false_alarm_cells"]
    return out


def knee():
    k = json.load(open(os.path.join(ROOT, "results/knee_warning.json")))
    out = {}
    for m, r in k["methods"].items():
        R = pd.DataFrame(r["rows"])
        out[m] = {"warned": summarise(R.warned, R.policy), "early": summarise(R.early, R.policy)}
    return out


def main():
    picks = {("PAIR", 2.0), ("DEVIANT", 1.5), ("SINGLE", 6.0), ("PEER_Z", 6.0)}
    out = {"faults": faults("results/fault_injection.json"),
           "faults_phys": faults("results/fault_injection_phys.json"),
           "relational_cv_before_deep_review": relational("results/relational.json", picks),
           "knee": knee()}
    for sig in ("hv_mV", "dT_dC"):
        p = os.path.join(ROOT, f"results/relational_{sig}.json")
        if os.path.exists(p):
            out[f"relational_{sig}_before_deep_review"] = relational(f"results/relational_{sig}.json", picks)
    json.dump(out, open(os.path.join(ROOT, "results/ci.json"), "w"), indent=1)
    fmt = lambda s: (f"{s['p']:.2f} [{s['cluster_boot'][0]:.2f}, {s['cluster_boot'][1]:.2f}] (Wilson {s['wilson'][0]:.2f}-{s['wilson'][1]:.2f}, "
                     f"n={s['n']}, clusters={s['clusters']}; Wilson over clusters {s['wilson_clusters_all_runs'][0]:.2f}-"
                     f"{s['wilson_clusters_all_runs'][1]:.2f}, {s['clusters_all_runs']}/{s['clusters']})")
    L = ["# 95 % intervals (cluster bootstrap; Wilson in brackets), experiments/ci.py", "", "## Faults (protocol monitor / static / BMS)", ""]
    for fault, v in out["faults"].items():
        L.append(f"- {fault}: PROTO {fmt(v['PROTO'])}; STATIC {fmt(v['STATIC'])}; BMS {fmt(v['BMS'])}")
    L += ["", "## Relational (constant-voltage duration; superseded by relational_v2.json, deep review M5)", ""]
    for m, v in out["relational_cv_before_deep_review"].items():
        L.append(f"- {m} (factor {v['threshold_factor']}, FA {v['false_alarm_cells']:.3f}): " +
                 "; ".join(f"{sl}: {fmt(s)}" for sl, s in v.items() if isinstance(s, dict)))
    L += ["", "## Knee", ""]
    for m, v in out["knee"].items():
        L.append(f"- {m}: warned {fmt(v['warned'])}; early {fmt(v['early'])}")
    open(os.path.join(ROOT, "results/CI.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
