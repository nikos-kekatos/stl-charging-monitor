"""Cell clustering of the deviation evidence (steelman round 3, internal critique A MAJOR 2), 2026-11-16.
(1) deviation precision of the round-2 sample (results/adjudication_dev_r2/adjudication_dev_r2_merged.csv): per cell,
    and a 95 % cell-cluster bootstrap interval (resample cells with replacement, 10,000 draws, seed 1);
(2) deviations after cycle 100 in the paper configuration (experiments/out/categories_cache_99999_dl_pl.pkl), per cell,
    with and without the four step-down cells of Section 5.1 (2017-06-30/17, /21, /22, /25; results/STEPDOWN_VOLTAGE.md).
Output: results/R3_CLUSTER.md
"""
import os, pickle, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import dev_r2_sample as D2
STEP = {"2017-06-30/17", "2017-06-30/21", "2017-06-30/22", "2017-06-30/25"}
L = ["# Cell clustering of the deviation evidence (experiments/r3_cluster.py)", ""]
M = pd.read_csv(os.path.join(ROOT, "results/adjudication_dev_r2/adjudication_dev_r2_merged.csv"))
print(M.columns.tolist())
lab = "cons"
d = M[M.cat == "deviation"].copy(); d["dep"] = (d[lab] == 1).astype(int)
pc = d.groupby("cell_id").dep.agg(["sum", "size"]).sort_values("size", ascending=False)
rng = np.random.default_rng(1); cells = pc.index.to_numpy(); est = []
for _ in range(10000):
    s = rng.choice(cells, cells.size, replace=True)
    est.append(pc.loc[s, "sum"].sum() / pc.loc[s, "size"].sum())
lo, hi = np.percentile(est, [2.5, 97.5])
L += [f"Deviation sample (round 2): {int(d.dep.sum())} of {len(d)} departures ({d.dep.mean():.3f}); cells {len(pc)}; "
      f"cell-cluster bootstrap 95 % interval {lo:.3f}-{hi:.3f}", "",
      f"Without the step-down cells: {int(d[~d.cell_id.isin(STEP)].dep.sum())} of {int((~d.cell_id.isin(STEP)).sum())}", "",
      pc.to_markdown(), ""]
F = D2.severson_frame(); dv = F[F.cat == "deviation"]
per = dv.groupby("cell_id").size().sort_values(ascending=False)
L += [f"Deviations after cycle 100 (paper configuration, 4.36C cells excluded): {len(dv)} in {dv.cell_id.nunique()} cells; "
      f"top five cells {int(per.head(5).sum())}; in the four step-down cells {int(dv.cell_id.isin(STEP).sum())}; "
      f"without them {int((~dv.cell_id.isin(STEP)).sum())} in {dv[~dv.cell_id.isin(STEP)].cell_id.nunique()} cells", "",
      per.head(10).to_markdown(), "", "Causes in the step-down cells:", "",
      dv[dv.cell_id.isin(STEP)].groupby(["cell_id", "cause"]).size().to_markdown(), ""]
open(os.path.join(ROOT, "results/R3_CLUSTER.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
