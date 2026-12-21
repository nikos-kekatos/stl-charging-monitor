"""Voltage at the last sample before the undeclared step-downs of the four second-batch cells (steelman round 1,
2026-11-16; audit item U1). Cells 2017-06-30/17, /21, /22, /25, cycles 1-100 whose category is insufficient evidence
with cause "verdict after the voltage limit" (experiments/out/categories_cache_99999_dl_pl.pkl). In each such charge,
the first sample of the fast phase (q < 80 %) whose current falls below the band of the active declared level
(3 %, at least 0.05C) after at least two samples in that band, and above 2C; reported: the voltage of the sample
before it. Output: results/STEPDOWN_VOLTAGE.md
usage: .venv/bin/python experiments/stepdown_voltage.py
"""
import os, pickle, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
from declared_protocol import LEVEL_TOL_ABS, LEVEL_TOL_REL
CELLS = [("2017-06-30", c) for c in (17, 21, 22, 25)]


def main():
    cache = {(c["batch"], int(c["cell"])): c for c in pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))}
    rows = []
    for b, c in CELLS:
        x = cache[(b, c)]
        z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
        o, nos = z["offsets"], list(z["cycle_no"])
        for n, v in x["cat"].items():
            if n > 100 or v[1] != "verdict after the voltage limit":
                continue
            j = nos.index(n)
            t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
            w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
            ts = 60.0 * t
            q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
            L = x["C1"] if False else None
            for i in range(2, len(I)):
                if q[i] >= 80:
                    break
                for lev in (x["C1"], x["C2"]):
                    bd = max(LEVEL_TOL_REL * lev, LEVEL_TOL_ABS)
                    if abs(I[i - 1] - lev) <= bd and abs(I[i - 2] - lev) <= bd and lev - I[i] > bd and I[i] > 2.0:
                        rows.append({"cell": f"{b}/{c}", "cycle": n, "level": lev, "I_after": I[i], "V_before": V[i - 1], "q": q[i]})
                        break
                else:
                    continue
                break
    R = pd.DataFrame(rows)
    L = ["# Voltage before the undeclared step-downs (experiments/stepdown_voltage.py)", "",
         f"charges {len(R)} in {R.cell.nunique()} cells; V_before min {R.V_before.min():.4f}, median {R.V_before.median():.4f}, "
         f"max {R.V_before.max():.4f}; share >= 3.598 V {(R.V_before >= 3.598).mean():.3f}", "",
         R.groupby("cell").agg(n=("cycle", "size"), V_min=("V_before", "min"), V_max=("V_before", "max"),
                               I_after=("I_after", "median")).round(4).to_markdown()]
    open(os.path.join(ROOT, "results/STEPDOWN_VOLTAGE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
