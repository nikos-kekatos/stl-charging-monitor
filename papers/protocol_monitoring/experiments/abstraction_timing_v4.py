"""Re-time the causal abstraction with the paper flags (steelman round 1, 2026-11-16; audit item S4).

Same 10 cells and cycles 1..100 as experiments/rq2.py (abstraction_cost, timing without tracemalloc), with the
current abstraction (VLIM_MIN=2, LIMIT_TRIG=1, PAUSE_TRIG=1, CAUSAL_DELAY=1 and the other defaults). Records the
load average before and after. Output: results/abstraction_timing_v4.json
usage: .venv/bin/python experiments/abstraction_timing_v4.py
"""
import json
import os
import platform
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstraction_causal as A
from rq2 import CELLS, ROOT


def main():
    la0 = os.getloadavg()
    best = None
    for rep in range(3):
        t0, s2 = time.perf_counter(), 0
        for b, c in CELLS:
            z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
            o, nos = z["offsets"], z["cycle_no"]
            for j, n in enumerate(nos):
                if n > 100:
                    break
                A.run_cycle(int(n), *(z[k][o[j]:o[j + 1]] for k in "tVIT"))
                s2 += o[j + 1] - o[j]
        us = 1e6 * (time.perf_counter() - t0) / s2
        best = us if best is None else min(best, us)
    flags = {k: getattr(A, k, None) for k in ("VLIM_MIN", "LIMIT_TRIG", "PAUSE_TRIG", "CAUSAL_DELAY", "DV_TRIG")}
    out = {"cells": len(CELLS), "samples": int(s2), "us_per_sample_best_of_3": best, "flags": flags,
           "loadavg_before": la0, "loadavg_after": os.getloadavg(), "python": platform.python_version()}
    json.dump(out, open(os.path.join(ROOT, "results/abstraction_timing_v4.json"), "w"), indent=1, default=str)
    print(out)


if __name__ == "__main__":
    main()
