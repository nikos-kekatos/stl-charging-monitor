"""S0: constants of the STL monitor from the development split (cycles 1-25 of every cell), fixed before S1-S5.

Measured on the grid signals of the monitor (stl_monitor.py, defaults), development cycles only:
  - rise of the current between two grid points while V >= 3.5995 V (KAPPA candidate: the largest rise);
  - voltage while the 1C tail is in constant voltage (q >= 82 %, I < 0.9C): the regulation band (ETA_V candidate);
  - relative deviation of the current from the declared level on plateau samples (V < 3.59 V, away from switching
    bands and ramps): the noise of the level (TAU_REL candidate);
  - verdict counts of the defaults on the development split.
Output: results/s0_dev_constants.json, results/S0_DEV_CONSTANTS.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s0_dev_constants.py
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
DEV = 25


def main():
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    rises, vcv, dev, cnt, ex = [], [], [], collections.Counter(), []
    for r in d.itertuples():
        for n, (t, V, I, T) in M.cell_cycles(r.batch, r.cell):
            if n > DEV:
                break
            res, S = M.monitor_charge(t, V, I, r.C1, r.Q1, r.C2)
            if res is None:
                continue
            cnt[res["verdict"]] += 1
            if res["verdict"] == "viol":
                ex.append((r.batch, int(r.cell), r.policy, n, res["first"][0], round(res["first"][2], 2)))
            L = S["V"] >= 3.5995
            m = L[1:] & L[:-1] & ~S["G"][1:]
            rises.append(np.diff(S["I"])[m])
            cv = (S["q"] >= 82) & (S["I"] < 0.9) & (S["I"] > 0.1)
            vcv.append(S["V"][cv])
            D = M.levels(S["q"], r.C1, r.Q1, r.C2)
            plain = np.isnan(D[:, 1]) & (S["V"] < 3.59) & ~S["G"] & (S["t"] >= M.T_R) & (S["q"] < 80)
            dev.append(np.abs(S["I"][plain] - D[plain, 0]) / D[plain, 0])
        print(r.batch, r.cell, flush=True)
    rises, vcv, dev = map(np.concatenate, (rises, vcv, dev))
    pct = lambda x, ps: {str(p): float(np.percentile(x, p)) for p in ps}
    cells_viol = sorted({(b, c, p) for b, c, p, *_ in ex})
    out = {"dev_cycles": f"1-{DEV}", "defaults": M.PARAMS,
           "rise_at_limit_C": pct(rises, (50, 99, 99.9, 99.99, 100)), "n_rise": int(rises.size),
           "V_tail_cv": pct(vcv, (0.01, 0.1, 1, 50, 99, 100)), "n_vcv": int(vcv.size),
           "rel_dev_plateau": pct(dev, (50, 99, 99.9, 99.99, 100)), "n_dev": int(dev.size),
           "verdicts": dict(cnt), "cells_with_violation": cells_viol,
           "violation_first_clause": dict(collections.Counter(e[4] for e in ex))}
    json.dump(out, open(os.path.join(ROOT, "results/s0_dev_constants.json"), "w"), indent=1, default=str)
    L = ["# S0: constants from the development split (cycles 1-25), experiments/s0_dev_constants.py", "",
         f"defaults: {M.PARAMS}", "",
         f"- rise of I between grid points at V >= 3.5995 V (C), n = {out['n_rise']}: {out['rise_at_limit_C']}",
         f"- V in the constant-voltage phase of the tail (V), n = {out['n_vcv']}: {out['V_tail_cv']}",
         f"- |I - D| / D on plateau samples, n = {out['n_dev']}: {out['rel_dev_plateau']}",
         f"- verdicts with the defaults: {out['verdicts']}",
         f"- cells with a violation: {cells_viol}",
         f"- first clause: {out['violation_first_clause']}"]
    open(os.path.join(ROOT, "results/S0_DEV_CONSTANTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
