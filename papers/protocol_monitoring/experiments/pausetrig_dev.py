"""2026-11-16: pause transitions after a fast step (a fast sample directly followed by |I| < 0.05C), cycles 1-25 and
1-100: voltage of the fast sample, throughput, and whether the transition lies in a declared switching band. Checks
the PAUSE_TRIG extension of the limit-triggered rule. Output: results/PAUSETRIG_DEV.md
usage: .venv/bin/python experiments/pausetrig_dev.py"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
F = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
rows = []
for _, r in F.iterrows():
    fn = os.path.join(ROOT, "data/processed", r["batch"], f"cell{int(r['cell']):03d}.npz")
    if not os.path.exists(fn):
        continue
    z = np.load(fn); o, nos = z["offsets"], list(z["cycle_no"])
    for j, n in enumerate(nos):
        if n < 1 or n > 100:
            continue
        t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
        w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
        if len(t) < 3:
            continue
        ts = 60.0 * t
        q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
        for k in np.flatnonzero((I[:-1] > 1.05) & (np.abs(I[1:]) < 0.05)):
            band = min(abs(q[k] - r["Q1"]), abs(q[k] - 80.0)) <= 2.0
            rows.append({"cycle": int(n), "pv": V[k], "q": q[k], "in_band": band})
D = pd.DataFrame(rows)
L = ["# Pause transitions after a fast sample (experiments/pausetrig_dev.py)", ""]
for name, sel in (("cycles 1-25", D.cycle <= 25), ("cycles 1-100", D.cycle <= 100)):
    for kind, s2 in (("in a switching band", D.in_band), ("outside the switching bands", ~D.in_band)):
        x = D[sel & s2].pv
        L.append(f"- {name}, {kind}: n = {len(x)}; V >= 3.5945: {(x >= 3.5945).sum()}; V >= 3.5975: {(x >= 3.5975).sum()}; "
                 f"V quantiles (50, 95, 99, 100 %) = {x.quantile([.5, .95, .99, 1]).round(4).tolist() if len(x) else []}")
open(os.path.join(ROOT, "results/PAUSETRIG_DEV.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
