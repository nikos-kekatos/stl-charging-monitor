"""Ablation DIP_ADMIT (stl_monitor.py, default off): admit a partially logged switch dip inside the switching bands.

Modes (env ABL; the script sets the module flags DIP_ADMIT / RAMP_RAW): rampraw (the ramp exemption R computed on raw
samples, see stl_monitor.RAMP_RAW), hull (any current between rest and max(Lk, Lk+1) inside the band of every declared switch point, equal-level
switches included) and dip (the same, only while the current is falling or was below min(Lk, Lk+1) - delta within the
last T_R s). Both readings get the admission (the permissive one in its wider band), so Proposition 1 still holds.

Severson (this script, DIP_ADMIT=<mode>):
  S1: adv verdict of every charge of the 124 cells with the flag on, compared with the frozen results/s1_cycles.csv.gz
  S2a: the STL part of experiments/s2a_recorded_faults.py (same cells, cycles 50/300/600, the ten faults, edits by
       fault_injection._inject with F2B_EXACT=1) with the flag off and on on the same edited charges
  -> results/ablation_dip_<mode>/severson_s1.csv.gz, severson_s2a.csv.gz
Attia: attia_stl.py with DIP_ADMIT=<mode> (or RAMP_RAW=1) ATTIA_RESULTS=results/ablation_dip_<mode> (S1 and --faults), compared with
  results/attia_s1_cycles.csv.gz and attia_s2a_runs.csv.gz (Q_SRC=int).
--summary: results/ABLATION_DIP.md over the modes that have been run.
usage (from papers/paper_stl_charging):
  ABL=dip F2B_EXACT=1 DEADLINE_FIX=1 ../../tools/heavy_gate.sh run abl_dip -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/ablation_dip.py
  ../paper_iet_cps_fastcharge/.venv/bin/python experiments/ablation_dip.py --summary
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
MODE = os.environ.get("ABL", "0")
OUT = os.path.join(ROOT, f"results/ablation_dip_{MODE}")


def set_flag(mode):
    M.DIP_ADMIT = mode if mode in ("hull", "dip") else "0"
    M.RAMP_RAW = mode == "rampraw"


set_flag(MODE)
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F5", "F6", "F8", "F9"]
MODES = ("hull", "dip", "rampraw")


def job_s1(r):
    M.VARIANT = "adv"
    P = M.declared([r["C1"], r["C2"]], [r["Q1"]], merge="equal")
    rows = []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        res = M.verdict_n(M.grid(*raw), P)
        rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "abl_verdict": res["verdict"],
                     "abl_clause": res["first"][0] if res["first"] else None})
    return rows


def stl(P, t, V, I, flag):
    set_flag(flag)
    raw = M.charge_raw(t, V, I)
    if raw is None or len(raw[0]) < 10:
        return None
    return M.verdict_n(M.grid(*raw), P)


def job_s2a(r):
    import fault_injection as FI
    assert FI.F2B_EXACT
    M.VARIANT = "adv"
    C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
    P = M.declared([C1, C2], [Q1], merge="equal")
    z = np.load(os.path.join(M.IET, "data/processed", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    A = {k: z[k] for k in "tVIT"}
    rows = []
    for n in (50, 300, 600):
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [A[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        b0, b1 = stl(P, *raw[:3], "0"), stl(P, *raw[:3], MODE)
        for f in FAULTS:
            try:
                (te, Ve, Ie, Te), t0 = FI._inject(f, C1, Q1, C2, *raw)
            except (IndexError, ValueError):
                continue
            s0, s1 = stl(P, te, Ve, Ie, "0"), stl(P, te, Ve, Ie, MODE)
            rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "fault": f,
                         "base_off": b0["verdict"], "base_on": b1["verdict"],
                         "off": s0["verdict"] if s0 else None, "on": s1["verdict"] if s1 else None})
    set_flag(MODE)
    return rows


def main():
    assert MODE in MODES, MODE
    os.makedirs(OUT, exist_ok=True)
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()]
    from declared_protocol import observable
    j2 = [j for j in jobs if abs(j["C1"] - j["C2"]) > 1e-9 and observable(j["C1"], j["C2"]) and j["C1"] > 1.05
          and (j["batch"], j["cell"]) not in EXCL]
    with Pool(4) as pool:
        s1 = [x for rows in pool.imap_unordered(job_s1, jobs) for x in rows]
        pd.DataFrame(s1).to_csv(os.path.join(OUT, "severson_s1.csv.gz"), index=False)
        print("severson s1", len(s1), flush=True)
        s2 = [x for rows in pool.imap_unordered(job_s2a, j2) for x in rows]
        pd.DataFrame(s2).to_csv(os.path.join(OUT, "severson_s2a.csv.gz"), index=False)
        print("severson s2a", len(s2), flush=True)


def det(base, ed):
    return (ed == "viol") & (base != "viol")


def summary():
    L = ["# Ablation DIP_ADMIT: admit a partially logged switch dip inside the switching bands (experiments/ablation_dip.py)",
         "", "Default off: every frozen result is unchanged. rampraw = ramp exemption R on raw samples (held raw sample "
         "not below its predecessor, above the raw minimum of the last T_R s by 0.2C). hull = any current between rest and max(Lk, Lk+1) inside "
         "the band of every declared switch point (equal-level switches included); dip = the same only while the "
         "current is falling or was below min(Lk, Lk+1) - delta within the last T_R s. Both readings.", ""]
    s1f = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"))[["batch", "cell", "cycle", "adv_verdict"]]
    s1f["excl"] = [(b, c) in EXCL for b, c in zip(s1f.batch, s1f.cell)]
    a1f = pd.read_csv(os.path.join(ROOT, "results/attia_s1_cycles.csv.gz"))[["cell", "cycle", "adv_verdict"]]
    a2f = pd.read_csv(os.path.join(ROOT, "results/attia_s2a_runs.csv.gz"))
    mech = pd.read_csv(os.path.join(ROOT, "results/viol_mech_attia.csv"))[["cell", "cycle", "mech"]]
    rows, frows = [], []
    for mode in MODES:
        D = os.path.join(ROOT, f"results/ablation_dip_{mode}")
        if not os.path.exists(os.path.join(D, "severson_s1.csv.gz")):
            continue
        S = s1f.merge(pd.read_csv(os.path.join(D, "severson_s1.csv.gz")), on=["batch", "cell", "cycle"])
        for name, g in (("Severson S1, 120 cells (4.36C excluded)", S[~S.excl]), ("Severson S1, four 4.36C cells", S[S.excl])):
            rows.append({"mode": mode, "frame": name, "charges": len(g), "viol_frozen": int((g.adv_verdict == "viol").sum()),
                         "viol_ablation": int((g.abl_verdict == "viol").sum()),
                         "removed": int(((g.adv_verdict == "viol") & (g.abl_verdict != "viol")).sum()),
                         "removed_to": str((g[(g.adv_verdict == "viol") & (g.abl_verdict != "viol")].abl_verdict).value_counts().to_dict()),
                         "new_viol": int(((g.adv_verdict != "viol") & (g.abl_verdict == "viol")).sum()),
                         "other_changes": int(((g.adv_verdict != g.abl_verdict) & (g.adv_verdict != "viol") & (g.abl_verdict != "viol")).sum())})
        a = os.path.join(D, "attia_s1_cycles.csv.gz")
        if os.path.exists(a):
            g = a1f.merge(pd.read_csv(a)[["cell", "cycle", "adv_verdict"]].rename(columns={"adv_verdict": "abl_verdict"}),
                          on=["cell", "cycle"])
            rows.append({"mode": mode, "frame": "Attia S1 (Q_SRC=int)", "charges": len(g),
                         "viol_frozen": int((g.adv_verdict == "viol").sum()), "viol_ablation": int((g.abl_verdict == "viol").sum()),
                         "removed": int(((g.adv_verdict == "viol") & (g.abl_verdict != "viol")).sum()),
                         "removed_to": str((g[(g.adv_verdict == "viol") & (g.abl_verdict != "viol")].abl_verdict).value_counts().to_dict()),
                         "new_viol": int(((g.adv_verdict != "viol") & (g.abl_verdict == "viol")).sum()),
                         "other_changes": int(((g.adv_verdict != g.abl_verdict) & (g.adv_verdict != "viol") & (g.abl_verdict != "viol")).sum())})
            gm = g[g.adv_verdict == "viol"].merge(mech, on=["cell", "cycle"])
            rows[-1]["removed_by_mech"] = str(gm[gm.abl_verdict != "viol"].mech.value_counts().to_dict())
            rows[-1]["kept_by_mech"] = str(gm[gm.abl_verdict == "viol"].mech.value_counts().to_dict())
        F = pd.read_csv(os.path.join(D, "severson_s2a.csv.gz"))
        for f, g in F.groupby("fault"):
            d0, d1 = det(g.base_off, g.off), det(g.base_on, g.on)
            frows.append({"mode": mode, "data": "Severson", "fault": f, "runs": len(g), "det_off": int(d0.sum()),
                          "det_on": int(d1.sum()), "lost": int((d0 & ~d1).sum()), "gained": int((~d0 & d1).sum())})
        a = os.path.join(D, "attia_s2a_runs.csv.gz")
        if os.path.exists(a):
            G = a2f[a2f.applied].merge(pd.read_csv(a), on=["cell", "cycle", "fault"], suffixes=("_off", "_on"))
            for f, g in G.groupby("fault"):
                d0, d1 = det(g.base_stl_off, g.stl_off), det(g.base_stl_on, g.stl_on)
                frows.append({"mode": mode, "data": "Attia", "fault": f, "runs": len(g), "det_off": int(d0.sum()),
                              "det_on": int(d1.sum()), "lost": int((d0 & ~d1).sum()), "gained": int((~d0 & d1).sum())})
    adj = pd.read_csv(os.path.join(M.IET, "results/adjudication/adjudication_merged.csv"))
    adj = adj[adj.adv_verdict == "viol"]
    arows = []
    for mode in MODES:
        p = os.path.join(ROOT, f"results/ablation_dip_{mode}/severson_s1.csv.gz")
        if not os.path.exists(p):
            continue
        x = adj.merge(pd.read_csv(p), on=["batch", "cell", "cycle"])
        for (cn, cl), g in x.groupby(["cons_name", "adv_clause"]):
            arows.append({"mode": mode, "adjudication": cn, "clause": cl, "charges": len(g),
                          "removed": int((g.abl_verdict != "viol").sum()), "now": str(g.abl_verdict.value_counts().to_dict())})
    L += ["## Violations (adv)", "", pd.DataFrame(rows).to_markdown(index=False), "",
          "## Severson adv violations in the two-rater adjudication (adjudication_merged.csv)", "",
          pd.DataFrame(arows).to_markdown(index=False), "",
          "## Injected faults: STL detections (viol on the edited charge, unedited charge not viol), cycles 50/300/600 "
          "(Severson) and 50/300 (Attia)", "", pd.DataFrame(frows).to_markdown(index=False)]
    open(os.path.join(ROOT, "results/ABLATION_DIP.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summary()
    else:
        main()
