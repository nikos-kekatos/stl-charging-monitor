"""Experiment E3 (red team v3, 2026-11-01, exploratory): the declared-protocol monitor over the whole recorded life.

The monitor of declared_protocol.py (same abstraction, bands and automaton; DejaVu not rerun) runs on every
cycle >= 1 of the 124 cells instead of cycles 1 to 100. For each band of cycles it reports the cycles with a
declared-protocol verdict (levelDeclared, levelConfirmed, startInBand, startInconclusive, switchDeadline,
noExtraStep, tailBeforeCv), their root causes (declared_protocol.diagnose), the cycles with a voltage-limited fast
step (fastStepNotVoltageLimited), and the same verdict share without the five cells whose deviation is already
found in cycles 1 to 100 (the four 4.36C cells and the cell whose C2 step is never delivered).
Output: results/e3_eol.json, results/E3_EOL.md
usage: .venv/bin/python experiments/e3_eol.py [--workers 10]
"""
import collections
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import declared_protocol as D

BINS = [(1, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
VERD = ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline", "noExtraStep",
        "tailBeforeCv")


def cell_log_all(b, c, C1, Q1, C2):
    z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
    o, nos = z["offsets"], z["cycle_no"]
    lines, dsp = [], D.declared(C1, Q1, C2)
    for k, bands in dsp["levels"].items():
        lines += [("declared", k, lo, hi) for lo, hi in bands]
    for k, bands in dsp["starts"].items():
        lines += [("band", k, lo, hi) for lo, hi in bands]
    lines += [("tail", t) for t in dsp["tails"]]
    for j, n in enumerate(nos):
        if n < 1:
            continue
        m = D.ProtocolMonitor(int(n))
        for x in zip(*(z[key][o[j]:o[j + 1]] for key in "tVIT")):
            m.update(*map(float, x))
        if m.signals is None:
            m._finish(60.0 * float(z["t"][o[j + 1] - 1]))
        lines += m.out
    return lines


def job(r):
    lines = cell_log_all(r["batch"], int(r["cell"]), r["C1"], r["Q1"], r["C2"])
    ref, vl = D.protocol_automaton(lines)
    dsp = D.declared(r["C1"], r["Q1"], r["C2"])
    cyc_at, cur, cycles = {}, 0, []
    for i, e in enumerate(lines, start=1):
        if e[0] == "cycle":
            cur = e[1]; cycles.append(cur)
        cyc_at[i] = cur
    verd = collections.defaultdict(set)
    for p in VERD:
        for i in ref.get(p, []):
            verd[cyc_at[i]].add(p)
    vlim = sorted({cyc_at[i] for i in ref.get("fastStepNotVoltageLimited", [])})
    gaps = sorted({cyc_at[i] for i in ref.get("noDataGap", [])})
    causes = {k: sorted(v) for k, v in D.diagnose(lines, ref, dsp).items()}
    return {**r, "cycles": cycles, "verdict_cycles": {int(c): sorted(v) for c, v in verd.items()},
            "vlim_cycles": vlim, "gap_cycles": gaps, "causes": causes}


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = d[["batch", "cell", "policy", "C1", "Q1", "C2"]].to_dict("records")
    out = []
    with Pool(workers) as pool:
        for k, x in enumerate(pool.imap_unordered(job, rows)):
            out.append(x)
            print(f"{k + 1}/{len(rows)} {x['batch']} {x['cell']} cycles {len(x['cycles'])}", flush=True)
    # cells whose deviation is found in cycles 1-100 (results/PROTOCOL.md root causes)
    known = {(x["batch"], x["cell"]) for x in out
             if any(c <= 100 for k, v in x["causes"].items() if k.startswith(("level outside", "C2 step not")) for c in v)}
    T, causes_bin = [], collections.defaultdict(collections.Counter)
    for lo, hi in BINS:
        n = nv = nvl = nk = nvk = cells = 0
        for x in out:
            cs = [c for c in x["cycles"] if lo <= c <= hi]
            if not cs:
                continue
            cells += 1
            v = [c for c in cs if c in x["verdict_cycles"]]
            n += len(cs); nv += len(v); nvl += sum(lo <= c <= hi for c in x["vlim_cycles"])
            if (x["batch"], x["cell"]) not in known:
                nk += len(cs); nvk += len(v)
            for k, cc in x["causes"].items():
                causes_bin[(lo, hi)][k] += sum(lo <= c <= hi for c in cc)
        T.append({"cycles": f"{lo}-{hi if hi < 99999 else 'end'}", "cells": cells, "charges": n,
                  "verdict_pct": round(100 * nv / n, 2) if n else None,
                  "vlim_pct": round(100 * nvl / n, 2) if n else None,
                  "charges_other_cells": nk, "verdict_pct_other_cells": round(100 * nvk / nk, 2) if nk else None})
    T = pd.DataFrame(T)
    C = pd.DataFrame({f"{lo}-{hi if hi < 99999 else 'end'}": causes_bin[(lo, hi)] for lo, hi in BINS}).fillna(0).astype(int)
    late = [x for x in out if any(c > 100 for c in x["verdict_cycles"])]
    newcells = [(x["batch"], x["cell"], x["policy"]) for x in late
                if not any(c <= 100 for c in x["verdict_cycles"])]
    res = {"cells": len(out), "known_deviation_cells": sorted(map(list, known)), "table": T.to_dict("records"),
           "causes_by_bin": C.to_dict(), "cells_with_first_verdict_after_100": [list(c) for c in newcells],
           "per_cell": out}
    json.dump(res, open(os.path.join(ROOT, "results/e3_eol.json"), "w"), indent=1, default=str)
    L = ["# E3: declared-protocol monitor over the whole recorded life (experiments/e3_eol.py)", "",
         f"{len(out)} cells; known deviation cells (found in cycles 1-100): {sorted(known)}", "",
         "verdict_pct: charges with a declared-protocol verdict; vlim_pct: charges with a voltage-limited fast step", "",
         T.to_markdown(index=False), "", "Root causes (charges) by band of cycles:", "", C.to_markdown(), "",
         f"Cells whose first verdict comes after cycle 100: {len(newcells)}: {newcells}"]
    open(os.path.join(ROOT, "results/E3_EOL.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
