"""Data files for the pgfplots figures of main.tex, with assertions against results/.

fig_partial_r2.dat  rank residuals (policy and batch removed) of R2 and of log10 cycle life;
                    asserts the Pearson r of the residuals equals the partial Spearman in rq1.json.
fig_zcv.dat         z_cv(j) for cycles 6..100 of the shortest- and longest-lived cell of the policy
                    with the most replicates (deterministic choice, no inspection of curves).
usage: .venv/bin/python figures/make_figures.py
"""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import LinearRegression

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
TAG = "w25_ref2-5"

d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
f = pd.read_csv(os.path.join(ROOT, "data/processed/rv_features.csv"))
d = d.merge(f, on=["batch", "cell"], validate="one_to_one")
d["y"] = np.log10(d.cycle_life)
X = pd.get_dummies(d[["policy", "batch"]], drop_first=True).astype(float).to_numpy()
ry, rx = stats.rankdata(d.y), stats.rankdata(d[f"R2_{TAG}"])
ey = ry - LinearRegression().fit(X, ry).predict(X)
ex = rx - LinearRegression().fit(X, rx).predict(X)
r = stats.pearsonr(ex, ey)[0]
ref = json.load(open(os.path.join(ROOT, "results/rq1.json")))["secondary"]["partial Spearman R2 given policy and batch"]["rho"]
assert abs(r - ref) < 1e-9, (r, ref)
pd.DataFrame({"x": ex, "y": ey, "batch": d.batch.map({"2017-05-12": 1, "2017-06-30": 2, "2018-04-12": 3})}) \
    .to_csv(os.path.join(HERE, "fig_partial_r2.dat"), sep=" ", index=False)

s = pd.read_csv(os.path.join(ROOT, "data/processed/rv_signals.csv"))
counts = d.groupby("policy").size()
pol = counts.sort_values(kind="stable").index[-1]
grp = d[d.policy == pol].sort_values("cycle_life")
cells = [grp.iloc[0], grp.iloc[-1]]
cols = {}
for tag, c in zip(("short", "long"), cells):
    x = s[(s.batch == c.batch) & (s.cell == c.cell) & (s.gaps == 0)].set_index("cycle").cv_s
    refv = x.loc[2:5].median()
    cols[tag] = (x.loc[6:100] - refv)
idx = cols["short"].index.intersection(cols["long"].index)
pd.DataFrame({"cycle": idx, "short": cols["short"].loc[idx].values, "long": cols["long"].loc[idx].values}) \
    .to_csv(os.path.join(HERE, "fig_zcv.dat"), sep=" ", index=False)
meta = {"policy": pol, "replicates": int(counts[pol]),
        "short": {"batch": cells[0].batch, "cell": int(cells[0].cell), "life": float(cells[0].cycle_life)},
        "long": {"batch": cells[1].batch, "cell": int(cells[1].cell), "life": float(cells[1].cycle_life)},
        "partial_rho_R2": r}
json.dump(meta, open(os.path.join(HERE, "figures_meta.json"), "w"), indent=1)
print(json.dumps(meta, indent=1))
