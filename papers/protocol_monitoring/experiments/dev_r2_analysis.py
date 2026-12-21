"""Analysis of the deviation sample of steelman round 2 (2026-11-16): precision of the deviation category under the
frozen rules on charges that no earlier rating saw. Raters A (Claude Opus) and B (Claude Sonnet), blind; consensus =
agreed label, else consensus.csv (third adjudicator).
Output: results/ADJUDICATION_DEV_R2.md
usage: .venv/bin/python experiments/dev_r2_analysis.py"""
import glob, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from adjudication_analysis import wilson, kappa, LAB
A = os.path.join(ROOT, "results/adjudication_dev_r2")
r = {k: pd.concat([pd.read_csv(f, dtype={"ID": str}) for f in sorted(glob.glob(os.path.join(A, f"ratings_{k}_b*.csv")))]).set_index("ID")
     for k in "AB"}
K = pd.read_csv(os.path.join(A, "KEY_do_not_open_before_rating.csv"), dtype={"ID": str}).set_index("ID")
d = K.join(r["A"].label.rename("A")).join(r["B"].label.rename("B"))
assert d[["A", "B"]].notna().all().all() and len(d) == 61
C = pd.read_csv(os.path.join(A, "consensus.csv"), dtype={"ID": str}).set_index("ID")
d["cons"] = [a if a == b else int(C.loc[i, "label"]) for i, a, b in zip(d.index, d.A, d.B)]
d["cons_name"] = d.cons.map(LAB)
L = ["# Deviation sample, steelman round 2 (experiments/dev_r2_analysis.py)", "",
     "Raters: two LLM raters blind to the key (A: Claude Opus, B: Claude Sonnet; default sampling settings; same",
     "instructions as the held-out sample, adapted to two-step policies). Not a human adjudication.", "",
     f"Charges {len(d)}; agreement {int((d.A == d.B).sum())} of {len(d)}; Cohen's kappa (5 labels) "
     f"{kappa(d.A, d.B):.3f}; disagreements {int((d.A != d.B).sum())}.", ""]
for name, g in (("Severson deviations (after cycle 100, 4.36C cells excluded)", d[(d.dataset == "Severson") & (d.cat == "deviation")]),
                ("HUST deviation", d[(d.dataset == "HUST") & (d.cat == "deviation")]),
                ("all deviations", d[d.cat == "deviation"])):
    k = int((g.cons == 1).sum()); lo, hi = wilson(k, len(g))
    L.append(f"- {name}: {len(g)} charges, departures {k} ({k / len(g):.3f}), Wilson 95 % {lo:.3f}-{hi:.3f}; "
             f"labels {g.cons_name.value_counts().to_dict()}")
L += ["", "Monitor category x consensus label:", "", pd.crosstab([d.dataset, d.cat], d.cons_name).to_markdown(), "",
      "Deviation cause x consensus label:", "",
      pd.crosstab(d[d.cat == "deviation"].cause, d[d.cat == "deviation"].cons_name).to_markdown(), "",
      "Frame (Severson after cycle 100, 120 cells): results/adjudication_dev_r2/frame_sizes.csv "
      "(deviation 333 unseen + 10 in earlier samples).", ""]
open(os.path.join(ROOT, "results/ADJUDICATION_DEV_R2.md"), "w").write("\n".join(L) + "\n")
d.to_csv(os.path.join(A, "adjudication_dev_r2_merged.csv"))
print("\n".join(L))
