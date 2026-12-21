"""S1 under the cycler's charge counter (main dataset).

For every charge of the 124 cells, run the specification (variant adv) twice on the same raw samples: with the
throughput integrated from the current (the observation model of the paper) and with the throughput taken from the
cycler's charge counter Qc (stl_monitor.charge_raw_q). Both runs use monitor_charge_n with the declared two-step
policy [C1, C2], switch [Q1] and merge="equal", which equals the two-step monitor (regress_nstep.py).
Output: results/s1_cycles_qc.csv.gz and results/S1_QC.md (verdict shares by cycle range for both sources, and the
cross-tab of the two adv verdicts).
usage: ../../tools/heavy_gate.sh run stl_s1_qc -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s1_qc.py --workers 4
       ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s1_qc.py --summary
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

ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "results/s1_cycles_qc.csv.gz")
MD = os.path.join(ROOT, "results/S1_QC.md")
BANDS = [(1, 25), (26, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 10 ** 6)]


def job(r):
    M.VARIANT = "adv"
    z = np.load(os.path.join(M.IET, "data/processed_qc", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], z["cycle_no"]
    A = {k: z[k] for k in ("t", "V", "I", "Qc")}
    rows = []
    for j, n in enumerate(nos):
        if n < 1:
            continue
        t, V, I, Qc = (A[k][o[j]:o[j + 1]] for k in ("t", "V", "I", "Qc"))
        rec = {"batch": r["batch"], "cell": r["cell"], "cycle": int(n), "C1": r["C1"]}
        for src, q in (("int", None), ("qc", Qc)):
            res, S = M.monitor_charge_n(t, V, I, [r["C1"], r["C2"]], [r["Q1"]], merge="equal", Qc=q)
            if res is None:
                rec[f"{src}_verdict"] = None
                continue
            rec[f"{src}_verdict"] = res["verdict"]
            rec[f"{src}_clause"] = res["first"][0] if res["first"] else None
            rec[f"{src}_q"] = res["first"][2] if res["first"] else None
            rec[f"{src}_qend"] = float(S["q"][-1])
        if rec.get("int_verdict") is not None:
            rows.append(rec)
    return rows


def summary():
    R = pd.read_csv(OUT)
    R = R[R.cycle <= R.groupby(["batch", "cell"]).cycle.transform("max")]
    R["band"] = pd.cut(R.cycle, [b[0] - 1 for b in BANDS] + [BANDS[-1][1]],
                       labels=[f"{a}-{b if b < 10 ** 6 else 'end'}" for a, b in BANDS])
    L = ["# S1 under the cycler's charge counter (main dataset, variant adv)", "",
         f"Charges: {len(R)} of {R.groupby(['batch', 'cell']).ngroups} cells. Same raw samples; throughput integrated "
         "from the current (int) or from the cycler counter Qc (qc).", ""]
    for name, D in (("all 124 cells", R), ("without the four 4.36C cells", R[~((R.batch == "2018-04-12") & R.cell.isin([7, 10, 16, 45]))])):
        L += [f"## Verdict shares (%) by cycle range, {name}", ""]
        rows = []
        for b, g in D.groupby("band", observed=True):
            row = {"cycles": b, "n": len(g)}
            for src in ("int", "qc"):
                row[f"{src} violated"] = round(100 * (g[f"{src}_verdict"] == "viol").mean(), 2)
                row[f"{src} inconclusive"] = round(100 * g[f"{src}_verdict"].astype(str).str.startswith("inc").mean(), 2)
            rows.append(row)
        L += [pd.DataFrame(rows).to_markdown(index=False), ""]
        a = D[D.cycle > 100]
        for src in ("int", "qc"):
            k = int((a[f"{src}_verdict"] == "viol").sum())
            L.append(f"- after cycle 100, {src}: {k} violated of {len(a)} ({100 * k / len(a):.2f} %)")
        L.append("")
    a = R[R.cycle > 100]
    L += ["## adv verdict after cycle 100: integrated current (rows) vs counter (columns), all cells", "",
          pd.crosstab(a.int_verdict, a.qc_verdict, margins=True).to_markdown(), "",
          "## first failing clause of the violations after cycle 100", "",
          pd.DataFrame({"int": a[a.int_verdict == "viol"].int_clause.value_counts(),
                        "qc": a[a.qc_verdict == "viol"].qc_clause.value_counts()}).fillna(0).astype(int).to_markdown(), ""]
    open(MD, "w").write("\n".join(L))
    print("\n".join(L))


def main():
    if "--summary" in sys.argv:
        return summary()
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    cache = pickle.load(open(os.path.join(M.IET, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
    jobs = [{"batch": x["batch"], "cell": int(x["cell"]), "C1": x["C1"], "Q1": x["Q1"], "C2": x["C2"]} for x in cache]
    out = []
    with Pool(workers) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(f"{k + 1}/{len(jobs)} {len(rows)}", flush=True)
    pd.DataFrame(out).sort_values(["batch", "cell", "cycle"]).to_csv(OUT, index=False)
    print(len(out), "charges")
    summary()


if __name__ == "__main__":
    main()
