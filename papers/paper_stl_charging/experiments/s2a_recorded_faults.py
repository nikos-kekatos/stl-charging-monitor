"""S2a: injected faults on recorded charges, young and aged (cycles 50, 300, 600 where they exist).

Faults and sizes of the companion study (fault_injection._inject with F2B_EXACT=1: F1a/F1b level 0.92/1.08, F2a/F2b
switch shifted by 5 % of throughput, F3 skipped step, F4 swapped order, F5 90 s gap, F6 30 s plateau at 0.5 C1,
F8 +2 % current bias, F9 one 3.62 V sample) and the size sweep (F1 scale, F2 shift, F6 duration). Cells: observable
two-step policies with C1 > 1.05C (the companion's fault set), the four 4.36C cells excluded.
Monitors on the same edited charge: STL adv (stl_monitor.py), the companion automaton (fault_injection.run_proto,
credited with obligations absent from the unedited charge), the throughput-aware checker (e1_qstatic.run_qstatic)
and the BMS limits. A detection counts only when the unedited charge has no alarm of that monitor (STL: unedited
verdict not viol). STL also reports inconclusive outcomes, the first clause and the robustness margin.
Output: results/s2a_runs.csv.gz, results/S2A_RECORDED_FAULTS.md
usage: F2B_EXACT=1 DEADLINE_FIX=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2a_recorded_faults.py
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

sys.path.insert(1, os.path.join(M.IET, "experiments"))
ROOT = os.path.join(HERE, "..")
CYCLES = (50, 300, 600)
FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F5", "F6", "F8", "F9"]
SWEEP = {"F1a": [0.95, 0.96, 0.97, 0.98], "F1b": [1.02, 1.03, 1.04, 1.05],
         "F2a": [1.0, 2.0, 2.5, 3.0, 4.0], "F2b": [1.0, 2.0, 2.5, 3.0, 4.0], "F6": [2.0, 4.0, 8.0, 12.0]}
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}


def stl(C1, Q1, C2, t, V, I):
    res, S = M.monitor_charge(t, V, I, C1, Q1, C2)
    return res


def job(r):
    import e1_qstatic as Q
    import fault_injection as FI
    assert FI.F2B_EXACT
    z = np.load(os.path.join(M.IET, "data/processed", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    A = {k: z[k] for k in "tVIT"}
    rows = []
    for n in CYCLES:
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [A[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
        b_stl = stl(C1, Q1, C2, raw[0], raw[1], raw[2])
        b_hits, _ = FI.run_proto(C1, Q1, C2, *raw)
        b_keys = {(h["obligation"], h["step"]) for h in b_hits}
        b_q = Q.run_qstatic(C1, Q1, C2, *raw) is not None
        b_bms = FI.run_bms(C1, C2, *raw) is not None
        runs = [(f, None) for f in FAULTS] + [(f, m) for f, ms in SWEEP.items() for m in ms]
        for f, mag in runs:
            try:
                (te, Ve, Ie, Te), t0 = FI._inject(f, C1, Q1, C2, *raw, mag=mag)
            except (IndexError, ValueError):
                continue
            t_start = 60.0 * te[np.flatnonzero(Ie > M.I_ON)[0]]
            s = stl(C1, Q1, C2, te, Ve, Ie)
            hits, _ = FI.run_proto(C1, Q1, C2, te, Ve, Ie, Te)
            new = [h for h in hits if (h["obligation"], h["step"]) not in b_keys]
            qa = Q.run_qstatic(C1, Q1, C2, te, Ve, Ie, Te)
            bms = FI.run_bms(C1, C2, te, Ve, Ie, Te)
            rows.append({"batch": r["batch"], "cell": r["cell"], "policy": r["policy"], "cycle": n, "fault": f,
                         "mag": mag, "onset": t0,
                         "base_stl": b_stl["verdict"], "stl": s["verdict"] if s else None,
                         "stl_clause": s["first"][0] if s and s["first"] else None,
                         "stl_delay": (s["first"][1] + t_start - t0) if s and s["first"] else None,
                         "stl_rho_lev": s["rho"]["lev"] if s else None, "base_rho_lev": b_stl["rho"]["lev"],
                         "stl_fast_vlim": b_stl["fast_vlim"],
                         "proto": bool(new), "proto_conclusive": any(h["obligation"] != "startInconclusive" for h in new),
                         "proto_delay": (new[0]["t"] - t0) if new else None, "base_proto": bool(b_hits),
                         "qstatic": qa is not None, "qstatic_delay": (qa - t0) if qa is not None else None,
                         "base_qstatic": b_q, "bms": bms is not None, "base_bms": b_bms})
    return rows


def main():
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    sys.path.insert(1, os.path.join(M.IET, "experiments"))
    from declared_protocol import observable
    jobs = [{"batch": x.batch, "cell": int(x.cell), "policy": x.policy, "C1": x.C1, "Q1": x.Q1, "C2": x.C2}
            for x in d.itertuples() if abs(x.C1 - x.C2) > 1e-9 and observable(x.C1, x.C2) and x.C1 > 1.05
            and (x.batch, int(x.cell)) not in EXCL]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz"), index=False)
    summarise(R)


def summarise(R):
    R = R.copy()
    R["stl_det"] = (R.stl == "viol") & (R.base_stl != "viol")
    R["stl_inc"] = R.stl.isin(["inc", "inc_gap"]) & (R.base_stl != "viol")
    R["proto_det"] = R.proto
    # uniform crediting (r1 R1): every monitor is scored on the cells whose unedited charge it does not flag
    R["stl_clean"], R["aut_clean"], R["chk_clean"] = R.base_stl != "viol", ~R.base_proto.astype(bool), ~R.base_qstatic.astype(bool)
    R["proto_conc"] = R.proto_conclusive
    R["q_det"] = R.qstatic & ~R.base_qstatic
    R["bms_det"] = R.bms & ~R.base_bms
    main_ = R[R.mag.isna()]
    agg = dict(n=("cell", "size"), STL=("stl_det", "mean"), STL_inc=("stl_inc", "mean"),
               AUTOMATON=("proto_det", "mean"), AUT_conclusive=("proto_conc", "mean"),
               CHECKER=("q_det", "mean"), BMS=("bms_det", "mean"),
               STL_delay_med=("stl_delay", "median"), AUT_delay_med=("proto_delay", "median"),
               CHK_delay_med=("qstatic_delay", "median"))
    T = main_.groupby(["cycle", "fault"]).agg(**agg).round(3)
    U = main_.groupby(["cycle", "fault"]).apply(lambda g: pd.Series({
        "STL_n": int(g.stl_clean.sum()), "STL": g.stl_det[g.stl_clean].mean(),
        "AUT_n": int(g.aut_clean.sum()), "AUT": g.proto_det[g.aut_clean].mean(), "AUT_conc": g.proto_conc[g.aut_clean].mean(),
        "CHK_n": int(g.chk_clean.sum()), "CHECKER": g.qstatic[g.chk_clean].mean()})).round(3)
    base = main_.drop_duplicates(["batch", "cell", "cycle"]).groupby("cycle").agg(
        cells=("cell", "size"), STL_viol=("base_stl", lambda s: (s == "viol").mean()),
        STL_inc=("base_stl", lambda s: s.isin(["inc", "inc_gap"]).mean()),
        AUT=("base_proto", "mean"), CHECKER=("base_qstatic", "mean"), BMS=("base_bms", "mean"),
        fast_vlim=("stl_fast_vlim", "mean")).round(3)
    sw = R[R.mag.notna()].groupby(["fault", "mag", "cycle"]).agg(
        n=("cell", "size"), STL=("stl_det", "mean"), STL_inc=("stl_inc", "mean"), AUT=("proto_det", "mean"),
        AUT_conc=("proto_conc", "mean"), CHECKER=("q_det", "mean")).round(3)
    clause = main_[main_.stl_det].groupby("fault").stl_clause.agg(lambda s: s.value_counts().to_dict())
    L = ["# S2a: injected faults on recorded charges, cycles 50, 300, 600 (experiments/s2a_recorded_faults.py)", "",
         "Detection = a violation (STL: verdict viol) on the edited charge of a cell whose unedited charge has none "
         "(automaton: new obligations). STL_inc = inconclusive outcome. Delays in s from the fault onset.", "",
         "## Alarm rates on the unedited charges", "", base.to_markdown(), "",
         "## Faults of the companion study", "", T.to_markdown(), "",
         "## Uniform crediting: each monitor on the cells whose unedited charge it does not flag", "", U.to_markdown(), "",
         "## First STL clause on detected runs", "", clause.to_frame().to_markdown(), "",
         "## Size sweep", "", sw.to_markdown()]
    open(os.path.join(ROOT, "results/S2A_RECORDED_FAULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:40]))


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise(pd.read_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz")))
    else:
        main()
