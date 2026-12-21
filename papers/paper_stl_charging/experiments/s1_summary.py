"""S1 summary: verdict shares by age band for the three specification variants, the companion automaton and the
companion's throughput-aware checker; causes and confusion tables. Cycles 1-25 are the development split.
Excluded as in the companion whole-life table: the four 4.36C cells (2018-04-12 cells 7, 10, 16, 45), whose level is
below the declared one on every cycle (reported separately).
Output: results/S1_WHOLE_LIFE.md, results/s1_summary.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s1_summary.py
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
BANDS = [(1, 25), (26, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]


def band(n):
    for a, b in BANDS:
        if a <= n <= b:
            return f"{a}-{b if b < 99999 else 'end'}"


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"))
    pol = pd.read_csv(os.path.join(ROOT, "../paper_iet_cps_fastcharge/data/processed/severson_features.csv"))
    R = R.merge(pol[["batch", "cell", "C1", "Q1", "C2"]], on=["batch", "cell"])
    R["excl"] = [(b, c) in EXCL for b, c in zip(R.batch, R.cell)]
    R["band"] = R.cycle.map(band)
    X = R[~R.excl]
    order = [band(a) for a, _ in BANDS]
    rows = []
    for b in order:
        g = X[X.band == b]
        r = {"cycles": b, "cells": g[["batch", "cell"]].drop_duplicates().shape[0], "charges": len(g),
             "fast_vlim_pct": 100 * g.fast_vlim.mean()}
        for v in ("none", "hold", "adv"):
            r[f"{v}_viol"] = 100 * (g[f"{v}_verdict"] == "viol").mean()
        r["adv_inc"] = 100 * g.adv_verdict.isin(["inc", "inc_gap"]).mean()
        r["adv_vac"] = 100 * (g.adv_verdict == "vac").mean()
        r["adv_sat"] = 100 * (g.adv_verdict == "sat").mean()
        r["comp_dev"] = 100 * (g.comp_cat == "deviation").mean()
        r["comp_ins"] = 100 * (g.comp_cat == "insufficient").mean()
        r["qstatic"] = 100 * g.qstatic.mean()
        rows.append(r)
    T = pd.DataFrame(rows).set_index("cycles").round(2)
    old = X[X.cycle > 100]
    adv_v = old[old.adv_verdict == "viol"].copy()

    def region(r):
        q = r.adv_q
        two = abs(r.C1 - r.C2) > 1e-9
        if r.adv_clause == "end":
            return "end of charge"
        if r.adv_clause != "lev":
            return r.adv_clause
        if two and q < r.Q1 - 2:
            return "lev: step 1"
        if two and abs(q - r.Q1) <= 2:
            return "lev: Q1 band"
        if q < 78:
            return "lev: last fast step"
        if q <= 82:
            return "lev: 80 % band"
        return "lev: 1C tail"
    adv_v["region"] = adv_v.apply(region, axis=1)
    reg = adv_v.region.value_counts()
    conf = pd.crosstab(old.adv_verdict, old.comp_cat, margins=True)
    confq = pd.crosstab(old.adv_verdict, old.qstatic, margins=True)
    comp_causes = pd.crosstab(old.comp_cause.fillna("none"), old.adv_verdict)
    two = old[(old.C1 - old.C2).abs() > 1e-9]
    lim = two[two.fast_vlim]
    adv_share = float(lim.advanced.mean())
    adv_by_band = (two[two.fast_vlim].groupby("band").advanced.mean() * 100).round(1).reindex(order).dropna()
    ex = R[R.excl]
    out = {"table": T.reset_index().to_dict("records"), "regions_adv_viol_after_100": reg.to_dict(),
           "n_after_100": int(len(old)), "excluded_cells_adv_viol_pct": float(100 * (ex.adv_verdict == "viol").mean()),
           "excluded_cells_charges": int(len(ex)),
           "two_step_vlim_charges_after_100": int(len(lim)), "share_limit_before_switch": adv_share}
    json.dump(out, open(os.path.join(ROOT, "results/s1_summary.json"), "w"), indent=1, default=str)
    L = ["# S1: whole-life monitoring (experiments/s1_whole_life.py, s1_summary.py)", "",
         f"{len(R)} charges of {R[['batch','cell']].drop_duplicates().shape[0]} cells; table without the four 4.36C cells "
         f"({len(ex)} charges, adv violation {out['excluded_cells_adv_viol_pct']:.1f} %). Cycles 1-25 = development split.",
         "Percentages of charges. none/hold/adv = STL variants (violation); adv_inc includes gaps; comp = companion "
         "automaton (deviation, insufficient evidence); qstatic = companion throughput-aware checker (alarm).", "",
         T.to_markdown(), "",
         f"## Cycles > 100 ({len(old)} charges): regions of the first adv violation", "", reg.to_frame("charges").to_markdown(), "",
         "## adv verdict vs companion category (cycles > 100)", "", conf.to_markdown(), "",
         "## adv verdict vs throughput-aware checker alarm (cycles > 100)", "", confq.to_markdown(), "",
         "## companion cause vs adv verdict (cycles > 100)", "", comp_causes.to_markdown(), "",
         f"Two-step policies, cycles > 100, charges with a fast-step limit: {len(lim)}; limit before Q1 - 2 %: "
         f"{100 * adv_share:.1f} %", "", "By band (%):", "", adv_by_band.to_frame("limit before switch %").to_markdown()]
    open(os.path.join(ROOT, "results/S1_WHOLE_LIFE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
