"""Fresh red team v4 #4 (T2 masking) and #5 (R2 aged cycles), 2026-11-15.

For each of the 105 fault-study cells (observable two-step policy, C1 > 1.05C) and cycles 50, 300 and 600 where they
exist, the faults of fault_injection.py (F1a-F9, F2B_EXACT) plus a C2-level fault (F10a / F10b: step-2 plateau current
x 0.92 / x 1.08; samples at the voltage limit unchanged) are injected into the recorded charge. Each edited charge is
checked by
  PROTO    the declared-protocol automaton; credited for (obligation, step) pairs absent from the unedited charge;
           conclusive = an obligation other than startInconclusive
  CAT      the decision table (categories.categorise, POSTLIMIT=1) on the edited charge
  BMS, STATIC, QS3   per-sample baselines, credited only if the unedited charge has no alarm
and the switch sweep (F2a, F2b exact) at shifts 0.5-5 % gives the in-band alarm rate at each age.
Masking subset (#4): unedited cycles whose first voltage-limit event (vlim or cut plateau) lies in step 1.
Output: results/aged_faults.json, results/AGED_FAULTS.md; per-cell cache experiments/out/aged_faults/<batch>_<cell>.pkl
usage: F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/rf_aged_faults.py [--workers 4]"""
import collections, json, os, pickle, sys
from multiprocessing import Pool
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import categories as C
import declared_protocol as D
import e1_qstatic as E
import fault_injection as FI
import v4_switch_sweep as SW
CYCLES = (50, 300, 600)
FAULTS = FI.FAULTS + ["F10a", "F10b"]
SHIFTS = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0]
CDIR = os.path.join(ROOT, "experiments/out/aged_faults")
E.TRANSIENT_S = 3.0


def inject(f, C1, Q1, C2, t, V, I, T):
    if f in ("F10a", "F10b"):
        t, V, I, T = t.copy(), V.copy(), I.copy(), T.copy()
        ts = 60.0 * t
        q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
        s2 = (q > Q1 + 0.3) & (q < 79.7) & (np.abs(I - C2) <= FI.TOL * C2 + 0.1) & (V < 3.59)
        if not s2.any():
            raise IndexError
        I[s2] *= 0.92 if f == "F10a" else 1.08
        return (t, V, I, T), ts[np.flatnonzero(s2)[0]]
    return FI.inject(f, C1, Q1, C2, t, V, I, T)


def check(n, tr, C1, Q1, C2):
    dsp = D.declared(C1, Q1, C2)
    head = D.head_lines(dsp)
    m = C.CatMonitor(n)
    for x in zip(*tr):
        m.update(*map(float, x))
    if m.signals is None:
        m._finish(60.0 * float(tr[0][-1]))
    lines = head + m.out
    ts = [None] * len(head) + m.out_ts
    ref, _ = D.protocol_automaton(lines)
    hits = []
    for p, ix in ref.items():
        if p == "fastStepNotVoltageLimited":
            continue
        for i in ix:
            e = lines[i - 1]
            hits.append((p, e[1] if len(e) > 1 else None, ts[i - 1]))
    cat, _ = C.categorise(lines, ref, dsp, {n: m.cuts} if m.cuts else {})
    vsteps = [e[1] for e in m.out if e[0] == "vlim"] + [c["k"] for c in m.cuts]
    return hits, cat.get(n), (min(vsteps) if vsteps else None)


def job(r):
    fn = os.path.join(CDIR, f"{r['batch']}_{r['cell']}.pkl")
    if os.path.exists(fn):
        return pickle.load(open(fn, "rb"))
    C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
    z = np.load(os.path.join(ROOT, "data/processed", r["batch"], f"cell{int(r['cell']):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"]); Z = {k: z[k] for k in "tVIT"}
    rows = []
    for n in CYCLES:
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [Z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        raw = [x[FI.charge_window(*raw)] for x in raw]
        bh, bcat, bstep = check(n, raw, C1, Q1, C2)
        bkeys = {(p, s) for p, s, _ in bh}
        bb, bs, bq = (FI.run_bms(C1, C2, *raw) is not None, FI.run_static(C1, C2, *raw) is not None,
                      E.run_qstatic(C1, Q1, C2, *raw) is not None)
        base = {"batch": r["batch"], "cell": int(r["cell"]), "policy": r["policy"], "cycle": n,
                "base_cat": bcat[0] if bcat else "conforming", "base_cause": bcat[1] if bcat else None,
                "base_vlim_step": bstep, "base_proto": bool(bh), "base_bms": bb, "base_static": bs, "base_qs3": bq}
        runs = [(f, None, lambda f=f: inject(f, C1, Q1, C2, *raw)) for f in FAULTS]
        runs += [("S_F2a", s, lambda s=s: FI.inject("F2a", C1, Q1, C2, *raw, mag=s)) for s in SHIFTS]
        runs += [("S_F2b", s, lambda s=s: SW.f2b_exact(C1, Q1, C2, *raw, s)) for s in SHIFTS]
        for f, mag, fnc in runs:
            try:
                ed, t0 = fnc()
            except IndexError:
                continue
            h, cat, _ = check(n, ed, C1, Q1, C2)
            new = [(p, s, t) for p, s, t in h if (p, s) not in bkeys]
            conc = [x for x in new if x[0] != "startInconclusive"]
            rows.append({**base, "fault": f, "mag": mag, "PROTO": bool(new), "PROTO_conclusive": bool(conc),
                         "PROTO_delay": (min(t for _, _, t in conc) - t0) if conc else None,
                         "PROTO_obligations": sorted({p for p, _, _ in new}),
                         "cat": cat[0] if cat else "conforming", "cause": cat[1] if cat else None,
                         "BMS": FI.run_bms(C1, C2, *ed) is not None and not bb,
                         "STATIC": FI.run_static(C1, C2, *ed) is not None and not bs,
                         "QS3": E.run_qstatic(C1, Q1, C2, *ed) is not None and not bq})
        rows.append({**base, "fault": "none", "mag": None})
    pickle.dump(rows, open(fn, "wb"))
    return rows


def wil(k, n):
    import ci
    w = ci.wilson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{w[0]:.2f}, {w[1]:.2f}]" if n else "-"


def main():
    assert D.DEADLINE_FIX and C.POSTLIMIT and FI.F2B_EXACT, "run with F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1"
    os.makedirs(CDIR, exist_ok=True)
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = [x for x in d[["batch", "cell", "policy", "C1", "Q1", "C2"]].to_dict("records")
            if abs(x["C1"] - x["C2"]) > 1e-9 and D.observable(x["C1"], x["C2"]) and x["C1"] > 1.05]
    allr = []
    with Pool(w) as p:
        for k, x in enumerate(p.imap_unordered(job, rows)):
            allr += x; print(f"{k + 1}/{len(rows)}", flush=True)
    R = pd.DataFrame(allr)
    B = R[R.fault == "none"]
    F = R[~R.fault.isin(["none"]) & ~R.fault.str.startswith("S_")]
    S = R[R.fault.str.startswith("S_")]
    L = ["# Faults at cycles 50, 300, 600 and masking after a step-1 taper (experiments/rf_aged_faults.py)", "",
         "F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1. Detection credited against the unedited charge; k/n with Wilson 95 % intervals.", ""]
    res = {"base": {}, "faults": {}, "sweep": {}, "masking": {}}
    # unedited charges
    tb = []
    for n, g in B.groupby("cycle"):
        c = g.base_cat.value_counts().to_dict()
        tb.append({"cycle": n, "charges": len(g), **{k: c.get(k, 0) for k in ("conforming", "taper", "deviation", "insufficient")},
                   "proto_any": int(g.base_proto.sum()), "bms": int(g.base_bms.sum()), "static": int(g.base_static.sum()),
                   "qs3": int(g.base_qs3.sum()), "step1_limit": int((g.base_vlim_step == 1).sum())})
    res["base"] = tb
    L += ["## Unedited charges", "", pd.DataFrame(tb).to_markdown(index=False), ""]
    # detection by fault and cycle
    tf = []
    for (f, n), g in F.groupby(["fault", "cycle"]):
        k = len(g)
        cats = g.cat.value_counts().to_dict()
        tf.append({"fault": f, "cycle": n, "n": k, "PROTO_conclusive": wil(int(g.PROTO_conclusive.sum()), k),
                   "PROTO_any": int(g.PROTO.sum()), "QS3": wil(int(g.QS3.sum()), k), "STATIC": int(g.STATIC.sum()),
                   "BMS": int(g.BMS.sum()), "cat_deviation": cats.get("deviation", 0), "cat_insufficient": cats.get("insufficient", 0),
                   "cat_taper": cats.get("taper", 0), "cat_conforming": cats.get("conforming", 0),
                   "delay_med_s": round(float(g.PROTO_delay.dropna().median()), 1) if g.PROTO_delay.notna().any() else None})
    res["faults"] = tf
    L += ["## Detection by fault and cycle (cat_* = decision-table category of the edited charge)", "",
          pd.DataFrame(tf).to_markdown(index=False), ""]
    # sweep: in-band alarms and detection
    ts_ = []
    for (f, n, m), g in S.groupby(["fault", "cycle", "mag"]):
        ts_.append({"fault": f[2:], "cycle": n, "shift": m, "n": len(g), "PROTO_conclusive": wil(int(g.PROTO_conclusive.sum()), len(g)),
                    "PROTO_any": wil(int(g.PROTO.sum()), len(g)), "QS3": wil(int(g.QS3.sum()), len(g)),
                    "cat_deviation": int((g.cat == "deviation").sum())})
    ib = []
    for (f, n), g in S[S.mag <= 2.0].groupby(["fault", "cycle"]):
        ib.append({"fault": f[2:], "cycle": n, "runs": len(g), "PROTO_conclusive": wil(int(g.PROTO_conclusive.sum()), len(g)),
                   "PROTO_any": wil(int(g.PROTO.sum()), len(g)), "QS3": wil(int(g.QS3.sum()), len(g)),
                   "deviation_category": wil(int(((g.cat == "deviation") & (g.base_cat != "deviation")).sum()), len(g))})
    res["sweep"] = ts_; res["in_band"] = ib
    L += ["## Switch sweep by cycle", "", pd.DataFrame(ts_).to_markdown(index=False), "",
          "## In-band shifts (<= 2 %) pooled: alarm rates", "", pd.DataFrame(ib).to_markdown(index=False), ""]
    # masking: base step-1 limit
    M = F[(F.base_vlim_step == 1) & F.fault.isin(["F2b", "F3", "F10a", "F10b", "F1a", "F1b"])]
    tm = []
    for (f, n), g in M.groupby(["fault", "cycle"]):
        cats = g.cat.value_counts().to_dict()
        newdev = int(((g.cat == "deviation") & (g.base_cat != "deviation")).sum())
        tm.append({"fault": f, "cycle": n, "n": len(g), "deviation (new)": wil(newdev, len(g)),
                   "insufficient": cats.get("insufficient", 0), "taper": cats.get("taper", 0),
                   "deviation": cats.get("deviation", 0), "conforming": cats.get("conforming", 0),
                   "PROTO_conclusive": wil(int(g.PROTO_conclusive.sum()), len(g)), "QS3": wil(int(g.QS3.sum()), len(g))})
    res["masking"] = tm
    L += ["## Masking: faults in charges whose first voltage-limit event is in step 1", "",
          "deviation (new) = edited charge is a deviation and the unedited charge was not.", "",
          pd.DataFrame(tm).to_markdown(index=False), ""]
    json.dump(res, open(os.path.join(ROOT, "results/aged_faults" + ".json"), "w"), indent=1, default=str)
    R.to_pickle(os.path.join(ROOT, "experiments/out/aged_faults_rows.pkl"))
    open(os.path.join(ROOT, "results/AGED_FAULTS" + ".md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
