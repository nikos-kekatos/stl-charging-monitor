"""S1: whole-life monitoring of the STL specification (stl_monitor.py) on every cycle of the 124 cells.

Per cycle: the verdict of three specification variants (none: no voltage-limit clause; hold: taper at the limit;
adv: taper or advance on the limit), the clause robustness of adv, the evidence flags, the first-limit throughput,
the companion's throughput-aware checker (QSTATIC, e1_qstatic.run_qstatic) and the companion automaton's category
(categories_cache_99999_dl_pl.pkl). Constants: PLAN.md "Constants frozen" (2026-11-15).
Output: results/s1_cycles.csv.gz
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s1_whole_life.py [--workers 8]
"""
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

sys.path.insert(1, os.path.join(M.IET, "experiments"))
ROOT = os.path.join(HERE, "..")
VARIANTS = ("none", "hold", "adv")


def job(r):
    import e1_qstatic as Q
    import fault_injection as FI
    rows = []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        rec = {"batch": r["batch"], "cell": r["cell"], "policy": r["policy"], "cycle": n}
        for v in VARIANTS:
            M.VARIANT = v
            res = M.verdict(S, r["C1"], r["Q1"], r["C2"])
            rec[f"{v}_verdict"] = res["verdict"]
            rec[f"{v}_clause"] = res["first"][0] if res["first"] else None
            rec[f"{v}_t"] = res["first"][1] if res["first"] else None
            rec[f"{v}_q"] = res["first"][2] if res["first"] else None
        for c, x in res["rho"].items():
            rec[f"rho_{c}"] = x
            rec[f"cl_{c}"] = res["clause"][c]
        rec["ev"] = ";".join(f"{int(e)}{int(s)}" for e, s in res["evidence"])
        rec["fast_vlim"], rec["q_vlim"], rec["advanced"] = res["fast_vlim"], res["q_vlim"], res["advanced"]
        rec["q_end"] = float(S["q"][-1])
        try:
            w = FI.charge_window(t, V, I, T)
            qa = Q.run_qstatic(r["C1"], r["Q1"], r["C2"], *(x[w].astype(float) for x in (t, V, I, T)))
        except IndexError:
            qa = None
        rec["qstatic"] = qa is not None
        cat = r["cat"].get(n)
        rec["comp_cat"] = cat[0] if cat else "none"
        rec["comp_cause"] = cat[1] if cat else None
        rows.append(rec)
    M.VARIANT = "adv"
    return rows


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
    # comparator categories of the companion; COMP_CACHE keeps the one-sample-rule cache while the companion is
    # regenerated with its two-sample rule (r1, 2026-11-15)
    cache = pickle.load(open(os.environ.get("COMP_CACHE", os.path.join(M.IET, "experiments/out/categories_cache_99999_dl_pl.pkl")), "rb"))
    jobs = [{"batch": x["batch"], "cell": int(x["cell"]), "policy": x["policy"], "C1": x["C1"], "Q1": x["Q1"],
             "C2": x["C2"], "cat": x["cat"]} for x in cache]
    out = []
    with Pool(workers) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(f"{k + 1}/{len(jobs)} {rows[0]['batch'] if rows else ''} {rows[0]['cell'] if rows else ''} {len(rows)}", flush=True)
    R = pd.DataFrame(out).sort_values(["batch", "cell", "cycle"])
    R.to_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"), index=False)
    print(len(R), "cycles")


if __name__ == "__main__":
    main()
