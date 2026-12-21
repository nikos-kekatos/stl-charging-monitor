"""Cell-clustered bootstrap intervals for the whole-life verdict shares of Table tab:s1 (steelman r1, rubric item 5,
2026-11-16). 1,000 resamples of cells (with replacement) within each age band; 95 % percentile intervals.
Input: results/s1_cycles.csv.gz (monitor v6), 4.36C cells excluded. Output: results/S1_BOOT.md, results/s1_boot.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s1_boot.py"""
import json
import os
import numpy as np
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EX = {("2018-04-12", c) for c in (7, 10, 16, 45)}
BANDS = [(26, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
S = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"), low_memory=False)
S = S[~S[["batch", "cell"]].apply(tuple, axis=1).isin(EX)]
S["key"] = S.batch + "|" + S.cell.astype(str)
S["band"] = None
for a, b in BANDS:
    S.loc[S.cycle.between(a, b), "band"] = f"{a}-{b if b < 99999 else 'end'}"
S = S[S.band.notna()]
cols = {"adv_viol": S.adv_verdict == "viol", "hold_viol": S.hold_verdict == "viol", "none_viol": S.none_verdict == "viol",
        "adv_inc": S.adv_verdict.isin(["inc", "inc_gap"]), "limit": S.fast_vlim.astype(bool)}
for k, v in cols.items():
    S[k] = v.astype(float)
rng = np.random.default_rng(20261116)
rows, out = [], {}
for band, g in list(S.groupby("band", sort=False)) + [("101-700", S[S.cycle.between(101, 700)]), ("101-end", S[S.cycle > 100])]:
    agg = g.groupby("key")[list(cols)].agg(["sum", "count"])
    keys = agg.index.to_numpy()
    est = {k: g[k].mean() for k in cols}
    bs = {k: [] for k in cols}
    for _ in range(1000):
        ii = rng.integers(0, len(keys), len(keys))
        sub = agg.iloc[ii]
        for k in cols:
            bs[k].append(sub[(k, "sum")].sum() / sub[(k, "count")].sum())
    r = {"band": band, "cells": len(keys), "charges": len(g)}
    for k in cols:
        lo, hi = np.percentile(bs[k], [2.5, 97.5])
        r[k] = f"{100 * est[k]:.2f} [{100 * lo:.2f}, {100 * hi:.2f}]"
        out.setdefault(band, {})[k] = [100 * est[k], 100 * lo, 100 * hi]
    rows.append(r)
json.dump(out, open(os.path.join(ROOT, "results/s1_boot.json"), "w"), indent=1)
L = ["# S1 verdict shares with cell-clustered bootstrap intervals (experiments/s1_boot.py)", "",
     "Per cent of charges, 95 % percentile interval over 1,000 resamples of cells within the band; 4.36C cells excluded.", "",
     pd.DataFrame(rows).to_markdown(index=False)]
open(os.path.join(ROOT, "results/S1_BOOT.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
