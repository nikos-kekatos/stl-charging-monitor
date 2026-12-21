"""S3 breakdown by perturbation (2026-11-15): flips per conclusive verdict for each downsampling factor and noise seed.
Same definitions as s3_band.summarise (inc and inc_gap are inconclusive; sat and vac are one conclusive class)."""
import os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def cls(v):
    return "inc" if v in ("inc", "inc_gap") or pd.isna(v) else ("viol" if v == "viol" else "ok")


R = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
R["o"], R["p"] = R.orig.map(cls), R.pert_verdict.map(cls)
R["conclusive"] = R.o != "inc"
R["flip"] = R.conclusive & (R.p != "inc") & (R.o != R.p)
R["edited"] = R.fault != "none"
R["factor"] = R.pert.map(lambda s: "noise" if s.startswith("noise") else s[:3])
g = R.groupby(["conf", "edited", "factor"]).agg(runs=("flip", "size"), conclusive=("conclusive", "sum"),
                                               flips=("flip", "sum"))
g["flips_per_conclusive"] = (g.flips / g.conclusive).round(4)
L = ["# S3 by perturbation (experiments/s3_by_factor.py, from results/s3_band.csv.gz)", "",
     "ds2 = every second sample (two offsets), ds5 = every fifth sample (one offset), noise = three seeds.", "",
     g.to_markdown()]
open(os.path.join(ROOT, "results/S3_BY_FACTOR.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
