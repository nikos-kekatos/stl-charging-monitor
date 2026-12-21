"""Experiment E1, part A2 (2026-11-01): the throughput-aware per-sample checker (e1_qstatic.run_qstatic) on the
switch-point shift attack A2 of experiments/phys/p3_attacks.py (calibrated simulator, 61 policies x 3 cells,
shifts 1, 2, 3, 5 % early and late). The A2 traces were not stored by P3, so they are simulated again with the
same calls (sim_charge.simulate, same variant and seed). Credited only when the nominal charge raises no alarm.
Output: results/e1_qstatic_a2.json, results/E1_QSTATIC_A2.md
usage: .venv/bin/python experiments/e1_qstatic_a2.py [--workers 10]
"""
import json
import os
import sys
from multiprocessing import Pool

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "phys"))
from p1_phys_faults import policies, VARIANTS
from p3_attacks import SHIFT


def job(args):
    pol, var = args
    import sim_charge as S
    from e1_qstatic import run_qstatic
    C1, Q1, C2 = pol["C1"], pol["Q1"], pol["C2"]
    nom = S.simulate(C1, Q1, C2, None, variant=var, seed=var)
    b = run_qstatic(C1, Q1, C2, *[nom[c] for c in "tVIT"])
    rows = [{"policy": pol["policy"], "variant": var, "mag": 0.0, "QSTATIC": b is not None}]
    for s in SHIFT:
        for f, sign in (("F2a", -1), ("F2b", 1)):
            tr = S.simulate(C1, Q1, C2, f, mag=s, variant=var, seed=var)
            a = run_qstatic(C1, Q1, C2, *[tr[c] for c in "tVIT"])
            rows.append({"policy": pol["policy"], "variant": var, "mag": sign * s, "QSTATIC": a is not None and b is None})
    return rows


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    jobs = [(p, v) for p in policies() for v in VARIANTS]
    rows = []
    with Pool(workers) as pool:
        for k, o in enumerate(pool.imap_unordered(job, jobs)):
            rows += o
            print(f"{k + 1}/{len(jobs)}", flush=True)
    R = pd.DataFrame(rows)
    N, F = R[R.mag == 0.0], R[R.mag != 0.0]
    t = F.groupby("mag").agg(n=("policy", "size"), QSTATIC=("QSTATIC", "mean")).round(3)
    L = ["# E1, A2 switch-point shift on the calibrated simulator: throughput-aware per-sample checker",
         "experiments/e1_qstatic_a2.py; PROTO and STATIC for the same attack are in results/ATTACKS.md", "",
         f"False alarms on nominal charges: {int(N.QSTATIC.sum())} of {len(N)}", "", t.to_markdown()]
    json.dump({"nominal": len(N), "false_alarms": int(N.QSTATIC.sum()), "table": t.reset_index().to_dict("records"),
               "rows": rows}, open(os.path.join(ROOT, "results/e1_qstatic_a2.json"), "w"), indent=1)
    open(os.path.join(ROOT, "results/E1_QSTATIC_A2.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
