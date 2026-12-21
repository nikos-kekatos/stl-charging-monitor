"""HUST (Ma et al. 2022; 77 cells of another laboratory): the STL monitor (stl_monitor.py v6) over the whole life and
an injected-fault study (2026-11-16).

Data: ../paper_iet_cps_fastcharge/data/processed_hust (experiments/hust_npz.py of the companion): cellNNN.npz (t [min],
V, I [C-rate of 1.1 Ah], T = NaN (no temperature in the data; the STL monitor does not read T), Qc [Ah], offsets,
cycle_no), hust_features.csv (cycle_life = number of cycles, the cells stop at a discharge capacity of about 880 mAh)
and hust_switch_points.csv (per charge: Qc and V at the last 5C sample, gap to the next sample).
Declaration: one fast step at 5C to 78 % of 1.1 Ah (the switch read from the data: median 858 mAh over charges whose
last 5C sample is below 3.59 V), then 1C CC-CV; stl_monitor.declared([5], [], end=78). Constants frozen on the Severson
development split (PLAN.md), not re-fitted. VL_S may be set in the environment for the ablation (results suffix _vls).

Per charge the data label the 5C -> 1C step-down (hust_switch_points.csv): limit-triggered when V >= 3.5945 V at the last
5C sample (the companion's LIMIT_TRIG threshold, 3.6 V - 0.005 V - 0.0005 V); early when Qc at the step-down is below
78 - EPS = 76 % of 1.1 Ah (836 mAh). Classes: on time (not limit-triggered), limit on time, limit early.

S1 (default): every charge up to cycle_life, variants none/hold/adv -> results/hust_s1_cycles{SFX}.csv.gz, HUST_S1{SFX}.md
  (verdicts by cycle band and by step-down class; regions and mechanisms of the adv violations, viol_mech.describe with
  the 78 % band; the voltage of the CV phase per charge, which sets the strict guard VL_S).
--faults: S2a edits at cycle 50, cycle 300 and the cell's first limit-early charge after 60 % of its life (the limit
  regime): F1a/F1b 5C level x0.92/x1.08, F5 90 s gap, F9 one 3.62 V sample (nstep_synth.inject_n on the one-step
  declaration); F2a/F2b step-down 5 % early/late and F2a20 20 % early (a step-down at 58 % without a limit contact),
  placed with the two-step geometry [5, 1] at 78 % (inject_n on declared([5, 1], [78], end=95)); the monitor always uses the
  one-step declaration. -> results/hust_s2a_runs{SFX}.csv.gz, HUST_S2A{SFX}.md
Q_SRC=int (default; integrated current) or qc (cycler counter); SFX = "" / "_qc", plus "_vls" when VL_S is set.
usage (from papers/paper_stl_charging):
  ../../tools/heavy_gate.sh run hust_s1 -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/hust_stl.py
  Q_SRC=qc ../../tools/heavy_gate.sh run hust_s1_qc -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/hust_stl.py
  [Q_SRC=qc] ... experiments/hust_stl.py --faults ;  ... --summary (tables from the csv files)
"""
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
HDIR = os.path.join(M.IET, "data/processed_hust")
OUTD = os.path.join(ROOT, "results")
WORKERS = min(int(os.environ.get("WORKERS", "4")), 4)
VARIANTS = ("none", "hold", "adv")
BANDS = [(1, 100), (101, 500), (501, 1000), (1001, 1500), (1501, 2000), (2001, 99999)]
END = 78.0
LEV = 5.0
P = M.declared([LEV], [], end=END)
P2 = M.declared([LEV, 1.0], [END], end=95.0)  # geometry for the step-down edits only: the 1C plateau after 78 %
#   extends to 95 % so that F2b can hold 5C up to 83 % (with end 80 the plateau mask would stop at 79.7 %)
VTRIG = 3.5945
EARLY_MAH = (END - M.EPS) / 100.0 * 1100.0
FAULTS = [("F1a", P, None), ("F1b", P, None), ("F5", P, None), ("F9", P, None),
          ("F2a", P2, None), ("F2b", P2, None), ("F2a20", P2, 20.0)]
Q_SRC = os.environ.get("Q_SRC", "int")
assert Q_SRC in ("int", "qc"), Q_SRC
SFX = os.environ.get("HUST_SFX") or (("" if Q_SRC == "int" else "_qc") + ("_vls" if "VL_S" in os.environ else ""))  # HUST_SFX: steelman r1 calibration-rule run


def features():
    return pd.read_csv(os.path.join(HDIR, "hust_features.csv"))


def switch_points():
    S = pd.read_csv(os.path.join(HDIR, "hust_switch_points.csv"))
    S["limit"] = S.V_last_fast >= VTRIG
    S["early"] = S.Q_mAh < EARLY_MAH
    S["cls"] = np.where(~S.limit, "on time", np.where(S.early, "limit early", "limit on time"))
    S.loc[~S.limit & S.early, "cls"] = "early, no limit"
    return S


def cycles(cell, life):
    z = np.load(os.path.join(HDIR, "hust", f"cell{int(cell):03d}.npz"))
    o, nos = z["offsets"], z["cycle_no"]
    A = {k: z[k] for k in ("t", "V", "I", "Qc")}
    for j, n in enumerate(nos):
        if n < 1 or n > life:
            continue
        yield int(n), [A[k][o[j]:o[j + 1]].astype(float) for k in ("t", "V", "I", "Qc")]


def raw_of(t, V, I, Q):
    return M.charge_raw(t, V, I) if Q_SRC == "int" else M.charge_raw_q(t, V, I, Q)


def job_s1(r):
    rows = []
    for n, (t, V, I, Q) in cycles(r["cell"], r["cycle_life"]):
        raw = raw_of(t, V, I, Q)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        rec = {"cell": r["cell"], "cell_id": r["cell_id"], "cycle": n, "q_src": Q_SRC}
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
        rec["fast_vlim"], rec["q_vlim"] = res["fast_vlim"], res["q_vlim"]
        rec["q_end"] = float(S["q"][-1])
        ts, Vr, Ir, qr = raw
        f = np.flatnonzero(Ir > 3.0)
        rec["q_sw"] = float(qr[f[-1]]) if f.size else None          # throughput at the last 5C sample (this Q_SRC)
        cv = (Vr >= 3.59) & (Ir < 0.9) & (Ir > M.I_ON)
        rec["V_cv_med"] = float(np.median(Vr[cv])) if cv.any() else None
        rec["V_max"] = float(Vr.max())
        rows.append(rec)
    M.VARIANT = "adv"
    return rows


def run_pool(fn, jobs):
    out = []
    with Pool(WORKERS) as pool:
        for k, rows in enumerate(pool.imap_unordered(fn, jobs)):
            out += rows
            print(f"{k + 1}/{len(jobs)} {rows[0]['cell_id'] if rows else ''} {len(rows)}", flush=True)
    return out


def band(n):
    for a, b in BANDS:
        if a <= n <= b:
            return f"{a}-{b if b < 99999 else 'end'}"


def region(r):
    if r.adv_clause != "lev":
        return r.adv_clause
    q = r.adv_q
    if abs(q - END) <= M.EPS:
        return "lev: 78 % band"
    return "lev: 5C step" if q < END else "lev: 1C tail"


def mechanisms(R):
    """viol_mech.describe for every adv violation (the 80 % band of describe is the 78 % band here)."""
    import viol_mech as VM
    F = features().set_index("cell")
    out = []
    old = M.END_FAST
    M.END_FAST = END        # describe() reads M.END_FAST for the end-of-fast band; P carries end = 78 for the monitor
    try:
        for cell, g in R[R.adv_verdict == "viol"].groupby("cell"):
            want = set(g.cycle)
            for n, (t, V, I, Q) in cycles(cell, F.loc[cell, "cycle_life"]):
                if n not in want:
                    continue
                raw = raw_of(t, V, I, Q)
                S = M.grid(*raw)
                res, c, j = VM.first_fail(S, P)
                if c is None:
                    continue
                rec = VM.describe(S, raw[0], raw[2], P, c, j)
                rec["mech"] = rec["mech"].replace("80 % band", "78 % band")
                rec.update({"cell": cell, "cell_id": F.loc[cell, "cell_id"], "cycle": n})
                out.append(rec)
    finally:
        M.END_FAST = old
    return pd.DataFrame(out)


def summarise_s1(R):
    R = R.copy()
    SP = switch_points()[["cell", "cycle", "Q_mAh", "V_last_fast", "gap_s", "cls"]]
    R = R.merge(SP, on=["cell", "cycle"], how="left")
    R["band"] = R.cycle.map(band)
    rows = []
    for b in [band(a) for a, _ in BANDS]:
        g = R[R.band == b]
        if not len(g):
            continue
        r = {"cycles": b, "cells": g.cell.nunique(), "charges": len(g), "limit_early_pct": 100 * (g.cls == "limit early").mean()}
        for v in VARIANTS:
            r[f"{v}_viol"] = 100 * (g[f"{v}_verdict"] == "viol").mean()
            r[f"{v}_inc"] = 100 * g[f"{v}_verdict"].isin(["inc", "inc_gap"]).mean()
            r[f"{v}_vac"] = 100 * (g[f"{v}_verdict"] == "vac").mean()
            r[f"{v}_sat"] = 100 * (g[f"{v}_verdict"] == "sat").mean()
        rows.append(r)
    T = pd.DataFrame(rows).set_index("cycles").round(2)
    tot = {"charges": len(R), "cells": R.cell.nunique()}
    for v in VARIANTS:
        tot[f"{v}_viol"] = int((R[f"{v}_verdict"] == "viol").sum())
        tot[f"{v}_inc"] = int(R[f"{v}_verdict"].isin(["inc", "inc_gap"]).sum())
    cls = {v: pd.crosstab(R.cls.fillna("no 5C step"), R[f"{v}_verdict"], margins=True) for v in VARIANTS}
    reg = R[R.adv_verdict == "viol"].apply(region, axis=1).value_counts()
    incl = R[R.adv_verdict == "inc"]
    inc_cl = incl[[f"cl_{c}" for c in M.CLAUSES]].apply(lambda s: (s == "inc").sum())
    cvq = R.V_cv_med.quantile([0.01, 0.05, 0.5, 0.95, 0.99]).round(4)
    L = ["# HUST: whole-life monitoring with the STL monitor (experiments/hust_stl.py)", "",
         f"Throughput source Q_SRC={Q_SRC} ({'integrated current' if Q_SRC == 'int' else 'cycler counter Qc'}); "
         f"VL_S = {M.VL_S} V, VL_P = {M.VL_P} V. Declaration 5C to {END:g} % of 1.1 Ah, then 1C CC-CV (one fast step). "
         f"{tot['charges']} charges of {tot['cells']} cells up to cycle_life. Constants frozen on the Severson "
         "development split, not re-fitted.", "",
         "Totals: " + ", ".join(f"{k} {v:,}" for k, v in tot.items()), "",
         "Percentages of charges by cycle band; limit_early_pct = share of charges whose 5C step ends at the voltage "
         f"limit (V >= {VTRIG} V at the last 5C sample) with Qc below {EARLY_MAH:.0f} mAh.", "", T.to_markdown(), ""]
    for v in VARIANTS:
        L += [f"## Verdict ({v}) by step-down class (from the data)", "", cls[v].to_markdown(), ""]
    L += ["## Regions of the first adv violation", "", (reg.to_frame("charges").to_markdown() if len(reg) else "none"), "",
          f"## adv inconclusive charges ({len(incl):,}): clauses inconclusive (strict reading fails)", "",
          inc_cl.to_frame("charges").to_markdown(), "",
          "Median voltage per charge of the CV phase (raw samples with V >= 3.59 V and 0.05C < I < 0.9C), quantiles over "
          f"charges: " + ", ".join(f"q{int(100 * k)} {x}" for k, x in cvq.items()) + f"; VL_S = {M.VL_S} V.", "",
          f"Throughput at the last 5C sample, median by class (per cent of 1.1 Ah, Q_SRC={Q_SRC}):", "",
          R.groupby("cls").q_sw.describe().round(2).to_markdown(), ""]
    if len(reg):
        Mm = mechanisms(R)
        Mm.to_csv(os.path.join(OUTD, f"hust_viol_mech{SFX}.csv"), index=False)
        L += ["## Mechanisms of the adv violations (viol_mech.describe, 78 % band)", "",
              Mm.mech.value_counts().to_frame("charges").to_markdown(), "",
              Mm.groupby("mech")[["q", "I", "V"]].median().round(3).to_markdown(), "",
              "Per cell: " + ", ".join(f"{k} {v}" for k, v in Mm.cell_id.value_counts().items()), ""]
    for other_sfx in ("", "_qc"):
        p = os.path.join(OUTD, f"hust_s1_cycles{other_sfx}.csv.gz")
        if other_sfx != SFX and os.path.exists(p):
            O = pd.read_csv(p, usecols=["cell", "cycle", "adv_verdict"]).merge(
                R[["cell", "cycle", "adv_verdict"]], on=["cell", "cycle"], suffixes=("_other", "_this"))
            L += [f"## adv verdict, hust_s1_cycles{other_sfx} (rows) vs this run (columns)", "",
                  pd.crosstab(O.adv_verdict_other, O.adv_verdict_this, margins=True).to_markdown(), ""]
    open(os.path.join(OUTD, f"HUST_S1{SFX.upper()}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:40]))


def fault_cycles(r, SP):
    life = int(r["cycle_life"])
    s = SP[(SP.cell == r["cell"]) & (SP.cls == "limit early") & (SP.cycle >= 0.6 * life)]
    lim = int(s.cycle.min()) if len(s) else None
    return [c for c in (50, 300) if c <= life] + ([lim] if lim else [])


def job_s2a(r):
    SP = switch_points()
    want = fault_cycles(r, SP)
    rows = []
    for n, x in cycles(r["cell"], r["cycle_life"]):
        if n not in want:
            continue
        on = np.flatnonzero(x[2] > M.I_ON)
        if on.size == 0:
            continue
        neg = np.flatnonzero(x[2][on[0]:] < -M.I_ON)
        e = on[0] + (neg[0] if neg.size else len(x[2]) - on[0])
        t, V, I, Q = [y[:e] for y in x]
        regime = "limit" if n not in (50, 300) else str(n)

        def mon(t_, V_, I_, Q_):
            return M.monitor_charge_n(t_, V_, I_, [LEV], [], Qc=Q_ if Q_SRC == "qc" else None, end=END)[0]
        b = mon(t, V, I, Q)
        if b is None:
            continue
        for f, PP, mag in FAULTS:
            try:
                (te, Ve, Ie, Qe), t0 = NS.inject_n(f[:3], PP, t, V, I, Q, mag=mag)
            except (IndexError, ValueError):
                rows.append({"cell": r["cell"], "cell_id": r["cell_id"], "cycle": n, "regime": regime, "fault": f,
                             "applied": False, "base_stl": b["verdict"]})
                continue
            t_start = 60.0 * te[np.flatnonzero(Ie > M.I_ON)[0]]
            if Q_SRC == "qc" and f != "F5":
                tsx = 60.0 * te
                Qe = Qe + (NS.throughput(tsx, Ie) - NS.throughput(tsx, I)) * 1.1 / 100.0
            s = mon(te, Ve, Ie, Qe)
            rows.append({"cell": r["cell"], "cell_id": r["cell_id"], "cycle": n, "regime": regime, "fault": f,
                         "applied": True, "onset": t0, "base_stl": b["verdict"],
                         "stl": s["verdict"] if s else None,
                         "stl_clause": s["first"][0] if s and s["first"] else None,
                         "stl_delay": (s["first"][1] + t_start - t0) if s and s["first"] else None,
                         "base_fast_vlim": b["fast_vlim"]})
    M.VARIANT = "adv"
    return rows


def summarise_s2a(R):
    R = R.copy()
    A = R[R.applied]
    A = A.assign(det=(A.stl == "viol") & (A.base_stl != "viol"),
                 inc=A.stl.isin(["inc", "inc_gap"]) & (A.base_stl != "viol"), clean=A.base_stl != "viol")
    base = R.drop_duplicates(["cell", "cycle"]).groupby("regime").agg(
        cells=("cell", "size"), viol=("base_stl", lambda s: (s == "viol").mean()),
        inc=("base_stl", lambda s: s.isin(["inc", "inc_gap"]).mean()),
        sat=("base_stl", lambda s: (s == "sat").mean())).round(3)
    T = A.groupby(["regime", "fault"]).apply(lambda g: pd.Series({
        "runs": len(g), "clean": int(g.clean.sum()), "STL": g.det[g.clean].mean(), "STL_inc": g.inc[g.clean].mean(),
        "delay_med_s": g.stl_delay[g.det].median()})).round(3)
    na = R[~R.applied].groupby(["regime", "fault"]).size()
    clause = A[A.det].groupby("fault").stl_clause.agg(lambda s: s.value_counts().to_dict())
    L = ["# HUST: injected faults on recorded charges (experiments/hust_stl.py --faults)", "",
         f"Throughput source Q_SRC={Q_SRC}. Regimes: cycle 50, cycle 300, limit = the cell's first charge after 60 % of "
         "its life whose 5C step ends early at the voltage limit. Edits: F1a/F1b 5C level x0.92/x1.08, F5 90 s gap in "
         "the 5C step, F9 one 3.62 V sample, F2a/F2b step-down 5 % early/late, F2a20 step-down 20 % early (no limit "
         "contact in the edited signal at that throughput unless the recorded voltage has one). Detection = adv viol on "
         "the edited charge of a charge whose unedited verdict is not viol (clean).", "",
         "## Verdicts of the unedited charges", "", base.to_markdown(), "", "## Faults", "", T.to_markdown(), "",
         "## Edits that do not apply", "", (na.to_frame("charges").to_markdown() if len(na) else "none"), "",
         "## First clause on detected runs", "", (clause.to_frame().to_markdown() if len(clause) else "none")]
    open(os.path.join(OUTD, f"HUST_S2A{SFX.upper()}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    s1p, s2p = os.path.join(OUTD, f"hust_s1_cycles{SFX}.csv.gz"), os.path.join(OUTD, f"hust_s2a_runs{SFX}.csv.gz")
    if "--summary" in sys.argv:
        if os.path.exists(s1p) and "--faults" not in sys.argv:
            summarise_s1(pd.read_csv(s1p))
        if os.path.exists(s2p):
            summarise_s2a(pd.read_csv(s2p))
        return
    d = features()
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
