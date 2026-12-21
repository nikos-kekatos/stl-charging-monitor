"""R2 with the 25-cycle lag inside the RTAMT specification (review 4, item 3.1), run after the freeze.

The frozen pipeline (rv_features.py) forms d_j = z_j - z_{j-w} in a FIFO and monitors historically(d <= 0).
Here RTAMT receives the raw CV duration of every monitored cycle and evaluates

    out = historically(((once[w,w](ok >= 0)) and (ok >= 0)) -> ((cv - once[w,w](cv)) <= 0))

ok is +1e9 for a gap-free cycle and -1e9 for a cycle with a sampling gap, so a pair is skipped when either
cycle has a gap (as the FIFO skips it) and the first w cycles, which have no lagged value, are skipped.
The reference value cancels in the difference (review 3, item 2.5), so raw durations are used.
The script checks the result against the frozen R2 of data/processed/rv_features.csv.

usage: .venv-rtamt/bin/python experiments/rtamt_native_lag.py
"""
import csv
import json
import os
import time
from collections import defaultdict

import rtamt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
W, LO, HI, N = 25, 2, 5, 100
BIG = 1e9
SPEC = f"out = historically(((once[{W},{W}](ok >= 0)) and (ok >= 0)) -> ((cv - once[{W},{W}](cv)) <= 0))"


def native_r2(rows):
    m = rtamt.StlDiscreteTimeSpecification()
    for v in ("cv", "ok", "out"):
        m.declare_var(v, "float")
    m.spec = SPEC
    m.parse()
    by = {int(r["cycle"]): r for r in rows}
    r, k, t0 = None, 0, time.perf_counter()
    for i, c in enumerate(range(HI + 1, N + 1)):
        x = by[c]
        r = m.update(i, [("cv", float(x["cv_s"])), ("ok", BIG if int(x["gaps"]) == 0 else -BIG)])
        k += 1
    return r, time.perf_counter() - t0, k


def main():
    sig = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/rv_signals.csv"))):
        sig[(r["batch"], int(r["cell"]))].append(r)
    frozen = {(r["batch"], int(r["cell"])): float(r["R2_w25_ref2-5"])
              for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/rv_features.csv")))}
    worst, secs, ups, rows = 0.0, 0.0, 0, []
    for key in sorted(frozen):
        v, dt, k = native_r2(sig[key])
        worst = max(worst, abs(v - frozen[key]))
        secs += dt; ups += k
        rows.append({"batch": key[0], "cell": key[1], "R2_native": v, "R2_frozen": frozen[key]})
    out = {"spec": SPEC, "cells": len(rows), "max_abs_diff_native_vs_frozen": worst,
           "us_per_update": 1e6 * secs / ups, "updates": ups}
    json.dump(out, open(os.path.join(ROOT, "results/rtamt_native_lag.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
