"""Fresh red team v4 #10 (T4, 2026-11-15): largest sampling interval during the fast steps, all 124 cells, cycles 1-100.
Fast-step samples: I > 1.05C, charge part of the cycle; intervals > 60 s are gaps and are excluded (counted apart).
Also the interval around the C1 -> C2 switch (the two samples bracketing throughput Q1) for two-step policies.
Output: results/sampling_max.json, results/SAMPLING_MAX.md"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
rows = []
for r in d.itertuples():
    z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
    o, nos = z["offsets"], z["cycle_no"]
    Z = {k: z[k] for k in "tVI"}
    for j, n in enumerate(nos):
        if n < 1 or n > 100: continue
        t, V, I = (Z[k][o[j]:o[j + 1]].astype(float) for k in "tVI")
        if not (I > 0.05).any(): continue
        w = FI.charge_window(t, V, I, I); t, I = t[w], I[w]
        ts = 60.0 * t
        dt = np.diff(ts); fast = (I[1:] > 1.05) & (I[:-1] > 1.05)
        x = dt[fast & (dt <= 60.0)]
        if x.size == 0: continue
        q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * dt / 3600.0)])
        sw = None
        if abs(r.C1 - r.C2) > 1e-9 and r.Q1 < 80:
            k = np.searchsorted(q, r.Q1)
            if 0 < k < len(ts): sw = float(ts[k] - ts[k - 1])
        rows.append({"batch": r.batch, "cell": int(r.cell), "cycle": int(n), "max_dt": float(x.max()),
                     "n_gt5": int((x > 5.0).sum()), "n_gt5p05": int((x > 5.05).sum()), "n": int(x.size), "switch_dt": sw})
R = pd.DataFrame(rows)
s = R.switch_dt.dropna()
out = {"cells": int(R[["batch", "cell"]].drop_duplicates().shape[0]), "cycles": len(R),
       "max_dt_s": float(R.max_dt.max()), "max_dt_p99_s": float(R.max_dt.quantile(0.99)),
       "cycles_with_dt_gt5": int((R.n_gt5 > 0).sum()), "cycles_with_dt_gt5p05": int((R.n_gt5p05 > 0).sum()),
       "intervals_gt5": int(R.n_gt5.sum()), "intervals": int(R.n.sum()),
       "switch_n": int(s.size), "switch_dt_gt5": int((s > 5.0).sum()), "switch_dt_gt5p05": int(((s > 5.05) & (s <= 60)).sum()),
       "switch_dt_gt60": int((s > 60).sum()), "switch_dt_max_nogap": float(s[s <= 60].max()),
       "cycle_max_dt_quantiles": {str(p): float(R.max_dt.quantile(p)) for p in (0.5, 0.9, 0.99)},
       "top": R.sort_values("max_dt", ascending=False).head(10).to_dict("records")}
json.dump(out, open(os.path.join(ROOT, "results/sampling_max.json"), "w"), indent=1)
L = ["# Largest fast-step sampling interval, 124 cells, cycles 1-100 (experiments/rf_sampling_max.py)", "",
     *[f"- {k}: {v}" for k, v in out.items() if k != "top"], "", "Largest ten cycles:", "",
     pd.DataFrame(out["top"]).to_markdown(index=False)]
open(os.path.join(ROOT, "results/SAMPLING_MAX.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
