"""2026-11-16 (v6, RAMP_RAW): recompute every monitor column of S2b (STL and the companion comparators) from the
stored traces (experiments/out/s2b_traces.pkl); no re-simulation. Same as s2b_reproto.py without its assertion that
the STL verdict is unchanged (v6 changes the ramp exemption). Companion flags from the environment (run_comp_trig.sh).
Old table: results/before_rampraw/.
usage: VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1 PAUSE_TRIG=1 F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 \
       ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2b_restl.py
"""
import os
import pickle
import sys
from multiprocessing import Pool

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s2b_sim_faults as B

TR = None


def init():
    global TR
    TR = pickle.load(open(os.path.join(HERE, "out/s2b_traces.pkl"), "rb"))


def job(x):
    tr = TR[(x["regime"], x["policy"])][x["fault"]]
    return {**x, **B.monitors(x["C1"], x["Q1"], x["C2"], tr), "stl_before": x["stl"]}


def main():
    R = pd.read_csv(os.path.join(B.ROOT, "results/s2b_runs.csv.gz"))
    R = R.drop(columns=[c for c in ("stl_before",) if c in R])
    ok = R[R.error.isna()] if "error" in R else R
    with Pool(min(int(os.environ.get("WORKERS", "4")), 4), initializer=init) as pool:
        rows = pool.map(job, ok.to_dict("records"), chunksize=8)
    N = pd.concat([pd.DataFrame(rows), R[~R.index.isin(ok.index)]], ignore_index=True)
    print("STL verdict changes:", pd.crosstab(N.stl_before, N.stl).to_dict())
    N.drop(columns=["stl_before"]).to_csv(os.path.join(B.ROOT, "results/s2b_runs.csv.gz"), index=False)
    B.summarise(N.drop(columns=["stl_before"]))


if __name__ == "__main__":
    main()
