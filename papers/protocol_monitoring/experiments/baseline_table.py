"""Checker baseline through the same decision table (steelman round 1, 2026-11-16; internal critiques A MAJOR 3, B MAJOR 3).

Baseline QMT: the throughput-aware per-sample checker with one-sample memory (QM1 of experiments/rf_switch_curve.py:
e1_qstatic windows and level bands, run-length allowance 1 s, plus the one-sample-memory switch test, generalised to
N steps; adjacent levels that are equal or not observable are merged), given the same information as the automaton
(declared levels, switches, end of the fast steps, bands eps = 2 %, the limit threshold VMAX - DV_TRIG = 3.5945 V and
the 60 s gap rule) and fed into a decision table of the same shape as categories.categorise:
  1. first checker alarm before the first fast-phase sample at or above 3.5945 V (or no such sample): deviation
  2. first alarm after it: insufficient evidence (verdict after the limit)
  3. no alarm, a sampling gap above 60 s: insufficient evidence
  4. no alarm, a fast-phase sample at or above 3.5945 V: protective taper
  5. otherwise: no finding.
The checker skips samples at or above 3.59 V and samples next to a current jump above 0.2C (as e1_qstatic).
The automaton categories are read from the cached runs of the paper (experiments/out/categories_cache_99999_dl_pl.pkl,
attia_categories/, hust_categories/; Q_SRC=int).

Part C (categories): every charge of the Severson cells other than the four 4.36C cells, of the Attia batch and of
the HUST batch: crosstab automaton x QMT, agreement, Cohen's kappa, McNemar (exact) on "deviation" and on "finding".
Part F (faults, Severson cycle 50, the 105 fault-study cells): F1a, F1b, F2a, F2b, F3, F4, F6 (fault_injection
defaults; F2B_EXACT as configured). Detection: automaton = a new (obligation, step) pair against the unedited charge;
QMT = an alarm on the edited charge when the unedited charge has none. Root cause: the first new finding names the
injected step and kind (level: F1a, F1b, F4 step 1, F6 step 1; switch into step 2: F2a, F2b; F3: step 2, either kind).
Automaton kinds: levelDeclared, levelConfirmed, noExtraStep = level; startInBand, startInconclusive, switchDeadline,
tailBeforeCv = switch. QMT kinds: alarm sample at a level of another declared step = switch (into the later of the two
steps); otherwise level of the step whose window holds the sample; qmem alarm = switch. McNemar (exact) per fault and
a policy-clustered bootstrap (2,000 resamples) of the detection difference.
Output: results/BASELINE_TABLE.md, results/baseline_table.json; per-cell cache experiments/out/baseline_table/
usage: F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/baseline_table.py [--workers 4] [--part C|F]
"""
import glob
import json
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import abstraction_causal as A
import fault_injection as FI
from declared_protocol import EPS_Q, LEVEL_TOL_ABS, LEVEL_TOL_REL, observable

CDIR = os.path.join(ROOT, "experiments/out/baseline_table")
ALLOW, HOLD = 1.0, 1.0
VTRIG = A.VMAX - A.DV_TRIG
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F6"]
TRUTH = {"F1a": (1, "level"), "F1b": (1, "level"), "F2a": (2, "switch"), "F2b": (2, "switch"), "F3": (2, "switch")}
# F4 (order swapped) and F6 (inserted plateau) have no single correct name (a swapped order is also an early switch;
# an inserted plateau is also an extra step), so root cause is scored only for F1a, F1b, F2a, F2b, F3.
KIND = {"levelDeclared": "level", "levelConfirmed": "level", "noExtraStep": "level", "startInBand": "switch",
        "startInconclusive": "switch", "switchDeadline": "switch", "tailBeforeCv": "switch"}


def band(C):
    return max(LEVEL_TOL_REL * C, LEVEL_TOL_ABS)


def plan(levels, switches):
    """Merge adjacent fast steps whose levels are equal or whose switch is not observable (as declared_n does for
    the automaton): groups of levels with the start throughput of their first member."""
    groups = [[[levels[0]], None]]
    for k in range(1, len(levels)):
        if abs(levels[k] - levels[k - 1]) < 1e-9 or not observable(levels[k - 1], levels[k]):
            groups[-1][0].append(levels[k])
        else:
            groups.append([[levels[k]], switches[k - 1]])
    return groups


def qmt(levels, switches, end, t, V, I, eps=EPS_Q):
    """First alarm of the checker with one-sample memory: (time s, step, kind) or None; also the gap flag and the
    time of the first fast-phase sample at or above VTRIG."""
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    G = plan(levels, switches)
    starts = [0.0] + [g[1] for g in G[1:]] + [end]
    n = len(G)
    seq = G + [[[1.0], end]]
    inb = lambda x, grp: any(abs(x - L) <= band(L) for L in grp)
    # per-sample windows (as e1_qstatic.run_qstatic_n, on the merged plan)
    ok = (I <= 0.05) | (V >= 3.59)
    dI = np.abs(np.diff(I, prepend=I[0])); dIn = np.abs(np.diff(I, append=I[-1]))
    ok |= (dI > 0.2) | (dIn > 0.2)
    win = []
    for k in range(n):
        lo = -np.inf if k == 0 else starts[k] - eps
        hi = starts[k + 1] + eps
        m = (q >= lo) & ((q < hi) if (k == 0 and n > 1) else (q <= hi))
        win.append(m)
        for L in G[k][0]:
            ok |= m & (np.abs(I - L) <= band(L))
    mt = q >= end - eps
    ok |= mt & (np.abs(I - 1.0) <= band(1.0))
    bad = ~ok
    alarm = None
    i = 0
    N = len(I)
    while i < N:
        if bad[i]:
            k = i
            while k + 1 < N and bad[k + 1]:
                k += 1
            if ts[k] - ts[i] >= ALLOW:
                c = next(j for j in range(i, k + 1) if ts[j] - ts[i] >= ALLOW)
                own = next((s for s in range(n) if starts[s] <= q[c] < starts[s + 1]), n)  # n = tail
                other = next((s for s in range(n + 1) if s != own and inb(I[c], seq[s][0])), None)
                if other is not None:
                    alarm = (float(ts[min(c + 1, N - 1)]), max(own, other) + 1, "switch")
                else:
                    alarm = (float(ts[min(c + 1, N - 1)]), own + 1, "level")
                break
            i = k + 1
        else:
            i += 1
    # one-sample memory (rf_switch_curve.qmem generalised)
    kk, last_q, cand = 0, None, None
    for i in range(N):
        if alarm is not None and ts[i] >= alarm[0]:
            break
        if I[i] <= 0.05 or V[i] >= 3.59:
            continue
        if inb(I[i], seq[kk][0]):
            last_q, cand = q[i], None
            continue
        j = next((j for j in range(kk + 1, len(seq)) if inb(I[i], seq[j][0])), None)
        if j is None:
            cand = None
            continue
        if cand is None or cand[0] != j:
            cand = (j, i)
        if ts[i] - ts[cand[1]] >= HOLD:
            i0 = cand[1]; Q = seq[j][1]
            lo = last_q if last_q is not None else q[i0]
            if not (lo <= Q + eps and q[i0] >= Q - eps):
                alarm = (float(ts[i]), j + 1, "switch")
                break
            kk, last_q, cand = j, q[i], None
    gap = bool((np.diff(ts) > A.GAP_S).any())
    fv = np.flatnonzero((V >= VTRIG) & (q < end + eps) & (I > 1.05))
    tl = float(ts[fv[0]]) if fv.size else None
    return alarm, gap, tl


def table(alarm, gap, tl):
    if alarm is not None and (tl is None or alarm[0] < tl):
        return "deviation"
    if alarm is not None:
        return "insufficient"
    if gap:
        return "insufficient"
    if tl is not None:
        return "taper"
    return "none"


# ---------------------------------------------------------------- part C
def cells():
    out = []
    S = pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
    for c in S:
        if (c["batch"], int(c["cell"])) in EXCL:
            continue
        lv, sw = ([c["C1"]], []) if abs(c["C1"] - c["C2"]) < 1e-9 else ([c["C1"], c["C2"]], [c["Q1"]])
        out.append({"dataset": "Severson", "key": f"{c['batch']}_{int(c['cell'])}", "npz": os.path.join(
            ROOT, "data/processed", c["batch"], f"cell{int(c['cell']):03d}.npz"), "levels": lv, "switches": sw,
            "end": 80.0, "cycles": [int(n) for n in c["cycles"] if n >= 1], "cat": c["cat"], "policy": c["policy"]})
    for ds, cdir, ddir, end in (("Attia", "attia_categories", "data/processed_attia/2019-01-24", 80.0),
                                ("HUST", "hust_categories", "data/processed_hust/hust", 78.0)):
        for f in sorted(glob.glob(os.path.join(ROOT, "experiments/out", cdir, "cell*.pkl"))):
            o = pickle.load(open(f, "rb"))
            life = int(o["cycle_life"])
            out.append({"dataset": ds, "key": f"{ds}_{int(o['cell'])}", "npz": os.path.join(
                ROOT, ddir, f"cell{int(o['cell']):03d}.npz"), "levels": list(o["levels"]), "switches": list(o["switches"]),
                "end": end, "cycles": [int(n) for n in o["cycles"] if 1 <= n <= life], "cat": o["cat"], "policy": o["policy"]})
    return out


def job_c(c):
    fn = os.path.join(CDIR, f"C_{c['key']}.pkl")
    if os.path.exists(fn):
        return pickle.load(open(fn, "rb"))
    z = np.load(c["npz"])
    o, nos = z["offsets"], list(z["cycle_no"])
    pos = {int(n): j for j, n in enumerate(nos)}
    rows = []
    for n in c["cycles"]:
        if n not in pos:
            continue
        j = pos[n]
        t, V, I = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVI")
        if not (I > 0.05).any():
            continue
        w = FI.charge_window(t, V, I, None)
        t, V, I = t[w], V[w], I[w]
        alarm, gap, tl = qmt(c["levels"], c["switches"], c["end"], t, V, I)
        a = c["cat"].get(n)
        rows.append({"dataset": c["dataset"], "cell": c["key"], "policy": c["policy"], "cycle": n,
                     "auto": a[0] if a else "none", "qmt": table(alarm, gap, tl)})
    pickle.dump(rows, open(fn, "wb"))
    return rows


def mcnemar(a, b):
    from scipy.stats import binomtest
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    n01, n10 = int((~a & b).sum()), int((a & ~b).sum())
    p = binomtest(n10, n01 + n10, 0.5).pvalue if n01 + n10 else 1.0
    return n10, n01, p


def kappa(a, b):
    a, b = np.asarray(a), np.asarray(b)
    cats = sorted(set(a) | set(b))
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return (po - pe) / (1 - pe) if pe < 1 else np.nan


# ---------------------------------------------------------------- part F
def first_auto(new):
    """Step and kind of the first new finding. switchDeadline carries the throughput tick (deci-%) of the missed
    deadline, not a step: a tick below 800 is the switch into step 2, otherwise the switch into the tail (step 3)."""
    conc = [h for h in new if h["obligation"] != "startInconclusive"] or new
    h = min(conc, key=lambda h: h["t"] if h["t"] is not None else 1e18)
    st = h["step"]
    if h["obligation"] == "switchDeadline":
        st = 2 if (st is not None and st < 800) else 3
    return st, KIND.get(h["obligation"], "other"), h["obligation"]


def job_f(r):
    fn = os.path.join(CDIR, f"F_{r['batch']}_{r['cell']}.pkl")
    if os.path.exists(fn):
        return pickle.load(open(fn, "rb"))
    C1, Q1, C2 = r["C1"], r["Q1"], r["C2"]
    z = np.load(os.path.join(ROOT, "data/processed", r["batch"], f"cell{int(r['cell']):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    j = nos.index(FI.CYCLE)
    raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
    raw = [x[FI.charge_window(*raw)] for x in raw]
    bh, _ = FI.run_proto(C1, Q1, C2, *raw)
    bkeys = {(h["obligation"], h["step"]) for h in bh}
    ba, _, _ = qmt([C1, C2], [Q1], 80.0, raw[0], raw[1], raw[2])
    rows = []
    for f in FAULTS:
        try:
            ed, _ = FI.inject(f, C1, Q1, C2, *raw)
        except IndexError:
            continue
        hits, _ = FI.run_proto(C1, Q1, C2, *ed)
        new = [h for h in hits if (h["obligation"], h["step"]) not in bkeys]
        al, _, _ = qmt([C1, C2], [Q1], 80.0, ed[0], ed[1], ed[2])
        st, kd = TRUTH.get(f, (None, None))
        a_det = bool(new)
        b_det = al is not None and ba is None
        a_rc = b_rc = None
        a_first = b_first = None
        if a_det:
            s, k, ob = first_auto(new)
            a_first = f"{ob}@{s}"
            if st is not None:
                a_rc = bool((s == st) and (k == kd))
        if b_det:
            b_first = f"{al[2]}@{al[1]}"
            if st is not None:
                b_rc = bool((al[1] == st) and (al[2] == kd))
        rows.append({"batch": r["batch"], "cell": int(r["cell"]), "policy": r["policy"], "fault": f,
                     "auto_det": a_det, "qmt_det": b_det, "auto_rc": a_rc, "qmt_rc": b_rc,
                     "auto_first": a_first, "qmt_first": b_first,
                     "qmt_base_alarm": ba is not None})
    pickle.dump(rows, open(fn, "wb"))
    return rows


def boot(R, col_a, col_b, B=2000, seed=1):
    rng = np.random.default_rng(seed)
    pols = R.policy.unique()
    g = {p: R[R.policy == p] for p in pols}
    d = []
    for _ in range(B):
        s = pd.concat([g[p] for p in rng.choice(pols, len(pols))])
        d.append(s[col_a].mean() - s[col_b].mean())
    return np.percentile(d, [2.5, 97.5])


def main():
    os.makedirs(CDIR, exist_ok=True)
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    part = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "CF"
    out, L = {}, ["# Checker baseline through the same decision table (experiments/baseline_table.py)", "",
                  f"QMT = throughput-aware checker with one-sample memory (allowance {ALLOW:g} s, hold {HOLD:g} s, eps {EPS_Q:g} %), "
                  f"limit threshold {VTRIG:.4f} V, gap rule {A.GAP_S:g} s; automaton = cached paper runs.", ""]
    if "C" in part:
        with Pool(w) as p:
            R = pd.DataFrame([x for o in p.map(job_c, cells()) for x in o])
        R.to_csv(os.path.join(ROOT, "results/baseline_table_charges.csv.gz"), index=False)
        out["C"] = {}
        for ds, g in R.groupby("dataset", sort=False):
            ct = pd.crosstab(g.auto, g.qmt, margins=True)
            agree = float((g.auto == g.qmt).mean())
            k = kappa(g.auto, g.qmt)
            dv = mcnemar(g.auto == "deviation", g.qmt == "deviation")
            fd = mcnemar(g.auto.isin(["deviation", "insufficient"]), g.qmt.isin(["deviation", "insufficient"]))
            post = g[g.cycle > 100]
            sh = pd.DataFrame({"automaton": post.auto.value_counts(normalize=True),
                               "QMT": post.qmt.value_counts(normalize=True)}).fillna(0).round(4)
            out["C"][ds] = {"charges": len(g), "agree": agree, "kappa": k, "mcnemar_deviation": dv,
                            "mcnemar_finding": fd, "crosstab": ct.to_dict(), "shares_after_100": sh.to_dict()}
            L += [f"## {ds}: {len(g):,} charges; agreement {agree:.3f}; kappa {k:.3f}", "",
                  "rows: automaton, columns: QMT", "", ct.to_markdown(), "",
                  f"McNemar deviation (auto only / QMT only / p): {dv[0]} / {dv[1]} / {dv[2]:.3g}; "
                  f"finding: {fd[0]} / {fd[1]} / {fd[2]:.3g}", "", "Shares after cycle 100:", "", sh.to_markdown(), ""]
    if "F" in part:
        d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
        rs = [dict(batch=r.batch, cell=int(r.cell), policy=r.policy, C1=r.C1, Q1=r.Q1, C2=r.C2) for r in d.itertuples()
              if not (abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05)]
        with Pool(w) as p:
            F = pd.DataFrame([x for o in p.map(job_f, rs) for x in o])
        F.to_csv(os.path.join(ROOT, "results/baseline_table_faults.csv"), index=False)
        rows = []
        F["auto_ok"] = F.auto_det & (F.auto_rc == True)
        F["qmt_ok"] = F.qmt_det & (F.qmt_rc == True)
        for f, g in F.groupby("fault", sort=False):
            dt = mcnemar(g.auto_det, g.qmt_det)
            scored = f in TRUTH
            rc = mcnemar(g.auto_ok, g.qmt_ok) if scored else (0, 0, np.nan)
            rows.append({"fault": f, "n": len(g), "auto_det": g.auto_det.mean(), "qmt_det": g.qmt_det.mean(),
                         "det_p": dt[2], "auto_rc": g.auto_ok.mean() if scored else np.nan,
                         "qmt_rc": g.qmt_ok.mean() if scored else np.nan, "rc_p": rc[2],
                         "auto_first_mode": g.auto_first.mode().iat[0] if g.auto_first.notna().any() else None,
                         "qmt_first_mode": g.qmt_first.mode().iat[0] if g.qmt_first.notna().any() else None})
        T = pd.DataFrame(rows).round(3)
        F = F[F.fault.isin(list(TRUTH)) | True]
        ci_det = boot(F, "auto_det", "qmt_det")
        ci_rc = boot(F[F.fault.isin(list(TRUTH))], "auto_ok", "qmt_ok")
        out["F"] = {"table": T.to_dict("records"), "unedited_qmt_alarm": float(F.groupby(["batch", "cell"]).qmt_base_alarm.first().mean()),
                    "det_diff_ci": list(ci_det), "rc_diff_ci": list(ci_rc),
                    "det_auto": float(F.auto_det.mean()), "det_qmt": float(F.qmt_det.mean()),
                    "ok_auto": float(F[F.fault.isin(list(TRUTH))].auto_ok.mean()),
                    "ok_qmt": float(F[F.fault.isin(list(TRUTH))].qmt_ok.mean())}
        L += [f"## Faults, cycle {FI.CYCLE}, {F.groupby(['batch', 'cell']).ngroups} cells", "",
              f"QMT alarm on unedited charges: {out['F']['unedited_qmt_alarm']:.3f} (those cells cannot be credited)", "",
              T.to_markdown(index=False), "",
              f"Pooled detection automaton {F.auto_det.mean():.3f}, QMT {F.qmt_det.mean():.3f}; difference 95 % CI "
              f"(policy-clustered bootstrap) {ci_det[0]:.3f} to {ci_det[1]:.3f}",
              f"Detection with the right root cause (F1a, F1b, F2a, F2b, F3): automaton {F[F.fault.isin(list(TRUTH))].auto_ok.mean():.3f}, "
              f"QMT {F[F.fault.isin(list(TRUTH))].qmt_ok.mean():.3f}; "
              f"difference 95 % CI {ci_rc[0]:.3f} to {ci_rc[1]:.3f}"]
    json.dump(out, open(os.path.join(ROOT, f"results/baseline_table{'' if part == 'CF' else '_' + part}.json"), "w"),
              indent=1, default=str)
    open(os.path.join(ROOT, f"results/BASELINE_TABLE{'' if part == 'CF' else '_' + part}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
