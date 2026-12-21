"""Experiment 4b (2026-10-30, exploratory): confirmation time and sampling interval on the UConn one-step data.

Settings: confirmation time CONFIRM in {2, 4, 8, 12, 16} s x sampling interval DS in {1, 2, 5, 10} s (every DS-th
sample of the 1 Hz log, offset 0; faults are edited at 1 Hz and then subsampled, as telemetry would sample them).
Charges per file: every 10th charge (false alarms; the last charge of a file is excluded, it is cut off for the RPT)
and the fault charge of one_step.py (the first charge from the middle of the file with no PROTO alarm at 8 s, 1 Hz).
False alarms: non-derating groups. G6-G8 derated charges (CC level more than band(C) below the declaration) give
the detection rate of the real derating. Detection of a fault = a violation absent from the unedited charge at the
same setting. STATIC and BMS are evaluated at each sampling interval (they have no confirmation time).

Output: results/uconn_sweep.json, results/UCONN_SWEEP.md; per-file checkpoints in experiments/uconn/out_sweep/.
usage: .venv/bin/python experiments/uconn/sweep.py [--workers 10]
"""
import json
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import one_step as O

CONFIRM = [2.0, 4.0, 8.0, 12.0, 16.0]
DS = [1, 2, 5, 10]
EVERY = 10
OUT = os.path.join(HERE, "out_sweep")
DERATING = {"G6", "G7", "G8"}


def job(a):
    g, c, n, src, member, C_decl = a
    path = os.path.join(OUT, f"{c}_{n}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    ts, V, I, phase = O.load(src, member)
    first = phase == "First life"
    C = C_decl if first else O.SECOND_LIFE_C
    cs = O.charges(ts, V, I)
    rows, faults = [], []
    for k in list(range(0, len(cs) - 1, EVERY)):
        i, j = cs[k]
        lvl = O.cc_level(ts[i:j], V[i:j], I[i:j])
        for ds in DS:
            t1, V1, I1 = ts[i:j:ds], V[i:j:ds], I[i:j:ds]
            if len(t1) < 5:
                continue
            for cf in CONFIRM:
                rows.append({"group": g, "cell": c, "file": n, "phase": phase, "k": k, "ds": ds, "confirm": cf,
                             "derated": first and lvl < C - O.band(C),
                             "proto": [p for p, _ in O.proto(C, t1, V1, I1, cf)]})
            rows.append({"group": g, "cell": c, "file": n, "phase": phase, "k": k, "ds": ds, "confirm": None,
                         "derated": first and lvl < C - O.band(C), "proto": [],
                         "static": O.static(C, t1, V1, I1) is not None, "bms": O.bms(C, t1, V1, I1) is not None})
    if first and cs:
        k0 = len(cs) // 2
        ok = [k for k in list(range(k0, len(cs))) + list(range(k0)) if not O.proto(C, *(x[cs[k][0]:cs[k][1]] for x in (ts, V, I)))]
        if ok:
            i, j = cs[ok[0]]
            t0, V0, I0 = ts[i:j], V[i:j], I[i:j]
            for f in O.FAULTS:
                (t1, V1, I1), on = O.inject(f, C, t0, V0, I0)
                for ds in DS:
                    tb, Vb, Ib = t0[::ds], V0[::ds], I0[::ds]
                    te, Ve, Ie = t1[::ds], V1[::ds], I1[::ds]
                    for cf in CONFIRM:
                        base = {p for p, _ in O.proto(C, tb, Vb, Ib, cf)}
                        h = [(p, t) for p, t in O.proto(C, te, Ve, Ie, cf) if p not in base]
                        faults.append({"group": g, "cell": c, "file": n, "fault": f, "ds": ds, "confirm": cf,
                                       "det": bool(h), "delay": (h[0][1] - on) if h else None})
                    faults.append({"group": g, "cell": c, "file": n, "fault": f, "ds": ds, "confirm": None,
                                   "static": O.static(C, te, Ve, Ie) is not None and O.static(C, tb, Vb, Ib) is None,
                                   "bms": O.bms(C, te, Ve, Ie) is not None and O.bms(C, tb, Vb, Ib) is None})
    res = {"rows": rows, "faults": faults}
    pickle.dump(res, open(path, "wb"))
    return res


def report(res):
    r = pd.DataFrame([x for y in res for x in y["rows"]])
    f = pd.DataFrame([x for y in res for x in y["faults"]])
    r["alarm"] = r.proto.str.len() > 0
    p = r[r.confirm.notna()]
    nd = p[~p.group.isin(DERATING)]
    L = ["# Experiment 4b: confirmation time x sampling interval (UConn one-step groups)", "",
         "experiments/uconn/sweep.py; every 10th charge per file (last charge excluded) and the fault charges of one_step.py.", "",
         "## PROTO false alarms, non-derating groups (first + second life)", ""]
    t = nd.pivot_table(index="confirm", columns="ds", values="alarm", aggfunc="mean")
    n = nd[(nd.confirm == 8.0) & (nd.ds == 1)].shape[0]
    L += [f"charges per cell of the table: {n}", "", (100 * t).round(3).to_markdown(), ""]
    ob = nd[nd.alarm].explode("proto").groupby(["confirm", "ds", "proto"]).size().rename("charges")
    L += ["Alarms by obligation:", "", ob.to_frame().to_markdown(), ""]
    d = p[p.group.isin(DERATING) & p.derated]
    L += ["## Derated charges of G6-G8 flagged by PROTO (per cent)", "", f"derated charges: {d[(d.confirm == 8.0) & (d.ds == 1)].shape[0]}", "",
          (100 * d.pivot_table(index="confirm", columns="ds", values="alarm", aggfunc="mean")).round(1).to_markdown(), ""]
    s = r[r.confirm.isna() & ~r.group.isin(DERATING)]
    L += ["## Baselines, false alarms (per cent), non-derating groups", "",
          (100 * s.groupby("ds")[["static", "bms"]].mean()).round(3).to_markdown(), ""]
    pf = f[f.confirm.notna()]
    L += ["## Fault detection by PROTO (per cent)", ""]
    for ds in DS:
        x = pf[pf.ds == ds].pivot_table(index="fault", columns="confirm", values="det", aggfunc="mean")
        L += [f"Sampling interval {ds} s:", "", (100 * x).round(1).to_markdown(), ""]
    dl = pf[pf.det].groupby(["ds", "confirm"]).delay.median().unstack()
    L += ["Median delay over detected faults (s):", "", dl.round(1).to_markdown(), ""]
    bf = f[f.confirm.isna()]
    L += ["## Baselines, fault detection (per cent)", "",
          (100 * bf.pivot_table(index="fault", columns="ds", values="static", aggfunc="mean")).round(1).to_markdown(), "",
          "(STATIC above; BMS below)", "",
          (100 * bf.pivot_table(index="fault", columns="ds", values="bms", aggfunc="mean")).round(1).to_markdown(), ""]
    root = os.path.join(HERE, "..", "..")
    open(os.path.join(root, "results/UCONN_SWEEP.md"), "w").write("\n".join(L) + "\n")
    json.dump({"rows": r.to_dict("records"), "faults": f.to_dict("records")}, open(os.path.join(root, "results/uconn_sweep.json"), "w"))
    print("\n".join(L))


if __name__ == "__main__":
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    os.makedirs(OUT, exist_ok=True)
    fl = O.files()
    decl = O.declare(fl)
    jobs = [r + (decl[r[0]][1],) for r in fl]
    print(f"{len(jobs)} files", flush=True)
    res = []
    with Pool(workers) as p:
        for k, r in enumerate(p.imap_unordered(job, jobs)):
            res.append(r)
            if k % 50 == 0:
                print(f"{k + 1}/{len(jobs)}", flush=True)
    report(res)
