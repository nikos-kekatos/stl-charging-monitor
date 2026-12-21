"""Premise check for Proposition 1 (deep review 2026-10-25, exploratory): how far plateau samples lie from
the confirmed level.

For every confirmed step of the Phase 2 abstraction (ProtocolMonitor) in cycles 1..100, the relative deviation
|I - L| / L of its samples from the confirmed level L (the median of the confirming samples) is collected,
excluding samples inside a candidate window (the next plateau is being confirmed), samples of a step after its
voltage limit (the cycler tapers the current), rest samples, and the first and last sample of each step.
Output: results/plateau_noise.json (per-step maximum and 99th percentile; share of steps above 1 % and 1.48 %)
usage: .venv/bin/python experiments/plateau_noise.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstraction_causal as A
import declared_protocol as D

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


class M(D.ProtocolMonitor):
    def __init__(self, n):
        super().__init__(n)
        self.rec = []

    def update(self, t, V, I, T):
        k0 = self.k
        super().update(t, V, I, T)
        if (self.phase == "charge" and self.level is not None and self.k == k0 and self.cand is None
                and self.vlim_k != self.k and abs(I) > A.I_REST):
            self.rec.append((self.k, I, self.level))


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{int(r.cell):03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        for j, n in enumerate(nos):
            if n < 1 or n > 100:
                continue
            m = M(int(n))
            for x in zip(*(z[k][o[j]:o[j + 1]] for k in "tVIT")):
                m.update(*map(float, x))
            R = pd.DataFrame(m.rec, columns=["k", "I", "L"])
            for k, g in R.groupby("k"):
                g = g.iloc[1:-1]
                if len(g) < 3:
                    continue
                dv = np.abs(g.I - g.L) / g.L
                rows.append({"batch": r.batch, "cell": int(r.cell), "cycle": int(n), "step": int(k),
                             "level": float(g.L.iloc[0]), "p99": float(dv.quantile(0.99)), "max": float(dv.max())})
        print(r.batch, int(r.cell), flush=True)
    R = pd.DataFrame(rows)
    out = {"steps": len(R),
           "max_dev_percentiles": {str(p): float(R["max"].quantile(p / 100)) for p in (50, 90, 99, 99.9, 100)},
           "share_steps_max_above_1pct": float((R["max"] > 0.01).mean()),
           "share_steps_max_above_1.48pct": float((R["max"] > 0.0148).mean()),
           "steps_max_above_1pct": int((R["max"] > 0.01).sum()),
           "cells_with_steps_above_1pct": R[R["max"] > 0.01].groupby(["batch", "cell"]).size().reset_index()
           .rename(columns={0: "steps"}).to_dict("records")}
    json.dump(out, open(os.path.join(ROOT, "results/plateau_noise.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "cells_with_steps_above_1pct"}, indent=1))


if __name__ == "__main__":
    main()
