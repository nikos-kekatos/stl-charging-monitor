"""2026-11-15: voltage before every step-down out of the band of a fast step, cycles 1-25 (development split) and
1-100, to choose DV_TRIG of the limit-triggered rule. Output: results/TRIG_DEV.md, results/trig_dev.json.
usage: LIMIT_TRIG=0 .venv/bin/python experiments/trig_dev.py"""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstraction_causal as A
ROOT = A.ROOT
F = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
rows = []
for _, r in F.iterrows():
    b, c = r["batch"], int(r["cell"])
    fn = os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz")
    if not os.path.exists(fn):
        continue
    z = np.load(fn); o, nos = z["offsets"], list(z["cycle_no"])
    for j, n in enumerate(nos):
        if n < 1 or n > 100:
            continue
        m = A.CycleMonitor(int(n))
        for x in zip(*(z[k][o[j]:o[j + 1]] for k in "tVIT")):
            m.update(*map(float, x))
        for pv, I, lev, k in getattr(m, "stepdowns", []):
            declared = any(abs(I - L) <= 0.03 * L + 0.05 for L in (float(r["C2"]), 1.0)) if k == 1 else abs(I - 1.0) <= 0.08
            rows.append({"batch": b, "cell": c, "cycle": int(n), "k": k, "pv": pv, "I": I, "level": lev,
                         "to_declared": bool(declared)})
D = pd.DataFrame(rows)
L = ["# Voltage before step-downs out of the band of a fast step (experiments/trig_dev.py, LIMIT_TRIG=0)", ""]
out = {}
for name, sel in (("dev 1-25", D.cycle <= 25), ("1-100", D.cycle <= 100)):
    for kind, s2 in (("to an undeclared level", ~D.to_declared), ("to a declared level", D.to_declared)):
        x = D[sel & s2].pv
        q = x.quantile([0, .01, .05, .5, .95, 1]).round(4).tolist() if len(x) else []
        key = f"{name}, {kind}"
        out[key] = {"n": int(len(x)), "quantiles_0_1_5_50_95_100": q,
                    **{f"ge_{t}": int((x >= t).sum()) for t in (3.5945, 3.5965, 3.5975, 3.5985, 3.5995)}}
        L += [f"- {key}: n = {len(x)}; V quantiles (0, 1, 5, 50, 95, 100 %) = {q}; " +
              ", ".join(f"V >= {t}: {out[key]['ge_'+str(t)]}" for t in (3.5945, 3.5965, 3.5975, 3.5985, 3.5995))]
L += ["", "Gap check (undeclared step-downs, 1-100): V below 3.5945 V:",
      str(D[(~D.to_declared) & (D.pv < 3.5945)].groupby(["batch", "cell"]).size().to_dict())]
json.dump(out, open(os.path.join(ROOT, "results/trig_dev.json"), "w"), indent=1)
open(os.path.join(ROOT, "results/TRIG_DEV.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
