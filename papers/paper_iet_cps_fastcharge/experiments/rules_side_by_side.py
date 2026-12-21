"""Whole-life categories under the successive event rules, side by side (steelman round 1, 2026-11-16).

Reads the archived outputs of experiments/categories.py (no recomputation):
  R0 one-sample onset rule           results/before_vlim2/CATEGORIES_dl_pl.md  (2026-11-14)
  R1 two-sample onset (VLIM_MIN=2)   results/before_trig/CATEGORIES_dl_pl.md   (2026-11-15)
  R2 + limit-triggered step-down     results/before_ptrig/CATEGORIES_dl_pl.md  (2026-11-16, LIMIT_TRIG=1)
  R3 + step-down through a pause     results/CATEGORIES_dl_pl.md               (2026-11-16, PAUSE_TRIG=1, current)
Output: results/RULES_SIDE_BY_SIDE.md, results/rules_side_by_side.csv
usage: python3 experiments/rules_side_by_side.py
"""
import io
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RUNS = [("R0 one-sample onset", "results/before_vlim2/CATEGORIES_dl_pl.md"),
        ("R1 two-sample onset", "results/before_trig/CATEGORIES_dl_pl.md"),
        ("R2 + limit-triggered step-down", "results/before_ptrig/CATEGORIES_dl_pl.md"),
        ("R3 + step-down through a pause (current)", "results/CATEGORIES_dl_pl.md")]


def whole_life(path):
    L = open(os.path.join(ROOT, path)).read().split("\n")
    i = next(k for k, l in enumerate(L) if l.startswith("## Whole life"))
    j = next(k for k in range(i, len(L)) if L[k].startswith("| cycles"))
    rows = []
    for l in L[j:]:
        if not l.startswith("|"):
            break
        rows.append(l)
    t = pd.read_csv(io.StringIO("\n".join(r for k, r in enumerate(rows) if k != 1)), sep="|", skipinitialspace=True)
    t = t.drop(columns=[c for c in t.columns if c.strip() == "" or c.startswith("Unnamed")])
    t.columns = [c.strip() for c in t.columns]
    t["cycles"] = t["cycles"].str.strip()
    return t


def main():
    out = []
    for name, p in RUNS:
        t = whole_life(p)
        t["rule"] = name
        out.append(t)
    A = pd.concat(out)
    A["deviation_n"] = (A.deviation_pct * A.charges / 100).round().astype(int)
    A["insufficient_n"] = (A.insufficient_pct * A.charges / 100).round().astype(int)
    A.to_csv(os.path.join(ROOT, "results/rules_side_by_side.csv"), index=False)
    piv = A.pivot_table(index="cycles", columns="rule", values=["deviation_pct", "insufficient_pct"], sort=False)
    post = A[A.cycles != "1-100"].groupby("rule", sort=False).agg(charges=("charges", "sum"), dev=("deviation_n", "sum"),
                                                                    ins=("insufficient_n", "sum"))
    post["dev_pct"] = (100 * post.dev / post.charges).round(2)
    post["ins_pct"] = (100 * post.ins / post.charges).round(2)
    L = ["# Whole-life categories under the successive event rules (experiments/rules_side_by_side.py)", "",
         "Severson cells other than the four 4.36C cells; per cent of charges by cycle band; from archived runs.", "",
         piv.round(2).to_markdown(), "", "After cycle 100 (counts recomputed from the band percentages, rounding +-1):", "",
         post.to_markdown()]
    open(os.path.join(ROOT, "results/RULES_SIDE_BY_SIDE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
