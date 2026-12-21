"""Downsampling sensitivity with both offsets (review 4, item 4.4), run after the freeze.

For the signals at full rate and at half rate with offset 0 (ds2) and offset 1 (ds2o1): H1 under LOPO
(as frozen), the partial Spearman of R2 with residual-df and within-stratum permutation inference
(review3.partial), and the rank agreement of R2 across the three versions.
Output: results/sensitivity_ds.json
usage: .venv/bin/python experiments/sensitivity_ds.py
"""
import json
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baselines import SEED, grouped
from exploratory import features, merged
from review3 import compare, partial
from rq1 import B3

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SRC = {"full": "data/processed/rv_signals.csv",
       "ds2": "data/processed/sensitivity/rv_signals_ds2.csv",
       "ds2o1": "data/processed/sensitivity/rv_signals_ds2o1.csv"}


def main():
    rng = np.random.default_rng(SEED)
    F, out = {}, {}
    for k, p in SRC.items():
        d = merged(features(os.path.join(ROOT, p)))
        F[k] = d.set_index(["batch", "cell"])["R2"]
        out[k] = {"H1": compare(d, grouped(d, "policy"), B3, B3 + ["R1", "R2", "R3", "R4"], "kfold", rng),
                  "partial_R2": partial(d, "R2", rng)}
    out["R2_rank_agreement"] = {f"{a}_vs_{b}": float(stats.spearmanr(F[a], F[b].loc[F[a].index])[0])
                                for a, b in (("full", "ds2"), ("full", "ds2o1"), ("ds2", "ds2o1"))}
    json.dump(out, open(os.path.join(ROOT, "results/sensitivity_ds.json"), "w"), indent=1)
    for k in SRC:
        v = out[k]
        print(k, "H1", round(v["H1"]["base"]["rmse_log10"], 4), "->", round(v["H1"]["new"]["rmse_log10"], 4),
              "p", round(v["H1"]["p_cell_signflip"], 4), "| R2 rho", round(v["partial_R2"]["rho"], 3),
              "p_df", round(v["partial_R2"]["p_t_residual_df"], 4), "p_perm", round(v["partial_R2"]["p_perm_within_policy_batch"], 4))
    print(out["R2_rank_agreement"])


if __name__ == "__main__":
    main()
