"""Summary of S6 (experiments/s6_sensitivity.py): adv verdict shares per configuration and age band, the share of
charges whose verdict differs from the baseline, and the monitoring cost of the baseline run.
Output: results/S6_SENSITIVITY.md, results/s6_sensitivity.json"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s5_calibrate as C

ROOT = os.path.join(HERE, "..")
D = os.path.join(ROOT, "results/s6")


def main():
    base = pd.read_csv(os.path.join(D, "base.csv.gz"))
    k = ["batch", "cell", "cycle"]
    rows = []
    for f in sorted(os.listdir(D)):
        name = f.replace(".csv.gz", "")
        R = pd.read_csv(os.path.join(D, f))
        R["band"] = R.cycle.map(C.band)
        R["agebin"] = R.cycle.map(lambda n: "26-100" if n <= 100 else ("101-700" if n <= 700 else "701-end"))
        J = R.merge(base[k + ["verdict"]], on=k, suffixes=("", "_base"))
        r = {"config": name, "charges": len(R), "changed_pct": round(100 * (J.verdict != J.verdict_base).mean(), 2)}
        for ab, g in R.groupby("agebin"):
            for v in ("viol", "inc", "inc_gap", "vac", "sat"):
                r[f"{v}_{ab}"] = round(100 * (g.verdict == v).mean(), 2)
        rows.append(r)
    T = pd.DataFrame(rows).set_index("config")
    order = ["base"] + [c for c in T.index if c != "base"]
    T = T.loc[order]
    cost = {"charges": int(len(base)), "ms_per_charge_median": round(1000 * base.sec.median(), 2),
            "ms_per_charge_p95": round(1000 * base.sec.quantile(0.95), 2),
            "us_per_raw_sample": round(1e6 * base.sec.sum() / base.n_raw.sum(), 2),
            "us_per_grid_point": round(1e6 * base.sec.sum() / base.n_grid.sum(), 2),
            "raw_per_charge_median": int(base.n_raw.median()), "grid_per_charge_median": int(base.n_grid.median())}
    json.dump({"table": T.reset_index().to_dict("records"), "cost": cost}, open(os.path.join(ROOT, "results/s6_sensitivity.json"), "w"), indent=1)
    cols = ["charges", "changed_pct"] + [c for c in T.columns if c.startswith(("viol_", "inc_", "vac_"))]
    L = ["# S6: sensitivity of the adv verdict shares to the constants (one at a time) and monitoring cost",
         "(experiments/s6_sensitivity.py, run_s6.sh; every 10th cycle from 30 on, 120 cells; shares in % of charges;",
         "inc = readings disagree, inc_gap = gap)", "", T[cols].to_markdown(), "",
         "Monitoring cost of the baseline (numpy monitor, one core, including charge segmentation and the 1 s grid):", "",
         json.dumps(cost, indent=1)]
    open(os.path.join(ROOT, "results/S6_SENSITIVITY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
