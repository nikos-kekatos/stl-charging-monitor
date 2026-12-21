"""Declared-protocol monitor on the Attia et al. 2020 batch (2019-01-24): four-step CC policies (2026-11-16).

Declaration (declared_protocol.declared_n): fast steps CC1..CC4, each 20 % of the nominal 1.1 Ah, switch points at
20 / 40 / 60 % throughput, then 1C from 80 % to 3.6 V and CV. Equal adjacent levels (e.g. 5.2-5.2) are merged into
one declared step; distinct levels whose switch is not observable (e.g. 4.4 -> 4.36) are handled with alternatives,
as for the two-step Severson cells. Abstraction, bands, deadline and decision table are those of the paper
configuration (declared_protocol.py, categories.py; flags from the environment as there).

  (a) categories: every cycle 1..cycle_life of every cell, protocol monitor + decision table (categories.categorise),
      per-cell cache in experiments/out/attia_categories{TAG}/ -> results/ATTIA_CATEGORIES{TAG}.md / .json
  (b) faults at cycles 50 and 300 (when the cell lives that long): F1a/F1b (level x0.92 / x1.08) on fast steps 1 and
      2, F2a/F2b (switch 5 % early / late) at switches S1 (20 %) and S2 (40 %), F3 (step skipped: the previous level
      held over it) for steps 2 and 3 (fault_injection.inject_n). A PROTO finding is credited only when its
      (obligation, step) pair is absent from the unedited charge; the throughput-aware per-sample checker QSTATIC
      (e1_qstatic.run_qstatic_n) is credited only when the unedited charge raises no QSTATIC alarm; STATIC likewise.
      -> results/ATTIA_FAULTS{TAG}.md / .json

Inputs: ATTIA_DIR (default data/processed_attia) with cellNNN.npz (format of data/processed/<batch>/cellNNN.npz;
also searched one directory deeper), ATTIA_FEATURES (default $ATTIA_DIR/attia_features.csv; columns cell, policy,
CC1..CC4, cycle_life, flag(s); optional S1..S3 switch points, end_fast, exclude: cells with exclude = True are
skipped unless --include-excluded). ATTIA_TAG suffixes outputs and cache (e.g. _synthetic).
Q_SRC=int|qc selects the throughput source of the monitor, the QSTATIC checker and the fault placement: int (default)
= current integrated from the charge start (the paper's observation model); qc = the cycler counter Qc of the npz
(Ah; q = 100 (Qc - Qc at the first charging sample) / 1.1). Outputs and cache carry the suffix _qc; run both and
compare results/ATTIA_*.md with results/ATTIA_*_qc.md.

usage: .venv/bin/python experiments/attia_monitor.py [--workers 4] [--only categories|faults] [--cells 0,1]
       .venv/bin/python experiments/attia_monitor.py --make-synthetic DIR [--cycles 320]   (toy four-step data)
Whole-batch runs go through the gate:
       ../../tools/heavy_gate.sh run attia_monitor -- .venv/bin/python experiments/attia_monitor.py --workers 4
"""
import collections
import glob
import hashlib
import json
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import abstraction_causal as A
import categories as C
import declared_protocol as D
import e1_qstatic as Q
import fault_injection as FI

ATTIA_DIR = os.environ.get("ATTIA_DIR", os.path.join(ROOT, "data/processed_attia"))
FEATURES = os.environ.get("ATTIA_FEATURES", os.path.join(ATTIA_DIR, "attia_features.csv"))
TAG = os.environ.get("ATTIA_TAG", "") + ("_qc" if D.Q_SRC == "qc" else "")
SWITCHES = [float(x) for x in os.environ.get("ATTIA_SWITCHES", "20,40,60").split(",")]
CACHE = os.path.join(ROOT, f"experiments/out/{os.environ.get('ATTIA_NAME', 'ATTIA').lower()}_categories{TAG}")
BANDS = [(1, 100), (101, 200), (201, 400), (401, 700), (701, 10 ** 6)]
FAULT_CYCLES = (50, 300)
# HUST (2026-11-16): dataset name for titles and output files, cycle bands, fault cycles and fault set from the env.
# ATTIA_FAULT_CYCLES may hold "lifeP" = cycle round(P/100 * cycle_life) of each cell (e.g. 50,300,life80).
NAME = os.environ.get("ATTIA_NAME", "ATTIA")
TITLE = os.environ.get("ATTIA_TITLE", "the Attia et al. 2020 batch")
if os.environ.get("ATTIA_BANDS"):
    BANDS = [tuple(int(v) if v != "end" else 10 ** 6 for v in b.split("-")) for b in os.environ["ATTIA_BANDS"].split(",")]
if os.environ.get("ATTIA_FAULT_CYCLES"):
    FAULT_CYCLES = tuple(x if x.startswith("life") else int(x) for x in os.environ["ATTIA_FAULT_CYCLES"].split(","))
FAULT_SET = [("F1a", 1), ("F1b", 1), ("F1a", 2), ("F1b", 2), ("F2a", 1), ("F2b", 1), ("F2a", 2), ("F2b", 2),
             ("F3", 2), ("F3", 3)]
if os.environ.get("ATTIA_FAULT_SET"):
    FAULT_SET = [(a, int(b)) for a, b in (x.split("@") for x in os.environ["ATTIA_FAULT_SET"].split(","))]
EXPECTED = {"F1a": FI.EXPECTED["F1a"], "F1b": FI.EXPECTED["F1b"], "F2a": FI.EXPECTED["F2a"],
            "F2b": FI.EXPECTED["F2b"], "F3": FI.EXPECTED["F3"]}
FLAG_ENV = ("END_FAST", "FAULT_TAIL", "VMAX_CV", "Q_SRC", "VLIM_MIN", "LIMIT_TRIG", "DV_TRIG", "PAUSE_TRIG", "DEADLINE_FIX", "DEADLINE_2D", "POSTLIMIT", "LEVEL_RES",
            "ONSET_MIN", "EPS_Q", "BAND_TOL", "LEVEL_TOL", "CONFIRM_S", "DELTA_MAX")


def shown(p):
    r = os.path.relpath(p, ROOT)
    return p if r.startswith("..") else r


def config_key():
    return {k: os.environ.get(k) for k in FLAG_ENV if os.environ.get(k) is not None}


def code_hash():
    """Hash of the monitor sources, part of the cache key (a code change invalidates the cache)."""
    h = hashlib.sha1()
    for m in (A, D, C):
        h.update(open(m.__file__, "rb").read())
    return h.hexdigest()[:10]


def levels_of(r):
    if all(f"CC{i}" in r and pd.notna(r[f"CC{i}"]) for i in range(1, 5)):
        return [float(r[f"CC{i}"]) for i in range(1, 5)]
    if "CC1" in r and pd.notna(r["CC1"]):                # fewer fast steps (HUST: CC1 only)
        out = []
        for i in range(1, 5):
            if f"CC{i}" not in r or pd.isna(r[f"CC{i}"]):
                break
            out.append(float(r[f"CC{i}"]))
        return out
    return [float(x) for x in str(r["policy"]).replace("C", "").split("-")]


def switches_of(r):
    """Switch points (per cent throughput): columns S1..S3 of the features file when present, else ATTIA_SWITCHES.
    The end of the fast steps (column end_fast) must equal declared_protocol.END_FAST (env END_FAST)."""
    if "end_fast" in r and pd.notna(r["end_fast"]) and abs(float(r["end_fast"]) - D.END_FAST) > 1e-9:
        raise ValueError(f"cell {r['cell']}: end of the fast steps {r['end_fast']} != {D.END_FAST} (set END_FAST)")
    n = len(levels_of(r))
    if n < 4:
        S = [float(r[f"S{i}"]) for i in range(1, n) if f"S{i}" in r and pd.notna(r[f"S{i}"])]
        if len(S) != n - 1:
            raise ValueError(f"cell {r['cell']}: {n} fast steps need S1..S{n - 1}")
        return S
    if all(f"S{i}" in r and pd.notna(r[f"S{i}"]) for i in range(1, 4)):
        if "end_fast" in r and pd.notna(r["end_fast"]) and abs(float(r["end_fast"]) - D.END_FAST) > 1e-9:
            raise ValueError(f"cell {r['cell']}: end of the fast steps {r['end_fast']} != {D.END_FAST}")
        return [float(r[f"S{i}"]) for i in range(1, 4)]
    return list(SWITCHES)


def flags_of(r):
    v = r.get("flags", r.get("flag"))
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else v


def npz_path(cell, batch=None):
    """ATTIA_DIR/<batch>/cellNNN.npz when the features file has a batch column, else ATTIA_DIR/cellNNN.npz, else
    one directory deeper (the first match in sorted order)."""
    names = [f"cell{int(cell):03d}.npz"] if str(cell).isdigit() else []
    names.append(f"{cell}.npz")
    for nm in names:
        first = [os.path.join(ATTIA_DIR, str(batch), nm)] if batch is not None and pd.notna(batch) else []
        for p in first + [os.path.join(ATTIA_DIR, nm)] + sorted(glob.glob(os.path.join(ATTIA_DIR, "*", nm))):
            if os.path.exists(p):
                return p
    raise FileNotFoundError(f"no npz for cell {cell} under {ATTIA_DIR}")


def life(r):
    v = r.get("cycle_life")
    return int(v) if v is not None and pd.notna(v) else 10 ** 6


# ---------------------------------------------------------------- (a) categories over the whole life
def cat_job(r):
    L, n, sw = levels_of(r), life(r), switches_of(r)
    path = npz_path(r["cell"], r.get("batch"))
    key = hashlib.sha1(json.dumps([L, sw, n, config_key(), code_hash(), os.path.getmtime(path)]).encode()).hexdigest()[:10]
    cache = os.path.join(CACHE, f"cell{r['cell']}_{key}.pkl")
    if os.path.exists(cache):
        return pickle.load(open(cache, "rb"))
    lines, cuts, dsp = C.cell_run_n(path, L, sw, max_cycle=n)
    ref, vl = D.protocol_automaton(lines)
    cat, cycles = C.categorise(lines, ref, dsp, cuts)
    out = {"cell": r["cell"], "policy": r["policy"], "levels": L, "plan": dsp["plan"], "observable": dsp["observable"],
           "flags": flags_of(r), "switches": sw, "cycle_life": n, "cycles": cycles, "cat": {int(c): list(v) for c, v in cat.items()},
           "cuts": cuts, "vlim_kinds": collections.Counter(x["kind"] for x in D.classify_vlim(lines, vl, dsp))}
    tmp = cache + ".tmp"
    pickle.dump(out, open(tmp, "wb"))
    os.replace(tmp, cache)
    return out


def band_table(out, excl=frozenset()):
    rows = []
    for lo, hi in BANDS:
        n = dev = ins = vlim = dev_vl = ins_vl = cells = 0
        for x in out:
            if x["cell"] in excl:
                continue
            cs = [c for c in x["cycles"] if lo <= c <= hi]
            if not cs:
                continue
            cells += 1
            n += len(cs)
            for c in cs:
                v = x["cat"].get(c)
                if v is None:
                    continue
                vlim += v[2]
                dev += v[0] == "deviation"; ins += v[0] == "insufficient"
                dev_vl += v[0] == "deviation" and v[2]; ins_vl += v[0] == "insufficient" and v[2]
        if n == 0:
            continue
        rows.append({"cycles": f"{lo}-{hi if hi < 10 ** 6 else 'end'}", "cells": cells, "charges": n,
                     "vlim_pct": round(100 * vlim / n, 2), "deviation_pct": round(100 * dev / n, 2),
                     "insufficient_pct": round(100 * ins / n, 2), "finding_pct": round(100 * (dev + ins) / n, 2),
                     "finding_pct_in_vlim": round(100 * (dev_vl + ins_vl) / vlim, 2) if vlim else None,
                     "finding_pct_not_vlim": round(100 * (dev + ins - dev_vl - ins_vl) / (n - vlim), 2) if n > vlim else None})
    return pd.DataFrame(rows)


def report_categories(out):
    out = sorted(out, key=lambda x: (int(x["cell"]) if str(x["cell"]).isdigit() else 10 ** 9, str(x["cell"])))
    L = [f"# Declared-protocol categories on {TITLE} (experiments/attia_monitor.py)", "",
         f"data: {shown(ATTIA_DIR)}; features: {shown(FEATURES)}; cells {len(out)}; "
         f"switch points {sorted({tuple(x['switches']) for x in out})} %, 1C tail from {D.END_FAST:g} %; flags (non-default env): {config_key() or 'paper configuration'}",
         "", "Cycles 1..cycle_life of each cell. finding = deviation or insufficient evidence (gaps included); "
         "vlim = charge with a voltage-limited fast step.", ""]
    merged = [x for x in out if len(x["plan"]["levels"]) < len(x["levels"])]
    unobs = [x for x in out if not x["observable"]]
    L += [f"cells with equal adjacent levels (merged into one declared step): {len(merged)} "
          f"{sorted(x['policy'] for x in merged)}",
          f"cells with an unobservable switch (alternatives): {len(unobs)} {sorted(x['policy'] for x in unobs)}", ""]
    cc = collections.defaultdict(lambda: [set(), 0])
    for x in out:
        for c, (cat, cause, *_) in x["cat"].items():
            if c <= 100:
                cc[(cat, cause)][0].add(x["cell"]); cc[(cat, cause)][1] += 1
    T1 = pd.DataFrame([{"category": k[0], "cause": k[1], "cells": len(v[0]), "cycles": v[1]} for k, v in sorted(cc.items())])
    L += ["## Cycles 1-100", "", T1.to_markdown(index=False) if len(T1) else "(no finding, no voltage limit)", ""]
    T2 = band_table(out)
    L += ["## Whole life, all cells", "", T2.to_markdown(index=False), ""]
    excl = {x["cell"] for x in out if sum(1 for c, v in x["cat"].items() if c <= 100 and v[0] == "deviation") >= 50}
    if excl:
        L += [f"## Whole life, cells other than {sorted(excl)} (deviation in >= 50 of cycles 1-100)", "",
              band_table(out, excl).to_markdown(index=False), ""]
    cb = collections.defaultdict(lambda: collections.Counter())
    for x in out:
        for c, v in x["cat"].items():
            if v[0] == "taper":
                continue
            b = next(f"{lo}-{hi if hi < 10 ** 6 else 'end'}" for lo, hi in BANDS if lo <= c <= hi)
            cb[(v[0], v[1])][b] += 1
    T3 = pd.DataFrame([{"category": k[0], "cause": k[1], **{f"{lo}-{hi if hi < 10 ** 6 else 'end'}": cb[k].get(
        f"{lo}-{hi if hi < 10 ** 6 else 'end'}", 0) for lo, hi in BANDS}, "total": sum(cb[k].values())}
        for k in sorted(cb)])
    L += ["## Causes of findings by cycle band (charges)", "", T3.to_markdown(index=False) if len(T3) else "(none)", ""]
    pc = []
    for x in out:
        n = sum(1 for c in x["cycles"] if c >= 1)              # cycle 0 holds the declaration lines only
        cv = [v for c, v in x["cat"].items() if c >= 1]
        cats = collections.Counter(v[0] for v in cv)
        causes = collections.Counter(v[1] for v in cv if v[0] != "taper")
        pc.append({"cell": x["cell"], "policy": x["policy"], "flags": x["flags"], "charges": n,
                   "vlim_pct": round(100 * sum(v[2] for v in cv) / n, 1) if n else None,
                   "deviation": cats.get("deviation", 0), "insufficient": cats.get("insufficient", 0),
                   "cut_cycles": len(x["cuts"]), "top_cause": causes.most_common(1)[0][0] if causes else ""})
    L += ["## Per cell", "", pd.DataFrame(pc).to_markdown(index=False), ""]
    res = {"cells": len(out), "switches": SWITCHES, "config": config_key(), "cycles_1_100": T1.to_dict("records"),
           "whole_life": T2.to_dict("records"), "excluded_high_deviation": sorted(map(str, excl)),
           "causes_by_band": T3.to_dict("records"), "per_cell": pc}
    json.dump(res, open(os.path.join(ROOT, f"results/{NAME.lower()}_categories{TAG}.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, f"results/{NAME}_CATEGORIES{TAG}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- (b) fault study
def fault_job(r):
    Lv, life_n, SW = levels_of(r), life(r), switches_of(r)
    z = np.load(npz_path(r["cell"], r.get("batch")))
    o, nos = z["offsets"], list(z["cycle_no"])
    plan_L, plan_S = D.merge_equal(Lv, SW)
    rows = []
    for n in FAULT_CYCLES:
        at = n
        if isinstance(n, str):
            n = int(round(float(n[4:]) / 100.0 * life_n))
        if n > life_n or n not in nos:
            continue
        j = nos.index(n)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        qc = z["Qc"][o[j]:o[j + 1]].astype(float)[w] if D.Q_SRC == "qc" else None
        qpos = None
        if qc is not None:
            on = np.flatnonzero(raw[2] > 0.05)
            qpos = 100.0 * (qc - qc[on[0]]) / D.NOM_AH
        bh, bvl = FI.run_proto_n(Lv, SW, *raw, cycle=n, Qc=qc)
        bkeys = {(h["obligation"], h["step"]) for h in bh}
        bq = Q.run_qstatic_n(Lv, SW, *raw, Qc=qc)
        bs = FI.run_static_n(plan_L, *raw)
        rows.append({"cell": r["cell"], "policy": r["policy"], "cycle": n, "at": at, "fault": "none", "k": None,
                     "PROTO": bool(bh), "PROTO_obligations": sorted({h["obligation"] for h in bh}), "vlim": bool(bvl),
                     "QSTATIC": bq is not None, "STATIC": bs is not None})
        for f, k in FAULT_SET:
            try:
                ed, t0 = FI.inject_n(f, Lv, SW, *raw, k=k, q=qpos)
            except (IndexError, KeyError, ValueError):
                rows.append({"cell": r["cell"], "policy": r["policy"], "cycle": n, "at": at, "fault": f"{f}@{k}", "k": k,
                             "applicable": False})
                continue
            qe = None if qc is None else FI.qc_after_edit(ed[0], raw[2], ed[2], qc)
            hits, _ = FI.run_proto_n(Lv, SW, *ed, cycle=n, Qc=qe)
            new = [h for h in hits if (h["obligation"], h["step"]) not in bkeys]
            ob = sorted({h["obligation"] for h in new})
            a = Q.run_qstatic_n(Lv, SW, *ed, Qc=qe)
            s = FI.run_static_n(plan_L, *ed)
            rows.append({"cell": r["cell"], "policy": r["policy"], "cycle": n, "at": at, "fault": f"{f}@{k}", "k": k,
                         "applicable": True, "onset": t0, "base_vlim": bool(bvl),
                         "PROTO": bool(new), "PROTO_delay": new[0]["t"] - t0 if new else None,
                         "PROTO_obligations": ob, "PROTO_steps": sorted({h["step"] for h in new if h["step"] is not None}),
                         "PROTO_expected": bool(set(ob) & EXPECTED[f]),
                         "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in new),
                         "QSTATIC": a is not None and bq is None, "QSTATIC_delay": a - t0 if a is not None and bq is None else None,
                         "STATIC": s is not None and bs is None})
    return rows


def report_faults(rows):
    R = pd.DataFrame(rows)
    L = [f"# Fault study on {TITLE} (experiments/attia_monitor.py)", "",
         f"data: {shown(ATTIA_DIR)}; cycles {FAULT_CYCLES} (when the cell lives that long); "
         f"switch points per cell from S1..S3 (default {SWITCHES}) %; flags (non-default env): {config_key() or 'paper configuration'}", "",
         "Faults (fault_injection.inject_n): F1a/F1b@k level of fast step k x0.92 / x1.08; F2a/F2b@k switch k "
         "(step k -> k+1) 5 % early / late; F3@k fast step k skipped (step k-1 level held). Equal adjacent levels are "
         "merged first, so a step index refers to the merged plan; a fault with no plateau samples is not applicable.",
         "PROTO is credited with new (obligation, step) pairs only; QSTATIC and STATIC only when the unedited charge "
         "raises no alarm of the same checker.", ""]
    if not len(R):
        L += ["(no charge at the fault cycles)"]
    else:
        B = R[R.fault == "none"]
        fa = B.groupby("at").agg(charges=("cell", "size"), PROTO=("PROTO", "mean"), QSTATIC=("QSTATIC", "mean"),
                                    STATIC=("STATIC", "mean"), vlim=("vlim", "mean")).round(3)
        L += ["## Unedited charges (share with an alarm; vlim = voltage-limited fast step)", "", fa.to_markdown(), ""]
        F = R[(R.fault != "none") & (R.applicable == True)].copy()  # noqa: E712
        F["PROTO"] = F.PROTO.astype(bool)
        na = R[(R.fault != "none") & (R.applicable == False)].groupby(["at", "fault"]).size()  # noqa: E712
        if len(F):
            t = F.groupby(["at", "fault"]).agg(n=("cell", "size"), PROTO=("PROTO", "mean"),
                                                  PROTO_expected=("PROTO_expected", "mean"),
                                                  PROTO_conclusive=("PROTO_conclusive", "mean"),
                                                  PROTO_delay_med_s=("PROTO_delay", "median"),
                                                  PROTO_delay_max_s=("PROTO_delay", "max"),
                                                  QSTATIC=("QSTATIC", "mean"), QSTATIC_delay_med_s=("QSTATIC_delay", "median"),
                                                  STATIC=("STATIC", "mean")).round(3)
            L += ["## Detection (share of applicable runs)", "", t.to_markdown(), ""]
            first = F[F.PROTO].groupby("fault").PROTO_obligations.agg(
                lambda x: collections.Counter(o for ob in x for o in ob).most_common()).to_dict()
            L += ["New obligations by fault (all cycles): " + json.dumps(first), ""]
            miss = F[~F.PROTO][["cell", "policy", "cycle", "fault", "base_vlim", "QSTATIC"]]
            L += ["## Runs without a new PROTO finding", "", miss.to_markdown(index=False) if len(miss) else "(none)", ""]
        if len(na):
            L += ["Not applicable (no plateau samples for the edit): " + str(na.to_dict()), ""]
    json.dump({"switches": SWITCHES, "cycles": FAULT_CYCLES, "config": config_key(), "runs": rows},
              open(os.path.join(ROOT, f"results/{NAME.lower()}_faults{TAG}.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, f"results/{NAME}_FAULTS{TAG}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


# ---------------------------------------------------------------- toy data
def synth_charge(levels, cycle, R0=0.012, rng=None, scale=None):
    """Toy four-step charge (t in min, V, I in C, T): CC steps at the declared levels to the switch points, a ramp
    sample at each switch, the 1C tail from 80 % to 3.6 V, CV down to 0.05C, a short discharge. Open-circuit voltage
    3.2 + 0.4 q/100 V, ohmic resistance growing with the cycle, voltage clamped at 3.6 V (the current then tapers).
    scale = (k, s) multiplies the level of fast step k by s (a real deviation in the toy data)."""
    rng = rng or np.random.default_rng(cycle)
    R = R0 * (1.0 + cycle / 250.0)
    tgt = list(levels)
    if scale:
        tgt[scale[0] - 1] *= scale[1]
    bounds = SWITCHES + [80.0]
    t, V, I, T, Qc = [0.0], [3.2], [0.0], [30.0], [0.0]
    q, ts, k, phase, prevI = 0.0, 0.0, 0, "cc", 0.0
    while True:
        dt = 5.0 + rng.uniform(-0.05, 0.05)
        ocv = 3.2 + 0.4 * q / 100.0
        if phase == "cc":
            while k < len(tgt) and q >= bounds[k]:
                k += 1
            want = tgt[k] if k < len(tgt) else 1.0
            if k >= len(tgt):
                phase = "tail"
            i = want * (1 + rng.normal(0, 0.002))
            if abs(want - prevI) > 0.2 and prevI > 0:
                i = 0.5 * (want + prevI)                         # one ramp sample at the switch
                dt = 1.0
            v = ocv + R * i
            if v >= 3.6:
                i, v = max((3.6 - ocv) / R, 0.06), 3.6
        elif phase == "tail":
            i, v = 1.0 * (1 + rng.normal(0, 0.002)), ocv + R * 1.0
            if v >= 3.6:
                phase, i, v = "cv", (3.6 - ocv) / R, 3.6
        else:
            i, v = max(prevI * 0.93, 0.0), 3.6
            if i < 0.045:
                break
        ts += dt
        q += 100.0 * i * dt / 3600.0
        t.append(ts / 60.0); V.append(min(v, 3.6)); I.append(i); T.append(30.0 + 3.0 * i / 6.0); Qc.append(q * 1.1 / 100.0)
        prevI = i
    for _ in range(3):
        ts += 5.0
        t.append(ts / 60.0); V.append(3.3); I.append(-4.0); T.append(31.0); Qc.append(Qc[-1])
    return [np.asarray(x, dtype=np.float32) for x in (t, V, I, T, Qc)]


def make_synthetic(out_dir, cycles):
    os.makedirs(out_dir, exist_ok=True)
    pols = [[3.6, 6.0, 5.6, 4.755], [5.2, 5.2, 5.2, 4.16], [6.0, 5.6, 4.4, 4.36], [8.0, 4.4, 4.0, 3.6]]
    feats = []
    for c, Lv in enumerate(pols):
        ch, offs, nos = {k: [] for k in ("t", "V", "I", "T", "Qc")}, [0], []
        for n in range(1, cycles + 1):
            sc = (2, 0.9) if c == 0 and 150 <= n < 155 else None     # five cycles with a real level deviation
            x = synth_charge(Lv, n, scale=sc)
            for key, arr in zip(("t", "V", "I", "T", "Qc"), x):
                ch[key].append(arr)
            offs.append(offs[-1] + len(x[0])); nos.append(n)
        np.savez(os.path.join(out_dir, f"cell{c:03d}.npz"), **{k: np.concatenate(v) for k, v in ch.items()},
                 offsets=np.asarray(offs, dtype=np.int64), cycle_no=np.asarray(nos, dtype=np.int32))
        feats.append({"cell": c, "policy": "-".join(f"{v:g}" for v in Lv), **{f"CC{i + 1}": v for i, v in enumerate(Lv)},
                      "cycle_life": cycles, "flags": "synthetic"})
    pd.DataFrame(feats).to_csv(os.path.join(out_dir, "attia_features.csv"), index=False)
    print("wrote", out_dir, len(pols), "cells x", cycles, "cycles")


def main():
    if "--make-synthetic" in sys.argv:
        cyc = int(sys.argv[sys.argv.index("--cycles") + 1]) if "--cycles" in sys.argv else 320
        make_synthetic(sys.argv[sys.argv.index("--make-synthetic") + 1], cyc)
        return
    workers = min(4, int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4)
    only = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else None
    d = pd.read_csv(FEATURES)
    if "exclude" in d and "--include-excluded" not in sys.argv:
        d = d[~d.exclude.astype(str).str.lower().isin(["true", "1"])]
    if "--cells" in sys.argv:
        keep = sys.argv[sys.argv.index("--cells") + 1].split(",")
        d = d[d.cell.astype(str).isin(keep)]
    rows = d.to_dict("records")
    os.makedirs(CACHE, exist_ok=True)
    with Pool(workers) as pool:
        if only in (None, "categories"):
            out = []
            for i, x in enumerate(pool.imap_unordered(cat_job, rows)):
                out.append(x)
                print(f"categories {i + 1}/{len(rows)} cell {x['cell']} cycles {len(x['cycles'])}", flush=True)
            report_categories(out)
        if only in (None, "faults"):
            fr = []
            for i, x in enumerate(pool.imap_unordered(fault_job, rows)):
                fr += x
                print(f"faults {i + 1}/{len(rows)}", flush=True)
            report_faults(fr)


if __name__ == "__main__":
    main()
