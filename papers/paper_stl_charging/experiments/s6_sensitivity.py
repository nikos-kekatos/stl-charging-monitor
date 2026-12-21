"""S6 (review r2, 2026-11-15): one-at-a-time sensitivity of the adv verdict shares to the frozen constants, and
monitoring cost. Every 10th cycle from 30 on of the 120 cells (4.36C cells excluded). The constants are set through
the environment variables of stl_monitor.py (one process per configuration, see run_s6.sh).
Output: results/s6/<name>.csv.gz (one row per charge) and, for the baseline, timing columns.
usage: NAME=base [VL_S=...] ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s6_sensitivity.py --workers 4
"""
import os
import sys
import time
from multiprocessing import Pool

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}


def job(r):
    rows = []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        if n < 26 or n % 10:
            continue
        t0 = time.perf_counter()
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        res = M.verdict(S, r["C1"], r["Q1"], r["C2"])
        dt = time.perf_counter() - t0
        rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "verdict": res["verdict"],
                     "clause": res["first"][0] if res["first"] else None, "fast_vlim": res["fast_vlim"],
                     "n_raw": len(raw[0]), "n_grid": len(S["t"]), "sec": dt})
    return rows


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    name = os.environ.get("NAME", "base")
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()
            if (x.batch, int(x.cell)) not in EXCL]
    out = []
    with Pool(workers) as pool:
        for rows in pool.imap_unordered(job, jobs):
            out += rows
    R = pd.DataFrame(out).sort_values(["batch", "cell", "cycle"])
    R.to_csv(os.path.join(ROOT, f"results/s6/{name}.csv.gz"), index=False)
    print(name, len(R), "charges", {k: M.PARAMS[k] for k in M.PARAMS})


if __name__ == "__main__":
    main()
