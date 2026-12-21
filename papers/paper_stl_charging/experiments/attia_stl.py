"""Attia et al. 2020 batch9 (2019-01-24): the N-step STL monitor (stl_monitor.monitor_charge_n) over the whole life
and an injected-fault study (2026-11-16).

Declared policy of a cell: levels CC1-CC4 (C-rate) at switch points 20/40/60 % of 1.1 Ah, fast phase to 80 %, then
1C to 3.6 V and CV (END_FAST = 80 as for Severson). Adjacent levels that are equal or whose switch is not observable
(declared_protocol.observable) are merged into one declared step (stl_monitor.declared, merge="observable"); the
merge is logged per cell in the outputs. Constants: PLAN.md "Constants frozen" (Severson development split,
unchanged).

S1 (default): every charge up to the cell's cycle_life, variants none/hold/adv, as experiments/s1_whole_life.py
  -> $ATTIA_RESULTS/attia_s1_cycles.csv.gz and ATTIA_S1.md (layout of results/S1_WHOLE_LIFE.md: by cycle band,
  viol/inc/vac/sat of none/hold/adv, regions of the first adv violation after cycle 100).
--faults: S2a edits (experiments/nstep_synth.inject_n: F1a/F1b level 0.92/1.08, F2a/F2b first switch -+5 %, F3 skipped
  step, F5 90 s gap, F9 one 3.62 V sample) at cycles 50 and 300 where they exist and are within cycle_life
  -> attia_s2a_runs.csv.gz and ATTIA_S2A.md. Detection = verdict viol on the edited charge of a charge whose
  unedited verdict is not viol (STL adv only; the companion's two-step automaton and checker are not run here).
--make-synthetic DIR: write a synthetic four-step dataset (npz + attia_features.csv, flags "synthetic") built from
  recorded single-step Severson charges by nstep_synth.synth_charge, for testing before the real data exist.

Inputs: ATTIA_DIR (default ../paper_iet_cps_fastcharge/data/processed_attia) with cellNNN.npz (keys t [min], V, I, T,
offsets, cycle_no; also found one directory down) and attia_features.csv (columns cell, policy, CC1..CC4,
cycle_life, flags; ATTIA_FEATURES overrides the path; also looked up in ../paper_iet_cps_fastcharge/data/processed).
Columns S1..S3 and end_fast, if present, give the switch points (default 20/40/60, end_fast must be 80); cells with
exclude = True are skipped and listed. Samples whose time does not increase (1.4 % of the first Attia export have one
large negative t) are dropped and counted.
Throughput source Q_SRC: int (default; the paper's observation model, current integrated by charge_raw) or qc (the
cycler's charge counter, npz array Qc in Ah, stl_monitor.charge_raw_q; the integrated current runs up to ~10 % ahead
of Qc in aged Attia cycles, so on-time switches can look late under int). qc writes the same files with suffix _qc
(attia_s1_cycles_qc.csv.gz, ATTIA_S1_QC.md, ...) and, when the int run exists, a crosstab of the two adv verdicts.
Under qc the fault edits correct the counter by the charge they add or remove (Qc + integral of the edited minus the
original current; the 90 s gap drops the counter samples with the others).
Output directory ATTIA_RESULTS (default results/). WORKERS (default 4, at most 4).
usage (from papers/paper_stl_charging):
  ../../tools/heavy_gate.sh run attia_s1 -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/attia_stl.py
  ../../tools/heavy_gate.sh run attia_s2a -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/attia_stl.py --faults
  Q_SRC=qc ../../tools/heavy_gate.sh run attia_s1_qc -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/attia_stl.py
  Q_SRC=qc ../../tools/heavy_gate.sh run attia_s2a_qc -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/attia_stl.py --faults
  [Q_SRC=qc] ../paper_iet_cps_fastcharge/.venv/bin/python experiments/attia_stl.py --summary   (tables from the csv files)
"""
import glob
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nstep_synth as NS
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
ATTIA_DIR = os.environ.get("ATTIA_DIR", os.path.join(M.IET, "data/processed_attia"))
OUTD = os.environ.get("ATTIA_RESULTS", os.path.join(ROOT, "results"))
WORKERS = min(int(os.environ.get("WORKERS", "4")), 4)
SWITCHES = [20.0, 40.0, 60.0]
VARIANTS = ("none", "hold", "adv")
BANDS = [(1, 25), (26, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
CYCLES = (50, 300)
FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F5", "F9"]
Q_SRC = os.environ.get("Q_SRC", "int")
assert Q_SRC in ("int", "qc"), Q_SRC
SFX = "" if Q_SRC == "int" else "_qc"


def features():
    cands = [os.environ.get("ATTIA_FEATURES"), os.path.join(ATTIA_DIR, "attia_features.csv"),
             os.path.join(M.IET, "data/processed/attia_features.csv")]
    for p in cands:
        if p and os.path.exists(p):
            d = pd.read_csv(p)
            print("features", p, len(d), "cells", flush=True)
            return d
    raise SystemExit(f"attia_features.csv not found (tried {[c for c in cands if c]}); set ATTIA_FEATURES or "
                     "test with --make-synthetic DIR and ATTIA_DIR=DIR")


def npz_path(cell):
    names = [f"cell{int(cell):03d}.npz"] if str(cell).isdigit() else []
    names += [f"cell{cell}.npz", f"{cell}.npz"]
    for nm in names:
        for p in [os.path.join(ATTIA_DIR, nm)] + sorted(glob.glob(os.path.join(ATTIA_DIR, "*", nm))):
            if os.path.exists(p):
                return p
    raise FileNotFoundError(f"no npz for cell {cell} under {ATTIA_DIR}")


def cycles(cell, life):
    """Yields (cycle, [t, V, I, Q], dropped) with Q = the counter Qc (Q_SRC=qc) or T (unused by the monitor)."""
    z = np.load(npz_path(cell))
    o, nos = z["offsets"], z["cycle_no"]
    if Q_SRC == "qc" and "Qc" not in z.files:
        raise SystemExit(f"Q_SRC=qc but {npz_path(cell)} has no Qc array")
    A = {k: z[k] for k in "tVIT"}
    A["Q"] = z["Qc"] if Q_SRC == "qc" else z["T"]
    for j, n in enumerate(nos):
        if n < 1 or (np.isfinite(life) and n > life):
            continue
        x = [A[k][o[j]:o[j + 1]] for k in "tVIQ"]
        t = x[0]
        keep = np.concatenate([[True], t[1:] > np.maximum.accumulate(t)[:-1]]) if len(t) else np.ones(0, bool)
        yield int(n), [y[keep] for y in x], int((~keep).sum())


def switches(r):
    if all(f"S{k}" in r and pd.notna(r[f"S{k}"]) for k in (1, 2, 3)):
        sw = [float(r[f"S{k}"]) for k in (1, 2, 3)]
    else:
        sw = SWITCHES
    if "end_fast" in r and pd.notna(r["end_fast"]) and abs(float(r["end_fast"]) - M.END_FAST) > 1e-9:
        raise SystemExit(f"cell {r['cell']}: end_fast {r['end_fast']} != {M.END_FAST}")
    return sw


def monitor(t, V, I, Q, lv, sw):
    return M.monitor_charge_n(t, V, I, lv, sw, Qc=Q if Q_SRC == "qc" else None)


def policy(r):
    lv = [float(r[f"CC{k}"]) for k in range(1, 5)]
    P = M.declared(lv, switches(r))
    merged = ";".join(f"S{k}={x:g}:{why}" for k, x, why in P["merged"]) or "none"
    steps = "|".join("/".join(f"{c:g}" for c in s) for s in P["steps"])
    return lv, P, merged, steps


def job_s1(r):
    lv, P, merged, steps = policy(r)
    life = float(r["cycle_life"]) if pd.notna(r["cycle_life"]) else np.inf
    rows = []
    for n, (t, V, I, Q), dropped in cycles(r["cell"], life):
        raw = M.charge_raw(t, V, I) if Q_SRC == "int" else M.charge_raw_q(t, V, I, Q)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        rec = {"cell": r["cell"], "policy": r["policy"], "cycle": n, "steps": steps, "merged": merged,
               "q_src": Q_SRC, "dropped_t": dropped}
        for v in VARIANTS:
            M.VARIANT = v
            res = M.verdict_n(S, P)
            rec[f"{v}_verdict"] = res["verdict"]
            rec[f"{v}_clause"] = res["first"][0] if res["first"] else None
            rec[f"{v}_t"] = res["first"][1] if res["first"] else None
            rec[f"{v}_q"] = res["first"][2] if res["first"] else None
        for c, x in res["rho"].items():
            rec[f"rho_{c}"] = x
            rec[f"cl_{c}"] = res["clause"][c]
        rec["ev"] = ";".join(f"{int(e)}{int(s)}" for e, s in res["evidence"])
        rec["fast_vlim"], rec["q_vlim"], rec["advanced"] = res["fast_vlim"], res["q_vlim"], res["advanced"]
        rec["q_end"] = float(S["q"][-1])
        rows.append(rec)
    M.VARIANT = "adv"
    return rows


def run_pool(fn, jobs):
    out = []
    with Pool(WORKERS) as pool:
        for k, rows in enumerate(pool.imap_unordered(fn, jobs)):
            out += rows
            print(f"{k + 1}/{len(jobs)} {rows[0]['cell'] if rows else ''} {len(rows)}", flush=True)
    return out


def band(n):
    for a, b in BANDS:
        if a <= n <= b:
            return f"{a}-{b if b < 99999 else 'end'}"


def region(r):
    if r.adv_clause == "end":
        return "end of charge"
    if r.adv_clause != "lev":
        return r.adv_clause
    q = r.adv_q
    for x in SWITCHES:
        if abs(q - x) <= M.EPS:
            return f"lev: {x:g} % band"
    if q < 80 - M.EPS:
        k = int(np.searchsorted(SWITCHES, q, side="right")) + 1
        return f"lev: step {k} (CC{k})"
    if q <= 80 + M.EPS:
        return "lev: 80 % band"
    return "lev: 1C tail"


def summarise_s1(R):
    R = R.copy()
    R["band"] = R.cycle.map(band)
    order = [band(a) for a, _ in BANDS]
    rows = []
    for b in order:
        g = R[R.band == b]
        if not len(g):
            continue
        r = {"cycles": b, "cells": g.cell.nunique(), "charges": len(g), "fast_vlim_pct": 100 * g.fast_vlim.mean()}
        for v in VARIANTS:
            r[f"{v}_viol"] = 100 * (g[f"{v}_verdict"] == "viol").mean()
            r[f"{v}_inc"] = 100 * g[f"{v}_verdict"].isin(["inc", "inc_gap"]).mean()
            r[f"{v}_vac"] = 100 * (g[f"{v}_verdict"] == "vac").mean()
            r[f"{v}_sat"] = 100 * (g[f"{v}_verdict"] == "sat").mean()
        rows.append(r)
    T = pd.DataFrame(rows).set_index("cycles").round(2)
    old = R[R.cycle > 100]
    reg_old = old[old.adv_verdict == "viol"].apply(region, axis=1).value_counts()
    reg_all = R[R.adv_verdict == "viol"].apply(region, axis=1).value_counts()
    cellv = R.groupby(["cell", "policy", "steps", "merged"]).agg(
        charges=("cycle", "size"), last_cycle=("cycle", "max"),
        adv_viol=("adv_verdict", lambda s: round(100 * (s == "viol").mean(), 2)),
        adv_inc=("adv_verdict", lambda s: round(100 * s.isin(["inc", "inc_gap"]).mean(), 2)),
        adv_vac=("adv_verdict", lambda s: round(100 * (s == "vac").mean(), 2)),
        hold_viol=("hold_verdict", lambda s: round(100 * (s == "viol").mean(), 2)),
        none_viol=("none_verdict", lambda s: round(100 * (s == "viol").mean(), 2)),
        fast_vlim=("fast_vlim", lambda s: round(100 * s.mean(), 2))).reset_index()
    lim = R[R.fast_vlim & (R.steps.str.count(r"\|") > 0)]
    L = ["# Attia batch9: whole-life monitoring with the N-step STL monitor (experiments/attia_stl.py)", "",
         f"Throughput source Q_SRC={Q_SRC} ({'integrated current' if Q_SRC == 'int' else 'cycler counter Qc'}). "
         f"Samples dropped for non-increasing time: {int(R.dropped_t.sum())} in {int((R.dropped_t > 0).sum())} charges.",
         f"Data: {ATTIA_DIR}. {len(R)} charges of {R.cell.nunique()} cells, capped at cycle_life. Declared policy "
         "CC1-CC4 at 20/40/60 %, fast phase to 80 %; equal or unobservable adjacent levels merged (column merged). "
         "Constants frozen on the Severson development split (PLAN.md), not re-fitted.",
         "Percentages of charges. viol/inc (incl. gaps)/vac/sat per variant none/hold/adv.", "",
         T.to_markdown(), "",
         f"## Cycles > 100 ({len(old)} charges): regions of the first adv violation", "",
         (reg_old.to_frame("charges").to_markdown() if len(reg_old) else "none"), "",
         "## All cycles: regions of the first adv violation", "",
         (reg_all.to_frame("charges").to_markdown() if len(reg_all) else "none"), "",
         f"Charges with a declared switch and a fast-step limit: {len(lim)}; limit before S1 - 2 % (advanced): "
         f"{100 * lim.advanced.mean() if len(lim) else float('nan'):.1f} %", "",
         "## Per cell (%)", "", cellv.to_markdown(index=False)]
    other = os.path.join(OUTD, "attia_s1_cycles.csv.gz")
    if Q_SRC == "qc" and os.path.exists(other):
        O = pd.read_csv(other)[["cell", "cycle", "adv_verdict"]].merge(
            R[["cell", "cycle", "adv_verdict"]], on=["cell", "cycle"], suffixes=("_int", "_qc"))
        L += ["", "## adv verdict, throughput from the integrated current (rows) vs the counter Qc (columns)", "",
              pd.crosstab(O.adv_verdict_int, O.adv_verdict_qc, margins=True).to_markdown()]
    open(os.path.join(OUTD, f"ATTIA_S1{SFX.upper()}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:30]))


def job_s2a(r):
    lv, P, merged, steps = policy(r)
    life = float(r["cycle_life"]) if pd.notna(r["cycle_life"]) else np.inf
    rows = []
    sw = switches(r)
    for n, raw, _ in cycles(r["cell"], life):
        if n not in CYCLES:
            continue
        raw = [x.astype(float) for x in raw]
        on = np.flatnonzero(raw[2] > M.I_ON)
        if on.size == 0:
            continue
        neg = np.flatnonzero(raw[2][on[0]:] < -M.I_ON)
        e = on[0] + (neg[0] if neg.size else len(raw[2]) - on[0])
        raw = [x[:e] for x in raw]
        b, _ = monitor(*raw, lv, sw)
        if b is None:
            continue
        for f in FAULTS:
            try:
                (te, Ve, Ie, Qe), t0 = NS.inject_n(f, P, *raw)
            except (IndexError, ValueError):
                rows.append({"cell": r["cell"], "policy": r["policy"], "steps": steps, "merged": merged, "cycle": n,
                             "fault": f, "applied": False, "base_stl": b["verdict"]})
                continue
            t_start = 60.0 * te[np.flatnonzero(Ie > M.I_ON)[0]]
            if Q_SRC == "qc" and f != "F5":
                # the counter follows the edited current: add the charge the edit adds or removes
                tsx = 60.0 * te
                Qe = Qe + (NS.throughput(tsx, Ie) - NS.throughput(tsx, raw[2])) * 1.1 / 100.0
            s, _ = monitor(te, Ve, Ie, Qe, lv, sw)
            rows.append({"cell": r["cell"], "policy": r["policy"], "steps": steps, "merged": merged, "cycle": n,
                         "fault": f, "applied": True, "onset": t0, "base_stl": b["verdict"],
                         "stl": s["verdict"] if s else None,
                         "stl_clause": s["first"][0] if s and s["first"] else None,
                         "stl_delay": (s["first"][1] + t_start - t0) if s and s["first"] else None,
                         "stl_rho_lev": s["rho"]["lev"] if s else None, "base_rho_lev": b["rho"]["lev"],
                         "base_fast_vlim": b["fast_vlim"]})
    return rows


def summarise_s2a(R):
    R = R.copy()
    A = R[R.applied]
    A = A.assign(stl_det=(A.stl == "viol") & (A.base_stl != "viol"),
                 stl_inc=A.stl.isin(["inc", "inc_gap"]) & (A.base_stl != "viol"),
                 clean=A.base_stl != "viol")
    base = R.drop_duplicates(["cell", "cycle"]).groupby("cycle").agg(
        cells=("cell", "size"), viol=("base_stl", lambda s: (s == "viol").mean()),
        inc=("base_stl", lambda s: s.isin(["inc", "inc_gap"]).mean()),
        vac=("base_stl", lambda s: (s == "vac").mean()), sat=("base_stl", lambda s: (s == "sat").mean())).round(3)
    T = A.groupby(["cycle", "fault"]).apply(lambda g: pd.Series({
        "runs": len(g), "clean": int(g.clean.sum()), "STL": g.stl_det[g.clean].mean(), "STL_inc": g.stl_inc[g.clean].mean(),
        "rho_lev_med": g.stl_rho_lev[g.clean].median(), "delay_med_s": g.stl_delay[g.stl_det].median()})).round(3)
    na = R[~R.applied].groupby(["cycle", "fault"]).size()
    clause = A[A.stl_det].groupby("fault").stl_clause.agg(lambda s: s.value_counts().to_dict())
    L = ["# Attia batch9: injected faults on recorded charges, cycles 50 and 300 (experiments/attia_stl.py --faults)", "",
         f"Throughput source Q_SRC={Q_SRC}. Data: {ATTIA_DIR}. Edits (nstep_synth.inject_n) at the first declared step / first declared switch: F1a/F1b "
         "level x0.92/x1.08, F2a/F2b switch -5/+5 %, F3 skipped step (step 2 keeps the step-1 level), F5 90 s gap in "
         "step 2, F9 one 3.62 V sample. STL = N-step adv monitor. Detection = viol on the edited charge of a charge whose "
         "unedited verdict is not viol (column clean = such charges); STL_inc = inconclusive. Delays in s from the onset.",
         "", "## Verdicts of the unedited charges (shares)", "", base.to_markdown(), "",
         "## Faults", "", T.to_markdown(), "",
         "## Edits that do not apply (e.g. no declared switch after merging)", "",
         (na.to_frame("charges").to_markdown() if len(na) else "none"), "",
         "## First STL clause on detected runs", "",
         (clause.to_frame().to_markdown() if len(clause) else "none")]
    open(os.path.join(OUTD, f"ATTIA_S2A{SFX.upper()}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def make_synthetic(out):
    """Synthetic four-step cells from recorded single-step Severson charges (pipeline test only)."""
    os.makedirs(out, exist_ok=True)
    base = [("2017-05-12", 3, 4.0), ("2017-05-12", 5, 4.4), ("2017-05-12", 0, 3.6), ("2017-06-30", 24, 4.8),
            ("2017-05-12", 6, 4.8), ("2017-05-12", 1, 3.6)]
    pols = [[3.6, 6.0, 5.6, 4.755], [7.0, 4.8, 4.8, 3.652], [5.2, 5.2, 5.2, 4.16], [8.0, 4.4, 4.4, 3.0],
            [4.8, 5.2, 5.2, 4.9], [5.6, 5.6, 4.8, 4.8]]
    rows = []
    for cell, ((b, c, C0), lv) in enumerate(zip(base, pols)):
        T_, V_, I_, t_, offs, nos = [], [], [], [], [0], []
        life = None
        for n, (t, V, I, T) in M.cell_cycles(b, c):
            if n > 400:
                break
            t2, V2, I2, T2 = NS.synth_charge(t, V, I, T, C0, lv, SWITCHES)
            for L, x in ((t_, t2), (V_, V2), (I_, I2), (T_, T2)):
                L.append(x.astype(np.float32))
            offs.append(offs[-1] + len(t2))
            nos.append(n)
            life = n
        np.savez(os.path.join(out, f"cell{cell:03d}.npz"), t=np.concatenate(t_), V=np.concatenate(V_),
                 I=np.concatenate(I_), T=np.concatenate(T_), offsets=np.array(offs, np.int64),
                 cycle_no=np.array(nos, np.int32))
        rows.append({"cell": cell, "policy": "-".join(f"{x:g}" for x in lv), "CC1": lv[0], "CC2": lv[1], "CC3": lv[2],
                     "CC4": lv[3], "cycle_life": life, "flags": f"synthetic from {b}/{c} at {C0}C"})
        print("synthetic cell", cell, rows[-1]["policy"], "cycles", len(nos), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(out, "attia_features.csv"), index=False)


def main():
    if "--make-synthetic" in sys.argv:
        make_synthetic(sys.argv[sys.argv.index("--make-synthetic") + 1])
        return
    os.makedirs(OUTD, exist_ok=True)
    s1p, s2p = os.path.join(OUTD, f"attia_s1_cycles{SFX}.csv.gz"), os.path.join(OUTD, f"attia_s2a_runs{SFX}.csv.gz")
    if "--summary" in sys.argv:
        if os.path.exists(s1p):
            summarise_s1(pd.read_csv(s1p))
        if os.path.exists(s2p):
            summarise_s2a(pd.read_csv(s2p))
        return
    d = features()
    if "exclude" in d.columns:
        ex = d[d.exclude.astype(str).str.lower() == "true"]
        if len(ex):
            print("excluded cells (exclude = True):", list(ex.cell), flush=True)
        d = d[d.exclude.astype(str).str.lower() != "true"]
    jobs = [dict(r) for _, r in d.iterrows()]
    if "--faults" in sys.argv:
        R = pd.DataFrame(run_pool(job_s2a, jobs))
        R.to_csv(s2p, index=False)
        summarise_s2a(R)
    else:
        R = pd.DataFrame(run_pool(job_s1, jobs)).sort_values(["cell", "cycle"])
        R.to_csv(s1p, index=False)
        print(len(R), "charges ->", s1p)
        summarise_s1(R)


if __name__ == "__main__":
    main()
