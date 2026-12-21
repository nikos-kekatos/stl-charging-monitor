"""Measured fast-step current of every cell labelled 4.8C(80%)-4.8C (red team v3, 2026-11-01).

For cycles 1..100 of each cell, the level of a cycle is the median of the charging samples above 3C and below
3.59 V (the fast step before any voltage limit). Output: results/level_48c.json, results/LEVEL_48C.md.
usage: python3 experiments/level_48c.py
"""
import csv
import json
import os

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def main():
    cells = [r for r in csv.reader(open(os.path.join(ROOT, "data/processed/cohort124.csv")))
             if len(r) > 2 and r[2].startswith("4.8C(80%)-4.8C")]
    out = []
    for b, c, pol, *_ in cells:
        z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{int(c):03d}.npz"))
        o, nos, I, V = z["offsets"], z["cycle_no"], z["I"], z["V"]
        lv = []
        for j, n in enumerate(nos):
            if 1 <= n <= 100:
                i, v = I[o[j]:o[j + 1]], V[o[j]:o[j + 1]]
                m = (i > 3.0) & (v < 3.59)
                if m.sum() >= 10:
                    lv.append(float(np.median(i[m])))
        out.append({"batch": b, "cell": int(c), "label": pol, "cycles": len(lv), "level_median_C": round(float(np.median(lv)), 4),
                    "level_min_C": round(min(lv), 4), "level_max_C": round(max(lv), 4)})
    json.dump(out, open(os.path.join(ROOT, "results/level_48c.json"), "w"), indent=1)
    L = ["# Measured fast-step current of the 4.8C(80%)-4.8C cells, cycles 1-100", "",
         "experiments/level_48c.py; level = median of charging samples > 3C and < 3.59 V per cycle.", "",
         "| batch | cell | label | cycles | median level (C) | min | max |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['batch']} | {r['cell']} | {r['label']} | {r['cycles']} | {r['level_median_C']} | {r['level_min_C']} | {r['level_max_C']} |"
          for r in out]
    open(os.path.join(ROOT, "results/LEVEL_48C.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
