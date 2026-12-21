"""Build the 124-cell cohort of Severson et al. 2019 from data/processed/cells.csv.

Rules copied from the authors' released code, data/reference/severson_LoadData.ipynb
(github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation,
"Load Data.ipynb"):
  - delete batch-1 cells 8, 10, 12, 13, 22 (do not reach 80% capacity);
  - batch-1 cells 0-4 continue as batch-2 cells 7, 8, 9, 15, 16: merge, life = life1 + life2 - 1
    (verified: the notebook's add_len = [662, 981, 1060, 208, 482] equals each batch-2
    cycle_life minus 1; source repo commit 1ef13d27c66dc3d73affdaa008fbeba5687b2ea4);
  - delete batch-3 cells 2, 23, 32, 37, 42, 43 (noisy channels).
Writes data/processed/cohort124.csv.
"""
import csv, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B1, B2, B3 = "2017-05-12", "2017-06-30", "2018-04-12"
DROP = {(B1, c) for c in (8, 10, 12, 13, 22)} | {(B3, c) for c in (2, 23, 32, 37, 42, 43)}
CONT = {0: 7, 1: 8, 2: 9, 3: 15, 4: 16}          # batch-1 cell -> batch-2 continuation

rows = {(r["batch"], int(r["cell"])): r for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/cells.csv")))}
out = []
for (b, c), r in sorted(rows.items()):
    if (b, c) in DROP or (b == B2 and c in CONT.values()):
        continue
    life, cont = float(r["cycle_life"]), ""
    if b == B1 and c in CONT:
        r2 = rows[(B2, CONT[c])]
        life, cont = life + float(r2["cycle_life"]) - 1, f"{B2}:{CONT[c]}"
    out.append({"batch": b, "cell": c, "policy": r["policy"], "cycle_life": life, "continued_in": cont})
with open(os.path.join(ROOT, "data/processed/cohort124.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), "cells")
