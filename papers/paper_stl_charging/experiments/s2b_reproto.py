"""2026-11-16: recompute the comparator columns of S2b (companion automaton, throughput checker, BMS) from the stored
traces (experiments/out/s2b_traces.pkl) after the companion's limit-triggered taper rule (LIMIT_TRIG=1, DV_TRIG=5 mV,
VLIM_MIN=2, CAUSAL_DELAY=1). The simulation and the STL columns are unchanged; the STL verdict is recomputed and
asserted equal to the stored one as a check. Old table: results/before_comp_trig/.
usage: LIMIT_TRIG=1 ... F2B_EXACT=1 DEADLINE_FIX=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2b_reproto.py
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
    m = B.monitors(x["C1"], x["Q1"], x["C2"], tr)
    assert m["stl"] == x["stl"], (x["regime"], x["policy"], x["fault"], m["stl"], x["stl"])
    return {**x, "proto_keys": m["proto_keys"], "proto_t": m["proto_t"], "qstatic_t": m["qstatic_t"], "bms_t": m["bms_t"]}


def main():
    R = pd.read_csv(os.path.join(B.ROOT, "results/s2b_runs.csv.gz"))
    ok = R[R.error.isna()] if "error" in R else R
    with Pool(int(os.environ.get("WORKERS", "4")), initializer=init) as pool:
        rows = pool.map(job, ok.to_dict("records"), chunksize=8)
    N = pd.concat([pd.DataFrame(rows), R[~R.index.isin(ok.index)]], ignore_index=True)
    N.to_csv(os.path.join(B.ROOT, "results/s2b_runs.csv.gz"), index=False)
    B.summarise(N)


if __name__ == "__main__":
    main()
