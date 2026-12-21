"""Severson variance feature per cohort cell -> data/processed/severson_features.csv.

log10 var(Q_100(V) - Q_10(V)) from the files' `Qdlin` (discharge capacity interpolated on a fixed
voltage grid), with cycles indexed as in the authors' code (record index = cycle number; record 0
holds no samples). For the five continued cells cycles 10 and 100 lie in the batch-1 part.
Also writes the declared policy (C1, Q1, C2) and the cycle-life label from cohort124.csv.
"""
import csv, os, re
import h5py, numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw")
FILES = {b: os.path.join(RAW, f"{b}_batchdata_updated_struct_errorcorrect.mat")
         for b in ("2017-05-12", "2017-06-30", "2018-04-12")}

def parse(p):
    m = re.match(r"([\d.]+)C\((\d+)%\)-([\d.]+)C", p.replace("-newstructure", ""))
    return tuple(map(float, m.groups())) if m else (np.nan, np.nan, np.nan)

# Truncated policy strings resolved from the measured step currents (cycles 5, 10, 50 all show
# plateaus at 4.0C and 5.5C; see data/DATA_NOTES.md). The red team's guess "-5C" was wrong.
OVERRIDE = {("2017-06-30", 12): "4C(31%)-5.5C"}

cohort = list(csv.DictReader(open(os.path.join(ROOT, "data/processed/cohort124.csv"))))
out, open_files = [], {}
for r in cohort:
    b, c = r["batch"], int(r["cell"])
    f = open_files.setdefault(b, h5py.File(FILES[b], "r"))
    cyc = f[f["batch"]["cycles"][c, 0]]
    q10 = np.asarray(f[cyc["Qdlin"][10, 0]]).ravel()
    q100 = np.asarray(f[cyc["Qdlin"][100, 0]]).ravel()
    pol = OVERRIDE.get((b, c), r["policy"])
    C1, Q1, C2 = parse(pol)
    out.append({"batch": b, "cell": c, "policy": pol.replace("-newstructure", ""),
                "C1": C1, "Q1": Q1, "C2": C2, "cycle_life": float(r["cycle_life"]),
                "logvar": float(np.log10(np.var(q100 - q10)))})
with open(os.path.join(ROOT, "data/processed/severson_features.csv"), "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
bad = [o for o in out if not np.isfinite(o["C1"])]
print(len(out), "cells;", len(bad), "with unparsed policy:", [(o["batch"], o["cell"], o["policy"]) for o in bad])
