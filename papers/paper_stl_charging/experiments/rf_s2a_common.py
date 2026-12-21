"""Red-team 2026-11-18, item 5: recorded faults scored on one common set of cells.

Reads results/s2a_runs.csv.gz (experiments/s2a_recorded_faults.py). Columns as in its summarise(): STL detection =
adv violation on an unedited charge that is not violated; automaton = new obligation (proto) and new conclusive
obligation (proto_conclusive); checker = qstatic. Common set A: cells whose unedited charge none of the three flags
(base_stl != viol, no automaton finding, no checker alarm), so STL keeps inconclusive unedited charges. Common set B:
as A, and the unedited STL verdict is conclusive (sat or vac). Writes results/S2A_COMMON.md.
"""
import os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = pd.read_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz"))
R = R[R.mag.isna()].copy()
R["stl_det"] = (R.stl == "viol")
R["stl_inc"] = R.stl.isin(["inc", "inc_gap"])
cA = (R.base_stl != "viol") & ~R.base_proto.astype(bool) & ~R.base_qstatic.astype(bool)
cB = cA & R.base_stl.isin(["sat", "vac"])
L = ["# Recorded faults on a common set of cells (experiments/rf_s2a_common.py)", "",
     "Set A: unedited charge flagged by none of the three monitors (STL inconclusive kept). Set B: A and STL conclusive.",
     "Rates are fractions of runs; STL_inc = edited charge inconclusive under STL.", ""]
for name, c in (("A", cA), ("B", cB)):
    G = R[c].groupby(["cycle", "fault"]).agg(n=("cell", "size"), STL=("stl_det", "mean"), STL_inc=("stl_inc", "mean"),
                                            AUT=("proto", "mean"), AUT_conc=("proto_conclusive", "mean"),
                                            CHECKER=("qstatic", "mean")).round(3)
    L += [f"## Set {name}", "", G.to_markdown(), ""]
# STL runs outside set A (cells flagged by the automaton or the checker but not violated by STL)
O = R[(R.base_stl != "viol") & ~cA]
G = O.groupby(["cycle", "fault"]).agg(n=("cell", "size"), STL=("stl_det", "mean"), STL_inc=("stl_inc", "mean")).round(3)
L += ["## STL on cells that it keeps but the automaton or the checker flags", "", G.to_markdown(), ""]
open(os.path.join(ROOT, "results/S2A_COMMON.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
