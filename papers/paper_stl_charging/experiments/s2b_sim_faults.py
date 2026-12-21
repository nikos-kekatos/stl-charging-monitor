"""S2b: faults that act under the voltage limit, in the companion's closed-loop PyBaMM charger (sim_charge.py).

Regimes: 'cal' = the calibrated simulator (sim_charge.SCALE as fitted), 'aged' = Prada2013 as published
(SCALE = {}), which reaches the limit in most charges (companion P1 stress test). Variant 0 cell, 61 observable
two-step policies with C1 > 1.05C. Faults (command level; voltage and taper follow from the model):
  N   nominal charger
  U1  CV setpoint 3.55 V (early constant voltage)            U2  CV setpoint 3.65 V (high limit)
  U3  voltage sensor reads 30 mV high (the charger limits the true voltage at 3.57 V; the log shows the sensor)
  U4  step 2 cut short: rest at the midpoint of step 2       U6  deep taper: at the first limit contact of a fast
      step the charger drops to 0.6 of the step level and holds it (no voltage control)
  F1a, F1b, F2a, F2b, F3   the companion's faults (level 0.92/1.08, switch -/+5 %, skipped step)
Monitors: STL adv, companion automaton (run_proto, new obligations), throughput-aware checker, BMS limits.
A detection counts only if the nominal charge of the same policy and regime has no alarm of that monitor.
Output: results/s2b_runs.csv.gz, results/S2B_SIM_FAULTS.md, experiments/out/s2b_traces.pkl
usage: F2B_EXACT=1 DEADLINE_FIX=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2b_sim_faults.py [--workers 8]
"""
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

IETX = os.path.join(M.IET, "experiments")
sys.path.insert(1, IETX)
sys.path.insert(1, os.path.join(IETX, "phys"))
ROOT = os.path.join(HERE, "..")
FAULTS = ["N", "U1", "U2", "U3", "U4", "U6", "F1a", "F1b", "F2a", "F2b", "F3"]
_REGIME = None


def setup(regime):
    global _REGIME
    import sim_charge as S
    if regime != _REGIME:
        S._SIMS.clear()
        S.SCALE = {} if regime == "aged" else {"Negative particle diffusivity [m2.s-1]": 1.75}
        _REGIME = regime
    return S


def make_charger(S, fault):
    Base = S.Charger

    class C(Base):
        def __init__(self, C1, Q1, C2, f=None, mag=None, rest_s=60.0):
            super().__init__(C1, Q1, C2, f, mag, rest_s)
            self.derate = False

        def plan(self, t, q, V):
            if fault == "U4" and self.state == "s2" and q >= 0.5 * (self.Q1 + 80.0):
                if self.onset is None:
                    self.onset = t
                self._go("rest", t)
            tgt, endq = super().plan(t, q, V)
            if fault == "U6" and self.state in ("s1", "s2"):
                if not self.derate and V >= S.VMAX - 1e-3:
                    self.derate, self.onset = True, t
                if self.derate:
                    tgt = 0.6 * tgt
            return tgt, endq
    return C


def sim(regime, C1, Q1, C2, fault):
    S = setup(regime)
    vmax0, charger0 = S.VMAX, S.Charger
    off = 0.0
    try:
        if fault == "U1":
            S.VMAX = 3.55
        elif fault == "U2":
            S.VMAX = 3.65
        elif fault == "U3":
            S.VMAX, off = 3.57, 0.03
        if fault in ("U4", "U6"):
            S.Charger = make_charger(S, fault)
        f = fault if fault.startswith("F") else None
        tr = S.simulate(C1, Q1, C2, f, variant=0, seed=0)
    finally:
        S.VMAX, S.Charger = vmax0, charger0
    tr["V"] = tr["V"] + off
    on = tr.get("onset")
    if fault in ("U1", "U2", "U3"):
        lim = {"U1": 3.549, "U2": 3.6005, "U3": 3.569 + off}[fault]
        k = np.flatnonzero(tr["V"] >= lim)
        on = float(60.0 * tr["t"][k[0]]) if k.size else None
    if fault in ("F1a", "F1b", "F2a", "F2b", "F3"):
        from p1_phys_faults import onset_s
        on = onset_s(fault, C1, Q1, C2, tr)
    tr["onset_s"] = on
    return tr


def monitors(C1, Q1, C2, tr):
    import e1_qstatic as Q
    import fault_injection as FI
    t, V, I, T = (np.asarray(tr[k], float) for k in "tVIT")
    w = FI.charge_window(t, V, I, T)
    t, V, I, T = t[w], V[w], I[w], T[w]
    res, _ = M.monitor_charge(t, V, I, C1, Q1, C2)
    hits, _ = FI.run_proto(C1, Q1, C2, t, V, I, T)
    qa = Q.run_qstatic(C1, Q1, C2, t, V, I, T)
    bms = FI.run_bms(C1, C2, t, V, I, T)
    t0 = 60.0 * t[np.flatnonzero(I > M.I_ON)[0]]
    return {"stl": res["verdict"], "stl_clause": res["first"][0] if res["first"] else None,
            "stl_t": (res["first"][1] + t0) if res["first"] else None, "stl_rho_lev": res["rho"]["lev"],
            "fast_vlim": res["fast_vlim"], "q_vlim": res["q_vlim"],
            "proto_keys": sorted({(h["obligation"], h["step"]) for h in hits}),
            "proto_t": {f"{h['obligation']}|{h['step']}": h["t"] for h in reversed(hits)},
            "qstatic_t": qa, "bms_t": bms}


def job(a):
    regime, pol = a
    C1, Q1, C2 = pol["C1"], pol["Q1"], pol["C2"]
    rows, traces = [], {}
    for f in FAULTS:
        try:
            tr = sim(regime, C1, Q1, C2, f)
        except Exception as e:      # solver failure: record and continue
            rows.append({"regime": regime, "policy": pol["policy"], "fault": f, "error": str(e)[:80]})
            continue
        m = monitors(C1, Q1, C2, tr)
        traces[f] = {k: tr[k] for k in ("t", "V", "I", "T")}
        rows.append({"regime": regime, "policy": pol["policy"], "C1": C1, "Q1": Q1, "C2": C2, "fault": f,
                     "onset": tr["onset_s"], "q_end": tr["q_end"], **m})
    return rows, (regime, pol["policy"], traces)


def main():
    from declared_protocol import observable
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    e = d[(abs(d.C1 - d.C2) > 1e-9) & (d.C1 > 1.05)]
    e = e[[observable(a, b) for a, b in zip(e.C1, e.C2)]].drop_duplicates(["C1", "Q1", "C2"])
    pols = e[["policy", "C1", "Q1", "C2"]].to_dict("records")
    jobs = [(rg, p) for rg in ("cal", "aged") for p in pols]
    out, traces = [], {}
    with Pool(workers, maxtasksperchild=4) as pool:
        for k, (rows, tr) in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            traces[(tr[0], tr[1])] = tr[2]
            print(k + 1, len(jobs), tr[0], tr[1], flush=True)
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(ROOT, "results/s2b_runs.csv.gz"), index=False)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    pickle.dump(traces, open(os.path.join(HERE, "out/s2b_traces.pkl"), "wb"))
    summarise(R)


def summarise(R):
    import ast
    R = R[R.get("error").isna()] if "error" in R else R
    rows = []
    for (rg, p), g in R.groupby(["regime", "policy"]):
        nom = g[g.fault == "N"]
        if nom.empty:
            continue
        nom = nom.iloc[0]
        nk = set(map(tuple, ast.literal_eval(nom.proto_keys) if isinstance(nom.proto_keys, str) else nom.proto_keys))
        for x in g.itertuples():
            keys = set(map(tuple, ast.literal_eval(x.proto_keys) if isinstance(x.proto_keys, str) else x.proto_keys))
            pt = ast.literal_eval(x.proto_t) if isinstance(x.proto_t, str) else x.proto_t
            new = keys - nk
            tnew = min([pt[f"{o}|{s}"] for o, s in new], default=None)
            on = x.onset if pd.notna(x.onset) else None
            rows.append({"regime": rg, "policy": p, "fault": x.fault, "fast_vlim_nominal": nom.fast_vlim, "onset": on,
                         "STL": x.stl == "viol" and nom.stl != "viol",
                         "STL_inc": x.stl in ("inc", "inc_gap") and nom.stl != "viol",
                         "STL_clause": x.stl_clause, "AUT": bool(new),
                         "CHECKER": pd.notna(x.qstatic_t) and pd.isna(nom.qstatic_t),
                         "BMS": pd.notna(x.bms_t) and pd.isna(nom.bms_t),
                         "STL_delay": (x.stl_t - on) if (on is not None and pd.notna(x.stl_t)) else None,
                         "AUT_delay": (tnew - on) if (on is not None and tnew is not None) else None,
                         "nominal_alarm_STL": nom.stl == "viol", "nominal_inc_STL": nom.stl in ("inc", "inc_gap"),
                         "nominal_alarm_AUT": len(nk) > 0, "nominal_alarm_CHECKER": pd.notna(nom.qstatic_t),
                         # review r2 (2026-11-15): uniform crediting, a monitor is scored only where its nominal
                         # charge has no alarm (NaN elsewhere); AUT_U is the automaton under this rule
                         "AUT_U": bool(new) if len(nk) == 0 else np.nan,
                         "STL_U": (x.stl == "viol") if nom.stl != "viol" else np.nan,
                         "CHK_U": pd.notna(x.qstatic_t) if pd.isna(nom.qstatic_t) else np.nan,
                         "BMS_U": pd.notna(x.bms_t) if pd.isna(nom.bms_t) else np.nan,
                         "nominal_alarm_BMS": pd.notna(nom.bms_t)})
    D = pd.DataFrame(rows)
    nomt = D[D.fault == "N"].groupby("regime")[["fast_vlim_nominal", "nominal_alarm_STL", "nominal_inc_STL",
                                                "nominal_alarm_AUT", "nominal_alarm_CHECKER",
                                                "nominal_alarm_BMS"]].mean().round(3)
    for c in ("AUT_U", "STL_U", "CHK_U", "BMS_U"):
        D[c] = D[c].astype(float)
    # review r3 (2026-11-15): delays under the uniform crediting (only runs credited by that rule)
    D["AUT_U_delay"] = D.AUT_delay.where(D.AUT_U == 1)
    D["STL_U_delay"] = D.STL_delay.where(D.STL_U == 1)
    D["activated"] = [f == "N" or pd.notna(o) for f, o in zip(D.fault, D.onset)]
    T = D[(D.fault != "N") & D.activated].groupby(["regime", "fault"]).agg(
        n=("policy", "size"), STL=("STL", "mean"), STL_inc=("STL_inc", "mean"), AUT=("AUT", "mean"),
        CHECKER=("CHECKER", "mean"), BMS=("BMS", "mean"), STL_delay=("STL_delay", "median"),
        AUT_delay=("AUT_delay", "median")).round(3)
    U = D[(D.fault != "N") & D.activated].groupby(["regime", "fault"]).agg(
        STL_n=("STL_U", "count"), STL=("STL_U", "mean"), AUT_n=("AUT_U", "count"), AUT=("AUT_U", "mean"),
        CHK_n=("CHK_U", "count"), CHECKER=("CHK_U", "mean"), BMS_n=("BMS_U", "count"), BMS=("BMS_U", "mean"),
        STL_delay=("STL_U_delay", "median"), AUT_delay=("AUT_U_delay", "median")).round(3)
    cl = D[D.STL].groupby(["regime", "fault"]).STL_clause.agg(lambda s: s.value_counts().to_dict())
    L = ["# S2b: simulated faults under the voltage limit (experiments/s2b_sim_faults.py)", "",
         "Nominal charges (share of policies with a fast-step limit, alarms):", "", nomt.to_markdown(), "",
         "Detection (credited against the nominal charge of the same policy and regime; runs whose fault never "
         "activated, e.g. U6 when no fast step reaches the limit, are left out):", "", T.to_markdown(), "",
         "Uniform crediting (review r2): every monitor scored only on the policies whose nominal charge it does not "
         "flag; *_n is that number of policies:", "", U.to_markdown(), "",
         "First STL clause:", "", cl.to_frame().to_markdown()]
    open(os.path.join(ROOT, "results/S2B_SIM_FAULTS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise(pd.read_csv(os.path.join(ROOT, "results/s2b_runs.csv.gz")))
    else:
        main()
