"""Red team v4 R1/R6/R7 (2026-11-14): the three categories of finding, computed by code.

The abstraction, bands and automaton are those of declared_protocol.py (protocol logs unchanged, so the DejaVu
agreement still applies). One side observation is added: when a fast step reaches the voltage limit while a plateau
candidate is open (its level differs from the active level and it is not yet confirmed), the monitor records the
candidate as cut by the limit, with the median and number of its samples before the limit. Each cycle with a
verdict, a sampling gap or a voltage-limited fast step gets one category:

  taper        a voltage-limited fast step and no verdict; or a plateau cut by the limit whose samples (>= 2) lie
               inside the declared band of the next declared step, with every verdict of the cycle on that step or
               later (the cut plateau shifts the abstract step index, so the deadline, tail and level verdicts of
               the later steps follow from the cut)
  insufficient a plateau cut by the limit with fewer than 2 samples or a median outside the declared band; only
               startInconclusive verdicts; or a sampling gap above 60 s and no other verdict
  deviation    any other verdict (level, start, deadline, extra step, tail), with the cause of
               declared_protocol.diagnose()

The run covers every recorded cycle of the 124 cells (as E3) and reports cycles 1-100 (Table 2 of main_v4) and the
whole life by band of cycles (Table 3), with sampling gaps counted. It also reports, for the 105 cells of the fault
study, the share of charges with a finding in the false-alarm windows of the learned detectors (R6).
Output: results/categories.json, results/CATEGORIES.md
usage: .venv/bin/python experiments/categories.py [--workers 10] [--max-cycle N]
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
import abstraction_causal as A
import declared_protocol as D

BINS = [(1, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
VERD = ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline", "noExtraStep",
        "tailBeforeCv")
LEARNED_WINDOWS = [(50, 50), (50, 60), (90, 100), (190, 200)]
POSTLIMIT = os.environ.get("POSTLIMIT", "1") == "1"   # default 1 since 2026-11-15 (paper configuration)   # external review 7: decision table
ONSET_MIN = int(os.environ.get("ONSET_MIN", "2"))     # fresh red team T7: samples needed for an observed onset
SUF = ("_dl" if D.DEADLINE_FIX else "") + ("_pl" if POSTLIMIT else "")
SUF += os.environ.get("CAT_TAG", "")   # 2026-11-16 steelman r2: threshold-sweep runs write tagged cache/outputs
MAX_CYCLE = int(sys.argv[sys.argv.index("--max-cycle") + 1]) if "--max-cycle" in sys.argv else 10 ** 9


class CatMonitor(D.ProtocolMonitor):
    """ProtocolMonitor plus the record of plateau candidates cut by the voltage limit."""

    def __init__(self, n):
        super().__init__(n)
        self.cuts, self._cut = [], set()

    def update(self, t, V, I, T, Qc=None):
        if (self.phase == "charge" and V >= A.VMAX and self.cand is not None and self.level is not None
                and self.level > A.FAST_C and self.k + 1 not in self._cut):
            xs = [i for ts, _, i in self.hist if ts >= self.cand_t0]      # samples before this one
            self.cuts.append({"k": self.k + 1, "median": float(np.median(xs)) if xs else None, "n": len(xs),
                              "q": round(self.q, 2)})
            self._cut.add(self.k + 1)
        super().update(t, V, I, T, Qc)


def cell_run_n(path, levels, switches, max_cycle=None):
    """Protocol log, cut plateaus and declaration of one cell (npz at path) under the N-step declaration
    (declared_protocol.declared_n), cycles 1..max_cycle (default MAX_CYCLE). categorise() is step-generic."""
    max_cycle = MAX_CYCLE if max_cycle is None else max_cycle
    z = np.load(path)
    keys = D.signal_keys(z)
    o, nos = z["offsets"], z["cycle_no"]
    dsp = D.declared_n(levels, switches)
    lines = D.head_lines(dsp)
    cuts = {}
    for j, n in enumerate(nos):
        if n < 1 or n > max_cycle:
            continue
        m = CatMonitor(int(n))
        for x in zip(*(z[key][o[j]:o[j + 1]] for key in keys)):
            m.update(*map(float, x))
        if m.signals is None:
            m._finish(60.0 * float(z["t"][o[j + 1] - 1]))
        lines += m.out
        if m.cuts:
            cuts[int(n)] = m.cuts
    return lines, cuts, dsp


def cell_run(b, c, C1, Q1, C2):
    return cell_run_n(os.path.join(ROOT, os.environ.get("PROC_DIR", "data/processed"), b, f"cell{c:03d}.npz"), [C1, C2], [Q1])


def categorise(lines, ref, dsp, cuts):
    """{cycle: (category, cause, voltage_limited, also_insufficient)} for every cycle with a verdict, a gap or a
    voltage limit. With POSTLIMIT (external review 7, 2026-11-14), the decision table is:
      1. a plateau cut by the limit with >= 2 samples in the band of the next declared step, and no violation before
         the limit: protective taper (observed onset; the later deadline, tail and level verdicts follow from the cut);
      2. any violation before the first voltage-limit event of the cycle, other than an inconclusive start:
         deviation, named by its cause (an independent deviation is never discounted by a later taper);
      3. otherwise, violations only after the limit (the declaration does not say how a step may continue under the
         limit), a cut plateau with one sample, inconclusive starts only, or a gap: insufficient evidence;
      4. otherwise, a voltage-limited fast step: protective taper.
    also_insufficient marks a deviation cycle that also carries an insufficient-evidence finding (rule 3)."""
    viol = collections.defaultdict(list)
    for p in VERD:
        for i in ref.get(p, []):
            viol[i].append(p)
    by = collections.defaultdict(lambda: {"pre": set(), "post": set(), "vsteps": set(), "vlim": [], "gap": False,
                                          "first_vlim": None})
    cyc = 0
    for i, e in enumerate(lines, start=1):
        if e[0] == "cycle":
            cyc = e[1]
            by[cyc]
            continue
        x = by[cyc]
        if e[0] == "vlim":
            x["vlim"].append(e[1])
            if x["first_vlim"] is None:
                x["first_vlim"] = i
        if e[0] == "gap":
            x["gap"] = True
        for p in viol.get(i, []):
            post = POSTLIMIT and x["first_vlim"] is not None and i > x["first_vlim"]
            x["post" if post else "pre"].add(p)
            if e[0] in ("stepstart", "steplevel", "levelconf"):
                x["vsteps"].add(e[1])
    causes = {c: k for k, cs in D.diagnose(lines, ref, dsp).items() for c in cs}
    out = {}
    for c, x in by.items():
        vl = bool(x["vlim"])
        v = x["pre"] | x["post"]
        cut = next(iter(cuts.get(c, [])), None)
        cut_ok = cut_one = False
        if cut is not None:
            k = cut["k"]
            bands = dsp["levels"].get(k, [])
            inband = cut["median"] is not None and any(lo <= 100 * cut["median"] <= hi for lo, hi in bands)
            later = all(s >= k for s in x["vsteps"])
            cut_ok = cut["n"] >= ONSET_MIN and inband and later
            cut_one = later and bool(v) and not cut_ok
        if not POSTLIMIT:
            if cut_ok:
                out[c] = ("taper", "plateau cut by the voltage limit", True, False); continue
            if cut_one:
                out[c] = ("insufficient", "plateau cut by the voltage limit before confirmation", True, False); continue
            if v:
                out[c] = (("insufficient", "start inconclusive", vl, False) if v == {"startInconclusive"}
                          else ("deviation", causes.get(c, "other"), vl, False))
            elif x["gap"]:
                out[c] = ("insufficient", "sampling gap above 60 s", vl, False)
            elif vl:
                out[c] = ("taper", "voltage-limited fast step", True, False)
            continue
        pre_dev = x["pre"] - {"startInconclusive"}
        if cut_ok and not pre_dev:
            out[c] = ("taper", "plateau cut by the voltage limit", True, False)
        elif pre_dev:
            ins = bool(x["post"]) or x["gap"] or cut_one
            out[c] = ("deviation", causes.get(c, "other"), vl, ins)
        elif cut_one:
            out[c] = ("insufficient", "plateau cut by the voltage limit before confirmation", True, False)
        elif x["post"]:
            out[c] = ("insufficient", "verdict after the voltage limit", True, False)
        elif x["pre"]:
            out[c] = ("insufficient", "start inconclusive", vl, False)
        elif x["gap"]:
            out[c] = ("insufficient", "sampling gap above 60 s", vl, False)
        elif vl:
            out[c] = ("taper", "voltage-limited fast step", True, False)
    return out, sorted(by)


def job(r):
    lines, cuts, dsp = cell_run(r["batch"], int(r["cell"]), r["C1"], r["Q1"], r["C2"])
    ref, _ = D.protocol_automaton(lines)
    cat, cycles = categorise(lines, ref, dsp, cuts)
    # consistency check against declared_protocol.py on cycles 1-100 (same logs): cycles with any verdict
    vlines = {i for p in VERD for i in ref.get(p, [])}
    vcyc = set()
    cur = 0
    for i, e in enumerate(lines, start=1):
        if e[0] == "cycle":
            cur = e[1]
        if i in vlines and cur <= 100:
            vcyc.add(cur)
    return {**r, "cycles": cycles, "cat": {int(c): list(v) for c, v in cat.items()},
            "cuts": cuts, "verdict_cycles_1_100": len(vcyc)}


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = d[["batch", "cell", "policy", "C1", "Q1", "C2"]].to_dict("records")
    import pickle
    cache = os.path.join(ROOT, f"experiments/out/categories_cache_{min(MAX_CYCLE, 99999)}{SUF}.pkl")
    if "--from-cache" in sys.argv:
        out = pickle.load(open(cache, "rb"))
    else:
        out = []
        with Pool(workers) as pool:
            for k, x in enumerate(pool.imap_unordered(job, rows)):
                out.append(x)
                print(f"{k + 1}/{len(rows)} {x['batch']} {x['cell']} cycles {len(x['cycles'])}", flush=True)
        pickle.dump(out, open(cache, "wb"))
    out.sort(key=lambda x: (x["batch"], x["cell"]))
    L = ["# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)", ""]

    # cycles 1-100: cells / cycles by category and cause
    cc = collections.defaultdict(lambda: [set(), 0])
    for x in out:
        for c, (cat, cause, vl, *_) in x["cat"].items():
            if int(c) <= 100:
                cc[(cat, cause)][0].add((x["batch"], x["cell"]))
                cc[(cat, cause)][1] += 1
    T1 = pd.DataFrame([{"category": k[0], "cause": k[1], "cells": len(v[0]), "cycles": v[1]}
                       for k, v in sorted(cc.items())])
    L += ["## Cycles 1-100", "", T1.to_markdown(index=False), "",
          f"cycles with a verdict, cycles 1-100 (all cells): {sum(x['verdict_cycles_1_100'] for x in out)}", ""]
    cut_cells = [(x["batch"], x["cell"], x["policy"], sum(1 for c in x["cuts"] if int(c) <= 100)) for x in out
                 if any(int(c) <= 100 for c in x["cuts"])]
    L += [f"cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): {cut_cells}", ""]

    # whole life: exclude the four 4.36C cells (deviation found in cycles 1-100, level outside band)
    excl = {(x["batch"], x["cell"]) for x in out
            if sum(1 for c, v in x["cat"].items() if int(c) <= 100 and v[0] == "deviation"
                   and v[1].startswith("level outside")) >= 50}
    T2 = []
    for lo, hi in BINS:
        n = dev = ins = vlim = dev_vl = ins_vl = 0
        cells = 0
        for x in out:
            if (x["batch"], x["cell"]) in excl:
                continue
            cs = [c for c in x["cycles"] if lo <= c <= hi]
            if not cs:
                continue
            cells += 1
            n += len(cs)
            for c in cs:
                v = x["cat"].get(str(c)) or x["cat"].get(c)
                if v is None:
                    continue
                vlim += v[2]
                dev += v[0] == "deviation"; ins += v[0] == "insufficient"
                dev_vl += v[0] == "deviation" and v[2]; ins_vl += v[0] == "insufficient" and v[2]
        if n == 0:
            continue
        T2.append({"cycles": f"{lo}-{hi if hi < 99999 else 'end'}", "cells": cells, "charges": n,
                   "vlim_pct": round(100 * vlim / n, 2), "deviation_pct": round(100 * dev / n, 2),
                   "insufficient_pct": round(100 * ins / n, 2),
                   "finding_pct": round(100 * (dev + ins) / n, 2),
                   "finding_pct_in_vlim": round(100 * (dev_vl + ins_vl) / vlim, 2) if vlim else None,
                   "finding_pct_not_vlim": round(100 * (dev + ins - dev_vl - ins_vl) / (n - vlim), 2) if n > vlim else None})
    T2 = pd.DataFrame(T2)
    L += ["## Whole life, cells other than " + str(sorted(excl)), "",
          "finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step", "",
          T2.to_markdown(index=False), ""]
    after = [(x, c, v) for x in out if (x["batch"], x["cell"]) not in excl for c, v in x["cat"].items() if int(c) > 100]
    nvl = sum(1 for x in out if (x["batch"], x["cell"]) not in excl for c in x["cycles"] if c > 100
              and (x["cat"].get(c) or [0, 0, False])[2])
    nall = sum(1 for x in out if (x["batch"], x["cell"]) not in excl for c in x["cycles"] if c > 100)
    fvl = sum(1 for x, c, v in after if v[0] != "taper" and v[2])
    fnv = sum(1 for x, c, v in after if v[0] != "taper" and not v[2])
    if nall > nvl > 0:
      L += [f"cycles > 100: voltage-limited charges {nvl}, with a finding {fvl} ({100 * fvl / nvl:.2f} %); "
          f"other charges {nall - nvl}, with a finding {fnv} ({100 * fnv / (nall - nvl):.2f} %)", ""]
    causes_after = collections.Counter((v[0], v[1]) for x, c, v in after if v[0] != "taper")
    L += ["causes after cycle 100: " + str(causes_after.most_common()), ""]

    # R6: the 105 cells of the fault study, finding rate in the learned detectors' windows
    fc = {(x["batch"], x["cell"]) for x in out if abs(x["C1"] - x["C2"]) > 1e-9 and D.observable(x["C1"], x["C2"])
          and x["C1"] > 1.05}
    W = []
    for lo, hi in LEARNED_WINDOWS:
        n = f = v = 0
        for x in out:
            if (x["batch"], x["cell"]) not in fc:
                continue
            for c in x["cycles"]:
                if lo <= c <= hi:
                    n += 1
                    cat = x["cat"].get(c)
                    f += bool(cat) and cat[0] != "taper"
                    v += bool(cat) and cat[0] == "deviation"
        W.append({"cycles": f"{lo}-{hi}", "cells": len(fc), "charges": n, "finding_pct": round(100 * f / n, 2) if n else None,
                  "deviation_pct": round(100 * v / n, 2) if n else None})
    W = pd.DataFrame(W)
    both = sum(1 for x in out for c, v in x["cat"].items() if v[0] == "deviation" and len(v) > 3 and v[3])
    L += [f"deviation cycles that also carry an insufficient-evidence finding (all cycles, all cells): {both}", ""]
    L += ["## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)", "",
          W.to_markdown(index=False), ""]
    res = {"excluded_whole_life": sorted(map(list, excl)), "cycles_1_100": T1.to_dict("records"),
           "whole_life": T2.to_dict("records"), "learned_windows": W.to_dict("records"),
           "cut_cells_1_100": cut_cells, "per_cell": out}
    json.dump(res, open(os.path.join(ROOT, f"results/categories{SUF}.json"), "w"), default=str)
    open(os.path.join(ROOT, f"results/CATEGORIES{SUF}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
