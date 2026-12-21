"""Experiment P1 (2026-10-29, exploratory): command-level faults on physics-simulated charges.

For each of the 61 observable two-step policies with C1 > 1.05C, three simulated cells (PyBaMM SPMe, Prada2013
LFP parameters, variant 0 nominal and variants 1-2 with perturbed thicknesses, particle radii and contact
resistance) are charged by the declared protocol and by seven faulty chargers (F1a/F1b level, F2a/F2b switch,
F3 skipped step, F4 swapped order, F6 inserted plateau; same sizes as experiments/fault_injection.py), with the
charger's voltage limit and taper inside the simulation (sim_charge.py). The BMS, static and protocol monitors of
fault_injection.py run on each trace; a fault is credited only with violations absent from the nominal charge of
the same simulated cell, and false alarms are counted on the nominal charges.
Output: results/phys_faults.json, results/PHYS_FAULTS.md, experiments/phys/out/traces.npz (all traces).
usage: .venv/bin/python experiments/phys/p1_phys_faults.py [--workers 10]
"""
import json
import os
import sys
import pickle
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))

FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F6"]
VARIANTS = [0, 1, 2]


def policies():
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    e = d[(abs(d.C1 - d.C2) > 1e-9) & (d.C1 > 1.05)]
    e = e[[observable(a, b) for a, b in zip(e.C1, e.C2)]]
    return e.drop_duplicates(["C1", "Q1", "C2"])[["policy", "C1", "Q1", "C2"]].to_dict("records")


def onset_s(f, C1, Q1, C2, tr):
    """True onset of the deviation from the declared protocol, from the simulated throughput."""
    ts, I = 60.0 * tr["t"], tr["I"]
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    first_on = ts[np.flatnonzero(I > 0.05)[0]]
    if f in ("F1a", "F1b", "F4"):
        return float(first_on)
    if f in ("F2b", "F3"):
        return float(ts[np.flatnonzero(q >= Q1)[0]])
    if f == "F2a":
        return float(ts[np.flatnonzero(q >= Q1 - 5.0)[0]])
    if f == "F6":
        return float(tr["onset"])          # charger time of the inserted plateau, in s
    raise ValueError(f)


def job(args):
    pol, var = args
    import sim_charge as S
    if UNCAL:
        S.SCALE.clear()
    import fault_injection as FI
    C1, Q1, C2 = pol["C1"], pol["Q1"], pol["C2"]
    out, traces = [], {}
    nom = S.simulate(C1, Q1, C2, None, variant=var, seed=var)
    raw = [nom[k] for k in "tVIT"]
    traces[(pol["policy"], var, "nominal")] = raw
    bh, bvl = FI.run_proto(C1, Q1, C2, *raw)
    base_keys = {(h["obligation"], h["step"]) for h in bh}
    base = {"BMS": FI.run_bms(C1, C2, *raw) is not None, "STATIC": FI.run_static(C1, C2, *raw) is not None,
            "PROTO": bool(bh), "PROTO_obligations": sorted({h["obligation"] for h in bh}),
            "vlim": bool(bvl)}
    out.append({"policy": pol["policy"], "C1": C1, "Q1": Q1, "C2": C2, "variant": var, "fault": "nominal", **base,
                "end_state": nom["end_state"]})
    for f in FAULTS:
        tr = S.simulate(C1, Q1, C2, f, variant=var, seed=var)
        r = [tr[k] for k in "tVIT"]
        traces[(pol["policy"], var, f)] = r
        t0 = onset_s(f, C1, Q1, C2, tr)
        hits, vl = FI.run_proto(C1, Q1, C2, *r)
        new = [h for h in hits if (h["obligation"], h["step"]) not in base_keys]
        bms, sta = FI.run_bms(C1, C2, *r), FI.run_static(C1, C2, *r)
        ts = 60.0 * r[0]
        dts = np.diff(ts[(r[2] > 1.05)])
        near = np.diff(ts[(ts >= t0 - 60.0) & (ts <= t0 + 8.0 + 60.0)])
        out.append({"policy": pol["policy"], "C1": C1, "Q1": Q1, "C2": C2, "variant": var, "fault": f, "onset": t0,
                    "BMS": bms is not None and not base["BMS"], "STATIC": sta is not None and not base["STATIC"],
                    "PROTO": bool(new), "PROTO_delay": None if not new else new[0]["t"] - t0,
                    "PROTO_obligations": sorted({h["obligation"] for h in new}),
                    "PROTO_first": new[0]["obligation"] if new else None,
                    "PROTO_expected": bool({h["obligation"] for h in new} & FI.EXPECTED[f]),
                    "STATIC_delay": None if sta is None else sta - t0,
                    "local_sampling_max_s": float(near[near < 60].max()) if (near < 60).any() else float(dts.max()),
                    "vlim_new": bool(vl) and not base["vlim"], "vlim": bool(vl), "end_state": tr["end_state"]})
    return out, traces


UNCAL = "--uncalibrated" in sys.argv                     # stress test: Prada2013 as published (sim_charge.SCALE = {})
SUF = "_uncal" if UNCAL else ""


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    P = policies()
    jobs = [(p, v) for p in P for v in VARIANTS]
    rows, traces = [], {}
    ckpt = os.path.join(HERE, "out", "p1_jobs" + SUF)             # one pickle per finished job, so a rerun resumes
    os.makedirs(ckpt, exist_ok=True)
    name = lambda j: os.path.join(ckpt, f"{j[0]['policy']}_v{j[1]}.pkl".replace("/", "_"))
    todo = [j for j in jobs if not os.path.exists(name(j))]
    for j in jobs:
        if j not in todo:
            o, tr = pickle.load(open(name(j), "rb")); rows += o; traces.update(tr)
    print(f"resuming: {len(jobs) - len(todo)} of {len(jobs)} jobs already done", flush=True)
    with Pool(workers) as pool:
        for k, ((o, tr), j) in enumerate(zip(pool.imap(job, todo), todo)):
            pickle.dump((o, tr), open(name(j) + ".tmp", "wb")); os.replace(name(j) + ".tmp", name(j))
            rows += o; traces.update(tr)
            print(f"{len(jobs) - len(todo) + k + 1}/{len(jobs)} {o[0]['policy']} v{o[0]['variant']}", flush=True)
    R = pd.DataFrame(rows)
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
    np.savez_compressed(os.path.join(HERE, "out", f"traces{SUF}.npz"),
                        **{f"{a}|{b}|{c}|{k}": x for (a, b, c), arr in traces.items() for k, x in zip("tVIT", arr)})
    N = R[R.fault == "nominal"]; F = R[R.fault != "nominal"]
    fa = {m: float(N[m].mean()) for m in ("BMS", "STATIC", "PROTO")}
    summ = F.groupby("fault").agg(n=("policy", "size"), BMS=("BMS", "mean"), STATIC=("STATIC", "mean"),
                                  PROTO=("PROTO", "mean"), PROTO_expected=("PROTO_expected", "mean"),
                                  delay_med_s=("PROTO_delay", "median"), delay_max_s=("PROTO_delay", "max"),
                                  vlim_new=("vlim_new", "mean")).round(3)
    conf = F[F.fault.isin(["F1a", "F1b", "F2a", "F4"]) & F.PROTO]
    bound = float((conf.PROTO_delay <= 8.0 + conf.local_sampling_max_s + 1e-6).mean()) if len(conf) else None
    first = F[F.PROTO].groupby("fault").PROTO_first.agg(lambda x: x.value_counts().to_dict()).to_dict()
    missed = F[~F.PROTO][["policy", "variant", "fault", "vlim"]].to_dict("records")
    out = {"policies": len(P), "variants": VARIANTS, "runs": int(len(F)), "nominal_runs": int(len(N)),
           "false_alarm_nominal": fa, "nominal_PROTO_obligations": N.PROTO_obligations.explode().value_counts().to_dict(),
           "summary": summ.reset_index().to_dict("records"), "confirmation_delay_bound_holds_local_dt": bound,
           "first_new_obligation_by_fault": first, "missed": missed, "runs_detail": rows}
    json.dump(out, open(os.path.join(ROOT, f"results/phys_faults{SUF}.json"), "w"), indent=1, default=str)
    L = ["# P1: command-level faults on physics-simulated charges (experiments/phys/p1_phys_faults.py)", "",
         f"{len(P)} policies x {len(VARIANTS)} simulated cells; {len(F)} fault runs, {len(N)} nominal charges", "",
         f"False alarms on nominal charges: {fa}", f"Nominal PROTO obligations: {out['nominal_PROTO_obligations']}", "",
         summ.to_markdown(), "", f"Delay <= 8 s + local sampling interval (F1a, F1b, F2a, F4): {bound}",
         f"First new obligation by fault: {first}", f"Missed by PROTO: {len(missed)}"]
    open(os.path.join(ROOT, f"results/PHYS_FAULTS{SUF}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
