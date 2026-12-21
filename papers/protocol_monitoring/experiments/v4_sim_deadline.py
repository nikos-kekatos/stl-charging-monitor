"""Red team v4 (2026-11-14): protocol monitor on the simulator with the corrected deadline (DEADLINE_FIX=1).

Part S: the stored P1 traces (experiments/phys/out/traces{,_uncal}.npz, onsets from p1_jobs{,_uncal}) for the
command-level faults; credited as in P1 (new (obligation, step) pairs against the nominal charge; conclusive =
an obligation other than startInconclusive). False alarms: nominal charges with any verdict.
Part A: the attacks A1 (setpoint drift) and A2 (switch shift) of experiments/phys/p3_attacks.py, simulated again
with the same calls (A1 and A2 traces were not stored).
Output: results/v4_sim_deadline.json, results/V4_SIM_DEADLINE.md
usage: DEADLINE_FIX=1 .venv/bin/python experiments/v4_sim_deadline.py [--workers 8] [--no-attacks]
"""
import glob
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
sys.path.insert(0, os.path.join(HERE, "phys"))
import fault_injection as FI
from declared_protocol import DEADLINE_FIX


def stored(suf):
    Z = np.load(os.path.join(HERE, "phys", "out", f"traces{suf}.npz"))
    meta = {}
    for f in glob.glob(os.path.join(HERE, "phys", "out", f"p1_jobs{suf}", "*.pkl")):
        o, _ = pickle.load(open(f, "rb"))
        for x in o:
            meta[(x["policy"], x["variant"], x["fault"])] = x
    keys = sorted({k.rsplit("|", 1)[0] for k in Z.files})
    base, rows = {}, []
    for key in keys:
        pol, var, f = key.split("|")
        if f == "nominal":
            m = meta[(pol, int(var), f)]
            hits, _ = FI.run_proto(m["C1"], m["Q1"], m["C2"], *[Z[f"{key}|{c}"].astype(float) for c in "tVIT"])
            base[(pol, var)] = {(h["obligation"], h["step"]) for h in hits}
            rows.append({"policy": pol, "variant": int(var), "fault": f, "PROTO": bool(hits), "PROTO_conclusive":
                         any(h["obligation"] != "startInconclusive" for h in hits), "delay": None})
    for key in keys:
        pol, var, f = key.split("|")
        if f == "nominal":
            continue
        m = meta[(pol, int(var), f)]
        hits, _ = FI.run_proto(m["C1"], m["Q1"], m["C2"], *[Z[f"{key}|{c}"].astype(float) for c in "tVIT"])
        new = [h for h in hits if (h["obligation"], h["step"]) not in base[(pol, var)]]
        rows.append({"policy": pol, "variant": int(var), "fault": f, "PROTO": bool(new),
                     "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in new),
                     "delay": (new[0]["t"] - m["onset"]) if new else None})
    return pd.DataFrame(rows)


def attack_job(args):
    pol, var = args
    import sim_charge as S
    from p3_attacks import DRIFT, SHIFT
    C1, Q1, C2 = pol["C1"], pol["Q1"], pol["C2"]
    nom = S.simulate(C1, Q1, C2, None, variant=var, seed=var)
    bh, _ = FI.run_proto(C1, Q1, C2, *[nom[c] for c in "tVIT"])
    bk = {(h["obligation"], h["step"]) for h in bh}
    rows = [{"policy": pol["policy"], "variant": var, "attack": "nominal", "mag": 0.0, "PROTO": bool(bh),
             "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in bh)}]
    runs = [("A1", d, "F1b", 1.0 + d) for d in DRIFT] + [("A2", sg * s, f, s) for s in SHIFT for f, sg in (("F2a", -1), ("F2b", 1))]
    for a, mag, f, m in runs:
        tr = S.simulate(C1, Q1, C2, f, mag=m, variant=var, seed=var)
        hits, _ = FI.run_proto(C1, Q1, C2, *[tr[c] for c in "tVIT"])
        new = [h for h in hits if (h["obligation"], h["step"]) not in bk]
        rows.append({"policy": pol["policy"], "variant": var, "attack": a, "mag": mag, "PROTO": bool(new),
                     "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in new)})
    return rows


def main():
    assert DEADLINE_FIX, "run with DEADLINE_FIX=1"
    out, L = {}, ["# Simulator with the corrected deadline (experiments/v4_sim_deadline.py, DEADLINE_FIX=1)", ""]
    for suf, name in (("", "calibrated"), ("_uncal", "uncalibrated")):
        R = stored(suf)
        N, F = R[R.fault == "nominal"], R[R.fault != "nominal"]
        t = F.groupby("fault").agg(n=("policy", "size"), PROTO=("PROTO", "mean"), PROTO_conclusive=("PROTO_conclusive", "mean"),
                                   delay_med_s=("delay", "median"), delay_max_s=("delay", "max")).round(3)
        L += [f"## S. {name}: false alarms on nominal charges {int(N.PROTO.sum())} of {len(N)} "
              f"({N.PROTO.mean():.3f}); missed fault runs {int((~F.PROTO).sum())} of {len(F)}", "", t.to_markdown(), ""]
        out[name] = {"nominal": len(N), "false_alarms": int(N.PROTO.sum()), "missed": int((~F.PROTO).sum()),
                     "runs": len(F), "summary": t.reset_index().to_dict("records")}
    if "--no-attacks" not in sys.argv:
        from p1_phys_faults import policies, VARIANTS
        workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 8
        jobs = [(p, v) for p in policies() for v in VARIANTS]
        rows = []
        with Pool(workers) as pool:
            for k, o in enumerate(pool.imap_unordered(attack_job, jobs)):
                rows += o
                print(f"{k + 1}/{len(jobs)}", flush=True)
        A = pd.DataFrame(rows)
        t = A[A.attack != "nominal"].groupby(["attack", "mag"])[["PROTO", "PROTO_conclusive"]].mean().round(3)
        L += [f"## A. attacks A1, A2: nominal false alarms {int(A[A.attack == 'nominal'].PROTO.sum())} of "
              f"{int((A.attack == 'nominal').sum())}", "", t.to_markdown(), ""]
        out["attacks"] = {"table": t.reset_index().to_dict("records"), "rows": rows}
    json.dump(out, open(os.path.join(ROOT, "results/v4_sim_deadline.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "results/V4_SIM_DEADLINE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
