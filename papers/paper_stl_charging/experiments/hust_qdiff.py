"""HUST: throughput at the 5C -> 1C switch from the integrated current (q_sw, int run) and from the cycler counter
(q_sw, qc run), per charge (steelman r1 audit P2, 2026-11-16).
Output: results/HUST_QINT_QC.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/hust_qdiff.py"""
import os
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
k = ["cell", "cycle"]
A = pd.read_csv(os.path.join(ROOT, "results/hust_s1_cycles.csv.gz"), usecols=k + ["q_sw"])
B = pd.read_csv(os.path.join(ROOT, "results/hust_s1_cycles_qc.csv.gz"), usecols=k + ["q_sw"])
J = A.merge(B, on=k, suffixes=("_int", "_qc")).dropna()
d = J.q_sw_int - J.q_sw_qc
L = ["# HUST: integrated vs counter throughput at the switch (experiments/hust_qdiff.py)", "",
     f"charges with a switch in both runs: {len(J)}; q_int - q_qc (percentage points): min {d.min():.3f}, "
     f"q1 {d.quantile(0.01):.3f}, median {d.median():.3f}, q99 {d.quantile(0.99):.3f}, max {d.max():.3f}; "
     f"largest absolute difference {d.abs().max():.3f}"]
open(os.path.join(ROOT, "results/HUST_QINT_QC.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
