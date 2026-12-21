"""R1-R4 robustness features (ANALYSIS_PLAN.FROZEN-20261024.md Section 4) with RTAMT online monitors.

Runs in .venv-rtamt (Python 3.9; RTAMT 0.3.5's parser does not import on Python >= 3.13).
For every cell and every configuration (w, reference window) the past-time STL monitors are fed one
sample per cycle, from cycle 6 (or the end of the reference window plus 1) to cycle n = 100, and the
robustness at cycle n is the feature. An independent numpy computation of the same values is kept as
a cross-check and as the hand-written baseline for RQ2 (timings in results/rq2_rtamt.json).
This script never reads cycle life.

usage: .venv-rtamt/bin/python experiments/rv_features.py
"""
import csv
import json
import os
import time
from collections import defaultdict

import numpy as np
import rtamt

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N = int(os.environ.get("N_CYCLES", "100"))
SUFFIX = "" if N == 100 else f"_n{N}"
CONFIGS = [(w, ref) for w in (10, 25, 50) for ref in ((2, 5), (2, 10))]
PRIMARY = (25, (2, 5))
if N != 100:            # the plan uses n = 50 for the primary configuration only
    CONFIGS = [PRIMARY]

SPECS = {"R1": ("z_cv", "out = historically(z_cv <= 0.0)"),
         "R2": ("d_cv", "out = historically(d_cv <= 0.0)"),
         "R3": ("z_hv", "out = historically(z_hv >= 0.0)"),
         "R4": ("z_dT", "out = historically(z_dT <= 0.0)")}


def monitor(var, spec, xs):
    m = rtamt.StlDiscreteTimeSpecification()
    m.declare_var(var, "float")
    m.declare_var("out", "float")
    m.spec = spec
    m.parse()
    r = None
    t0 = time.perf_counter()
    for i, x in enumerate(xs):
        r = m.update(i, [(var, float(x))])
    return r, time.perf_counter() - t0, len(xs)


def reference_value(kind, xs):
    """numpy re-computation of 'historically(x <= 0)' (or >= 0) robustness at the last sample."""
    xs = np.asarray(xs, float)
    return float(-xs.max()) if kind == "le" else float(xs.min())


def cell_streams(rows, w, ref):
    rows = [r for r in rows if int(r["gaps"]) == 0]
    by = {int(r["cycle"]): r for r in rows}
    lo, hi = ref
    refv = {k: np.median([float(by[c][k]) for c in range(lo, hi + 1) if c in by])
            for k in ("cv_s", "hv_mV", "dT_dC")}
    cyc = [c for c in sorted(by) if hi < c <= N]
    z = {k: [float(by[c][k]) - refv[k] for c in cyc] for k in refv}
    # causal lag-w difference (FIFO of length w over the monitored cycles)
    pos = {c: i for i, c in enumerate(cyc)}
    d = [z["cv_s"][i] - z["cv_s"][pos[c - w]] for i, c in enumerate(cyc) if (c - w) in pos]
    return {"z_cv": z["cv_s"], "d_cv": d, "z_hv": z["hv_mV"], "z_dT": z["dT_dC"]}, len(cyc)


def main():
    sig = defaultdict(list)
    for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/rv_signals.csv"))):
        sig[(r["batch"], int(r["cell"]))].append(r)
    out, timing, worst = [], defaultdict(lambda: [0.0, 0]), 0.0
    for (b, c), rows in sorted(sig.items()):
        rec = {"batch": b, "cell": c}
        for w, ref in CONFIGS:
            streams, ncyc = cell_streams(rows, w, ref)
            tag = f"w{w}_ref{ref[0]}-{ref[1]}"
            rec[f"n_monitored_{tag}"] = ncyc
            for rid, (var, spec) in SPECS.items():
                if rid in ("R1", "R3", "R4") and w != CONFIGS[0][0] and f"{rid}_w{CONFIGS[0][0]}_ref{ref[0]}-{ref[1]}" in rec:
                    rec[f"{rid}_{tag}"] = rec[f"{rid}_w{CONFIGS[0][0]}_ref{ref[0]}-{ref[1]}"]
                    continue
                xs = streams[var]
                val, dt, k = monitor(var, spec, xs)
                timing[rid][0] += dt; timing[rid][1] += k
                chk = reference_value("ge" if rid == "R3" else "le", xs)
                worst = max(worst, abs(val - chk))
                rec[f"{rid}_{tag}"] = val
        out.append(rec)
        print(b, c, {k: round(v, 2) for k, v in rec.items() if k.endswith("w25_ref2-5") and k.startswith("R")}, flush=True)
    p = os.path.join(ROOT, f"data/processed/rv_features{SUFFIX}.csv")
    with open(p, "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(out[0])); wr.writeheader(); wr.writerows(out)
    res = {"rtamt_version": "0.3.5", "max_abs_diff_rtamt_vs_numpy": worst,
           "per_update_us": {k: 1e6 * v[0] / v[1] for k, v in timing.items()},
           "updates": {k: v[1] for k, v in timing.items()}}
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    json.dump(res, open(os.path.join(ROOT, f"results/rq2_rtamt{SUFFIX}.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
