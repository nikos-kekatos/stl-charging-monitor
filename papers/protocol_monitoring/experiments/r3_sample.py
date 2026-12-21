"""Disagreement and missed-departure adjudication sample (steelman round 3, 2026-11-16).

Internal critique A (r3) MAJOR 1: the charges on which the automaton and the one-sample-memory checker disagree were not
rated; internal critique B (r3) MAJOR 2: departures among insufficient-evidence charges, in particular those that rule R3
(step-down through a pause, PAUSE_TRIG=1) moved out of the deviation category, were never bounded.
Frames (Severson, paper configuration, frozen rules; the four 4.36C cells excluded; charges of every earlier rated
sample excluded):
  a  automaton deviation, checker not deviation (results/baseline_table_charges.csv.gz), at most 4 per cell
  b  checker deviation, automaton not deviation (all)
  c  automaton insufficient, checker taper, cycle > 100, at most 2 per cell
  d1 insufficient after cycle 100 that was a deviation under rule R2 (experiments/out/categories_cache_99999_dl_pl_r2rule.pkl,
     PAUSE_TRIG=0), at most 2 per cell
  d2 insufficient after cycle 100 that was insufficient under R2 too, at most 2 per cell
  ctrl  controls: 3 protective taper (both methods), 3 no finding, cycle > 100
Output (blind): results/adjudication_r3/SAMPLE.csv, plots/<ID>.png; key KEY_do_not_open_before_rating.csv (stratum,
categories under both methods and R2); frame sizes frame_sizes.csv. Seed 20261118.
usage: .venv/bin/python experiments/r3_sample.py
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import dev_r2_sample as D2  # noqa: E402
import heldout_sample as HS  # noqa: E402

SEED = 20261118
OUT = os.path.join(ROOT, "results/adjudication_r3")
N = {"a": 20, "b": 18, "c": 15, "d1": 12, "d2": 12, "ctrl_taper": 3, "ctrl_none": 3}
CAP = {"a": 4, "c": 2, "d1": 2, "d2": 2, "ctrl_taper": 1, "ctrl_none": 1}


def cache_cats(fn):
    S = pickle.load(open(os.path.join(ROOT, "experiments/out", fn), "rb"))
    out = {}
    for x in S:
        for n in x["cycles"]:
            c = x["cat"].get(int(n)) or x["cat"].get(n)
            out[(x["batch"], int(x["cell"]), int(n))] = c[0] if c else "none"
    return out


def capped(F, k, cap, rng):
    idx = rng.permutation(F.index.to_numpy())
    got, per = [], {}
    for i in idx:
        c = F.at[i, "cell_id"]
        if cap is not None and per.get(c, 0) >= cap:
            continue
        got.append(i); per[c] = per.get(c, 0) + 1
        if len(got) == k:
            break
    return got


def main():
    os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
    B = pd.read_csv(os.path.join(ROOT, "results/baseline_table_charges.csv.gz"))
    B = B[B.dataset == "Severson"].copy()
    B["batch"] = B.cell.str.split("_").str[0]; B["celln"] = B.cell.str.split("_").str[1].astype(int)
    B = B[[(b, c) not in D2.EXCL for b, c in zip(B.batch, B.celln)]]
    r2 = cache_cats("categories_cache_99999_dl_pl_r2rule.pkl")
    r3 = cache_cats("categories_cache_99999_dl_pl.pkl")
    B["r2"] = [r2.get((b, c, int(n)), "none") for b, c, n in zip(B.batch, B.celln, B.cycle)]
    B["r3"] = [r3.get((b, c, int(n)), "none") for b, c, n in zip(B.batch, B.celln, B.cycle)]
    assert (B.r3 == B.auto).mean() > 0.999, (B.r3 == B.auto).mean()
    seen = set()
    for f in ("results/adjudication/KEY_do_not_open_before_rating.csv", "results/adjudication_dev_r2/KEY_do_not_open_before_rating.csv"):
        K = pd.read_csv(os.path.join(ROOT, f))
        K = K[K.get("dataset", pd.Series(["Severson"] * len(K))).fillna("Severson") == "Severson"] if "dataset" in K else K
        seen |= set(zip(K.batch, K.cell.astype(int), K.cycle.astype(int)))
    B["seen"] = [(b, c, int(n)) in seen for b, c, n in zip(B.batch, B.celln, B.cycle)]
    B["cell_id"] = B.batch + "/" + B.celln.astype(str)
    late = B.cycle > 100
    frames = {"a": (B.auto == "deviation") & (B.qmt != "deviation"),
              "b": (B.qmt == "deviation") & (B.auto != "deviation"),
              "c": (B.auto == "insufficient") & (B.qmt == "taper") & late,
              "d1": (B.auto == "insufficient") & (B.r2 == "deviation") & late,
              "d2": (B.auto == "insufficient") & (B.r2 == "insufficient") & late,
              "ctrl_taper": (B.auto == "taper") & (B.qmt == "taper") & late,
              "ctrl_none": (B.auto == "none") & (B.qmt == "none") & late}
    rng = np.random.default_rng(SEED)
    rows, sizes = [], []
    for s, m in frames.items():
        G = B[m & ~B.seen]
        sizes.append({"stratum": s, "frame": int(m.sum()), "frame_unseen": len(G), "cells": G.cell_id.nunique()})
        for i in capped(G, N[s], CAP.get(s), rng):
            rows.append(dict(B.loc[i], stratum=s))
    S = pd.DataFrame(rows)
    assert not S.duplicated(["batch", "celln", "cycle"]).any()
    pol = {(x["batch"], int(x["cell"])): x for x in pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))}
    S["levels"] = [f"{pol[(b, c)]['C1']:g}-{pol[(b, c)]['C2']:g}" for b, c in zip(S.batch, S.celln)]
    S["switches"] = [f"{pol[(b, c)]['Q1']:g}" for b, c in zip(S.batch, S.celln)]
    S["end_fast"] = 80.0
    S["dataset"] = "Severson"; S["cell"] = S.celln
    S = S.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    S["ID"] = [f"T{k:03d}" for k in range(len(S))]
    S["policy_decl"] = [(lambda L, Q: f"{L[0]}C to {Q}% then {L[1]}C to 80% then 1C")(l.split("-"), q)
                        for l, q in zip(S.levels, S.switches)]
    S["batch_no"] = 1 + (np.arange(len(S)) * 3 // len(S))
    S[["ID", "dataset", "cell", "cell_id", "policy_decl", "levels", "switches", "end_fast", "cycle", "batch_no"]].to_csv(
        os.path.join(OUT, "SAMPLE.csv"), index=False)
    S[["ID", "batch", "cell", "cell_id", "cycle", "stratum", "auto", "qmt", "r2"]].to_csv(
        os.path.join(OUT, "KEY_do_not_open_before_rating.csv"), index=False)
    pd.DataFrame(sizes).to_csv(os.path.join(OUT, "frame_sizes.csv"), index=False)
    HS.series = D2.series
    for r in S.itertuples():
        HS.plot(r, os.path.join(OUT, "plots", f"{r.ID}.png"))
    print(len(S)); print(S.groupby("stratum").size()); print(pd.DataFrame(sizes).to_string())
    print(S.groupby("batch_no").ID.agg(["first", "last", "size"]))


if __name__ == "__main__":
    main()
