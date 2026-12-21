"""Fresh red team v4 #6 (R1, S6; 2026-11-15): detection against in-band alarm rate for the protocol monitor, the
stateless throughput-aware checker and a throughput-aware checker with one-sample memory, as the switching tolerance
of each method is varied.

Faults: cycle 50 of the 105 fault-study cells, F2a (early) and F2b (late, exact edited throughput) at shifts
0.5, 1, 1.5, 2 (inside the declared 2 % band: an alarm is an in-band alarm) and 2.5, 3, 4, 5 % (outside: detection).
Methods, each at method tolerance e in {1, 1.5, 2, 2.5, 3} % and credited only if the unedited charge has no alarm at e:
  PROTO_c  protocol monitor with EPS_Q = e, conclusive verdicts (startInconclusive not counted)
  PROTO_a  same, all verdicts
  QS1/QS3  stateless throughput-aware checker (e1_qstatic.run_qstatic, eps = e), run-length allowance 1 s / 3 s
  QM1/QM3  QS plus one-sample memory: at the first sample whose current lies in the band of a new declared level
           (C1 -> C2 or C2 -> 1C, ramp samples skipped, voltage-limit samples skipped), the throughput interval
           [q of the last sample at the old level, q of this sample] must meet [Q - e, Q + e]; else an alarm
Output: results/switch_curve.json, results/SWITCH_CURVE.md, results/switch_curve.dat (for a figure)
usage: F2B_EXACT=1 DEADLINE_FIX=1 .venv/bin/python experiments/rf_switch_curve.py [--workers 4]"""
import json, os, pickle, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import declared_protocol as D
import e1_qstatic as E
import fault_injection as FI
import v4_switch_sweep as SW
EPS = [1.0, 1.5, 2.0, 2.5, 3.0]
SHIFTS = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
CDIR = os.path.join(ROOT, "experiments/out/switch_curve")


def qmem(C1, Q1, C2, t, V, I, T, eps, hold):
    """One-sample-memory start test only (first alarm time or None). A new declared level counts once its samples
    have stayed in its band for `hold` seconds (the run-length allowance of the checker), so the ramp at the charge
    start does not count as a switch; the test uses the throughput at the first sample of that run."""
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    seq = [(C1, None), (C2, Q1), (1.0, D.END_FAST)]
    k, last_q, cand = 0, None, None
    for i in range(len(I)):
        if I[i] <= 0.05 or V[i] >= 3.59:          # ramps are filtered by the hold time, not by |dI|
            continue
        if abs(I[i] - seq[k][0]) <= E.band(seq[k][0]):
            last_q, cand = q[i], None; continue
        j = next((j for j in range(k + 1, len(seq)) if abs(I[i] - seq[j][0]) <= E.band(seq[j][0])), None)
        if j is None:
            cand = None; continue
        if cand is None or cand[0] != j:
            cand = (j, i)
        if ts[i] - ts[cand[1]] >= hold:
            i0 = cand[1]; Q = seq[j][1]
            lo = last_q if last_q is not None else q[i0]
            if not (lo <= Q + eps and q[i0] >= Q - eps):
                return float(ts[i])
            k, last_q, cand = j, q[i], None
    return None


def methods(C1, Q1, C2, tr, bkeys=None):
    out = {}
    for e in EPS:
        D.EPS_Q = e
        hits, _ = FI.run_proto(C1, Q1, C2, *tr)
        keys = {(h["obligation"], h["step"]) for h in hits}
        out[("PROTO_keys", e)] = keys
        for a in (1.0, 3.0):
            E.TRANSIENT_S = a
            qs = E.run_qstatic(C1, Q1, C2, *tr, eps=e) is not None
            out[(f"QS{a:g}", e)] = qs
            out[(f"QM{a:g}", e)] = qs or qmem(C1, Q1, C2, *tr, e, a) is not None
    D.EPS_Q = 2.0
    return out


def job(r):
    fn = os.path.join(CDIR, f"{r['batch']}_{r['cell']}.pkl")
    if os.path.exists(fn):
        return pickle.load(open(fn, "rb"))
    C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
    z = np.load(os.path.join(ROOT, "data/processed", r["batch"], f"cell{int(r['cell']):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    j = nos.index(FI.CYCLE)
    raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
    raw = [x[FI.charge_window(*raw)] for x in raw]
    base = methods(C1, Q1, C2, raw)
    rows = []
    for f in ("F2a", "F2b"):
        for s in SHIFTS:
            try:
                ed, _ = (FI.inject("F2a", C1, Q1, C2, *raw, mag=s) if f == "F2a" else SW.f2b_exact(C1, Q1, C2, *raw, s))
            except IndexError:
                continue
            m = methods(C1, Q1, C2, ed)
            row = {"batch": r["batch"], "cell": int(r["cell"]), "fault": f, "shift": s}
            for e in EPS:
                new = m[("PROTO_keys", e)] - base[("PROTO_keys", e)]
                row[f"PROTO_a@{e:g}"] = bool(new)
                row[f"PROTO_c@{e:g}"] = any(o_ != "startInconclusive" for o_, _ in new)
                for nm in ("QS1", "QS3", "QM1", "QM3"):
                    row[f"{nm}@{e:g}"] = bool(m[(nm, e)] and not base[(nm, e)])
            rows.append(row)
    res = {"rows": rows, "base": {f"{k[0]}@{k[1]:g}": (bool(v) if not isinstance(v, set) else bool(v)) for k, v in base.items()}}
    pickle.dump(res, open(fn, "wb"))
    return res


def main():
    assert FI.F2B_EXACT and D.DEADLINE_FIX
    os.makedirs(CDIR, exist_ok=True)
    import ci
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = [x for x in d[["batch", "cell", "policy", "C1", "Q1", "C2"]].to_dict("records")
            if abs(x["C1"] - x["C2"]) > 1e-9 and D.observable(x["C1"], x["C2"]) and x["C1"] > 1.05]
    allr, bases = [], []
    with Pool(w) as p:
        for k, x in enumerate(p.imap_unordered(job, rows)):
            allr += x["rows"]; bases.append(x["base"]); print(f"{k + 1}/{len(rows)}", flush=True)
    R = pd.DataFrame(allr); B = pd.DataFrame(bases)
    curve = []
    for f in ("F2a", "F2b"):
        g = R[R.fault == f]
        inb, out_ = g[g["shift"] <= 2.0], g[g["shift"] > 2.0]
        for nm in ("PROTO_c", "PROTO_a", "QS1", "QS3", "QM1", "QM3"):
            for e in EPS:
                c = f"{nm}@{e:g}"
                ka, na = int(inb[c].sum()), len(inb); kd, nd = int(out_[c].sum()), len(out_)
                k25 = int(g[g["shift"] == 2.5][c].sum()); n25 = int((g["shift"] == 2.5).sum())
                curve.append({"fault": f, "method": nm, "eps": e, "inband_alarm": round(ka / na, 3), "inband_k": f"{ka}/{na}",
                              "inband_ci": [round(x, 3) for x in ci.wilson(ka, na)],
                              "detect_out": round(kd / nd, 3), "detect_k": f"{kd}/{nd}", "detect_ci": [round(x, 3) for x in ci.wilson(kd, nd)],
                              "detect_2.5": f"{k25}/{n25}",
                              "unedited_alarm": round(float(B[f"{nm.replace('PROTO_c', 'PROTO_keys').replace('PROTO_a', 'PROTO_keys')}@{e:g}"].mean()), 3)})
    C = pd.DataFrame(curve)
    by = R.groupby(["fault", "shift"])[[c for c in R.columns if "@2" in c and "@2.5" not in c]].mean().round(3)
    L = ["# Detection vs in-band alarms as the switching tolerance varies (experiments/rf_switch_curve.py)", "",
         "cycle 50, 105 cells; in band = shifts 0.5-2 % (declared tolerance 2 %), out = 2.5-5 %; credited against the unedited charge.",
         "unedited_alarm for PROTO = share of unedited charges with any verdict at that tolerance.", "",
         C.to_markdown(index=False), "", "## Per shift at tolerance 2 %", "", by.to_markdown(), ""]
    json.dump({"curve": curve, "per_shift_eps2": by.reset_index().to_dict("records")},
              open(os.path.join(ROOT, "results/switch_curve.json"), "w"), indent=1)
    C[["fault", "method", "eps", "inband_alarm", "detect_out"]].to_csv(os.path.join(ROOT, "results/switch_curve.dat"), sep=" ", index=False)
    open(os.path.join(ROOT, "results/SWITCH_CURVE.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
