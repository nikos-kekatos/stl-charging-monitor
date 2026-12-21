"""Experiment 4a (2026-10-30, exploratory): declared one-step CCCV monitoring on a second dataset.

Data: UConn-MathWorks LFP/Gr Second-Life Battery Aging Dataset (Li et al. 2025, CC BY 4.0), LithiumWerks 18650,
1.2 Ah, Neware BTS 4000, 1 Hz. Raw CSVs stay in ~/Downloads (data/raw/uconn/SURVEY.md). The 12 groups with a
one-step fast CCCV charge in first life are used (G1-G8, G16, G17, G19, G23); second-life charges (0.5C = 0.6 A,
stated in the dataset note) are monitored for false alarms only.

Declaration. The dataset's per-group table (cycling_parameters.csv) is not published, so the declared CC level of
a group is fixed from data once: the median CC plateau current over all charges of "cycling 1.csv" of the group's
lowest-numbered cell. Every other file and cell is held out. Cut-off 0.05 A and the 3.6 V limit are the cycler
program's values. Second life: declared level 0.6 A (dataset note), same cut-off.

PROTO (one-step CCCV, causal, sample by sample; tolerances as in the main study):
  levelDeclared   the CC level confirmed CONFIRM_S after the start lies within band(C) = max(3 % of C, 0.05C)
  ccHeld          before the voltage limit, no run of samples outside band(C) lasting CONFIRM_S
  cvHeld          after the limit (V >= 3.59 V), while I > cut-off + tol, V does not stay below 3.585 V for CONFIRM_S
  cvMonotone      in CV, the current does not stay above its running minimum + band(1C) for CONFIRM_S
  endAtCutoff     the charge ends in CV with its last current <= cut-off + tol (else endBeforeCv / endAtCutoff)
  cutoffOverrun   in CV, the current does not stay below cut-off - tol for CONFIRM_S
  noDataGap       no sampling gap > 60 s while charging
Baselines: BMS (V > 3.605 V or I > 1.03 C), STATIC (every charging sample within band(C), or V >= 3.585 V with
I <= C + band, or a ramp; runs shorter than 3 s ignored; gaps > 60 s; no order or termination).

Faults (trace edits, voltage not re-simulated) on the middle charge of every first-life file:
  F1a/F1b CC x 0.92 / 1.08; F2 CC drops to 1C from 80 % of the CC duration; F3a stop when the CV current falls to
  0.3 A; F3b 60 s overrun at 0.03 A; F4 stop at the voltage limit (no CV); F5 90 s gap in CV; F6 30 s at 0.5C in CC;
  F8 current bias +2 % (inside tolerance); F9 one voltage sample at 3.62 V in CC; F10 CV current +0.5 A for 30 s.
Detection = a violation absent from the unedited charge.

Output: results/uconn_onestep.json, results/UCONN_ONESTEP.md; per-file checkpoints in experiments/uconn/out/.
usage: .venv/bin/python experiments/uconn/one_step.py [--workers 10]
"""
import json
import os
import pickle
import re
import sys
import zipfile
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
DL = os.environ.get("UCONN_DIR", os.path.expanduser("~/Downloads"))
OUT = os.path.join(HERE, "out")

C_NOM = 1.2            # A, 1C
CONFIRM_S = 8.0
GAP_S = 60.0
VLIM = 3.59            # V, CV entry
V_LOW = 3.585          # V, below this the cell is not in CV
V_CAP = 3.605          # V, BMS limit
ICUT = 0.05            # A, cycler cut-off
CUT_TOL = 0.01         # A
I_ON = 0.01            # A, charging
RAMP = 0.2 * C_NOM
TRANSIENT_S = 3.0
SECOND_LIFE_C = 0.6    # A, 0.5C (dataset note)
FAULTS = ["F1a", "F1b", "F2", "F3a", "F3b", "F4", "F5", "F6", "F8", "F9", "F10"]
EXPECTED = {"F1a": {"levelDeclared", "ccHeld"}, "F1b": {"levelDeclared", "ccHeld"}, "F2": {"ccHeld"},
            "F3a": {"endAtCutoff"}, "F3b": {"cutoffOverrun"}, "F4": {"endAtCutoff", "endBeforeCv"},
            "F5": {"noDataGap"}, "F6": {"ccHeld"}, "F8": set(), "F9": set(), "F10": {"cvMonotone"}}

# group -> (source, cells); source is a folder in ~/Downloads or a zip
SOURCES = {"G1": "Batch 2 Part 1", "G2": "Batch 2 Part 1", "G3": "Batch 1 Part 1", "G5": "Batch 1 Part 1",
           "G4": "Batch 2 Part 2", "G6": "Batch 1 Part 2", "G7": "Batch 1 Part 2", "G8": "Batch 1 Part 2",
           "G16": "Batch 2 Part 3", "G17": "Batch 2 Part 3", "G19": "Batch 3-part 1.zip",
           "G23": ["Batch 4 Part 1-1", "Batch 4 Part 1-2"]}


def band(C):
    return max(0.03 * C, 0.05 * C_NOM)


def files():
    """[(group, cell, file number, source, member)] for every cycling file of the one-step groups."""
    out = []
    for g, srcs in SOURCES.items():
        for src in (srcs if isinstance(srcs, list) else [srcs]):
            p = os.path.join(DL, src)
            if not os.path.exists(p):                      # G19's zip was deleted after exp 4a (2026-10-30)
                print(f"missing source, skipped: {src}", flush=True)
                continue
            if src.endswith(".zip"):
                for n in zipfile.ZipFile(p).namelist():
                    m = re.search(rf"/({g}C\d+)/cycling (\d+)\.csv$", n)
                    if m and not n.startswith("__MACOSX"):
                        out.append((g, m.group(1), int(m.group(2)), p, n))
            else:
                for c in sorted(x for x in os.listdir(p) if re.fullmatch(rf"{g}C\d+", x)):
                    for f in os.listdir(os.path.join(p, c)):
                        m = re.fullmatch(r"cycling (\d+)\.csv", f)
                        if m:
                            out.append((g, c, int(m.group(1)), p, os.path.join(c, f)))
    return sorted(out, key=lambda x: (int(x[0][1:]), x[1], x[2]))


def load(src, member):
    cols = {"Cycle", "Steps", "Current(A)", "Voltage(V)", "Relative Time(h:min:s.ms)", "Date(h:min:s.ms)", "Date", "Phase"}
    if src.endswith(".zip"):
        with zipfile.ZipFile(src) as z, z.open(member) as f:
            d = pd.read_csv(f, usecols=lambda c: c in cols)
    else:
        d = pd.read_csv(os.path.join(src, member), usecols=lambda c: c in cols)
    d = d.rename(columns={"Date": "Date(h:min:s.ms)"})     # some later files name the column "Date"
    hms = d["Relative Time(h:min:s.ms)"].str.split(":", expand=True).astype(float)
    rel = 3600 * hms[0] + 60 * hms[1] + hms[2]
    date = (pd.to_datetime(d["Date(h:min:s.ms)"]) - pd.Timestamp(0)).dt.total_seconds()
    step = (d.Steps != d.Steps.shift()).cumsum()
    t0 = (date - rel).groupby(step).transform("first")
    return (t0 + rel).values, d["Voltage(V)"].values, d["Current(A)"].values, d.Phase.iloc[0]


def charges(ts, V, I):
    """Maximal runs of charging samples (I > I_ON)."""
    on = np.r_[False, I > I_ON, False].astype(int)
    a, b = np.flatnonzero(np.diff(on) == 1), np.flatnonzero(np.diff(on) == -1)
    return [(i, j) for i, j in zip(a, b) if j - i >= 30]


def proto(C, ts, V, I, confirm=None):
    """Causal one-step CCCV monitor; returns [(obligation, time)] (first violation of each obligation).
    confirm overrides CONFIRM_S (sensitivity sweep)."""
    confirm = CONFIRM_S if confirm is None else confirm
    hits, seen = [], set()

    def viol(p, t):
        if p not in seen:
            seen.add(p)
            hits.append((p, float(t)))

    bc, b1 = band(C), band(C_NOM)
    t_start, cv, conf = ts[0], False, False
    run_out = run_low = run_up = run_over = None
    imin = np.inf
    for k in range(len(ts)):
        t, v, i = ts[k], V[k], I[k]
        if k and t - ts[k - 1] > GAP_S:
            viol("noDataGap", t)
        if not conf and t - t_start >= confirm:
            conf = True
            lv = float(np.median(I[(ts > t_start) & (ts <= t)])) if k else i
            if abs(lv - C) > bc:
                viol("levelDeclared", t)
        if not cv and v >= VLIM:
            cv, imin = True, i
        if not cv:
            if abs(i - C) > bc:
                run_out = t if run_out is None else run_out
                if t - run_out >= confirm:
                    viol("ccHeld", t)
            else:
                run_out = None
            continue
        imin = min(imin, i)
        if v < V_LOW and i > ICUT + CUT_TOL:
            run_low = t if run_low is None else run_low
            if t - run_low >= confirm:
                viol("cvHeld", t)
        else:
            run_low = None
        if i > imin + b1:
            run_up = t if run_up is None else run_up
            if t - run_up >= confirm:
                viol("cvMonotone", t)
        else:
            run_up = None
        if i < ICUT - CUT_TOL:
            run_over = t if run_over is None else run_over
            if t - run_over >= confirm:
                viol("cutoffOverrun", t)
        else:
            run_over = None
    if not cv:
        viol("endBeforeCv", ts[-1])
    elif I[-1] > ICUT + CUT_TOL:
        viol("endAtCutoff", ts[-1])
    return hits


def bms(C, ts, V, I):
    i = np.flatnonzero((V > V_CAP) | (I > 1.03 * C))
    return None if i.size == 0 else float(ts[i[0]])


def static(C, ts, V, I):
    bc = band(C)
    dI, dIn = np.abs(np.diff(I, prepend=I[0])), np.abs(np.diff(I, append=I[-1]))
    ok = (np.abs(I - C) <= bc) | ((V >= V_LOW) & (I <= C + bc)) | (dI > RAMP) | (dIn > RAMP)
    bad = ~ok
    i = 0
    while i < len(bad):
        if bad[i]:
            k = i
            while k + 1 < len(bad) and bad[k + 1]:
                k += 1
            if ts[k] - ts[i] < TRANSIENT_S:
                bad[i:k + 1] = False
            i = k + 1
        else:
            i += 1
    bad |= np.diff(ts, prepend=ts[0]) > GAP_S
    i = np.flatnonzero(bad)
    return None if i.size == 0 else float(ts[i[0]])


def inject(f, C, ts, V, I):
    """Edited (ts, V, I) and the onset time of fault f on one charge."""
    ts, V, I = ts.copy(), V.copy(), I.copy()
    lim = int(np.argmax(V >= VLIM)) if (V >= VLIM).any() else len(V)
    cc = np.arange(1, lim)
    cvi = np.arange(lim, len(V))
    if f in ("F1a", "F1b"):
        I[cc] *= 0.92 if f == "F1a" else 1.08
        return (ts, V, I), ts[cc[0]]
    if f == "F2":
        m = cc[int(0.8 * len(cc)):]
        I[m] = C_NOM
        return (ts, V, I), ts[m[0]]
    if f == "F3a":
        j = lim + int(np.argmax(I[lim:] <= 0.3))
        return (ts[:j], V[:j], I[:j]), ts[j - 1]
    if f == "F3b":
        n = 60
        t_add = ts[-1] + np.arange(1, n + 1) * np.median(np.diff(ts))
        return (np.r_[ts, t_add], np.r_[V, np.full(n, V[-1])], np.r_[I, np.full(n, 0.03)]), ts[-1]
    if f == "F4":
        return (ts[:lim + 1], V[:lim + 1], I[:lim + 1]), ts[lim]
    if f == "F5":
        mid = ts[cvi[len(cvi) // 2]]
        keep = ~((ts > mid) & (ts < mid + 90.0))
        return (ts[keep], V[keep], I[keep]), mid
    if f == "F6":
        mid = ts[cc[len(cc) // 2]]
        m = (ts >= mid) & (ts < mid + 30.0) & (np.arange(len(ts)) < lim)
        I[m] = 0.5 * C
        return (ts, V, I), mid
    if f == "F8":
        I *= 1.02
        return (ts, V, I), ts[0]
    if f == "F9":
        j = cc[len(cc) // 2]
        V[j] = 3.62
        return (ts, V, I), ts[j]
    if f == "F10":
        mid = ts[cvi[len(cvi) // 2]]
        m = (ts >= mid) & (ts < mid + 30.0) & (np.arange(len(ts)) >= lim)
        I[m] += 0.5
        return (ts, V, I), mid
    raise ValueError(f)


def cc_level(ts, V, I):
    m = (ts - ts[0] > 1.0) & (ts - ts[0] <= 60.0) & (V < VLIM)
    return float(np.median(I[m])) if m.any() else float("nan")


def job(a):
    g, c, n, src, member, C_decl = a
    path = os.path.join(OUT, f"{c}_{n}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    ts, V, I, phase = load(src, member)
    first = phase == "First life"
    C = C_decl if first else SECOND_LIFE_C
    rows, fa = [], []
    for i, j in charges(ts, V, I):
        h = proto(C, ts[i:j], V[i:j], I[i:j])
        rows.append({"group": g, "cell": c, "file": n, "phase": phase, "start": float(ts[i]), "n": j - i,
                     "cc_level": cc_level(ts[i:j], V[i:j], I[i:j]), "proto": [p for p, _ in h],
                     "bms": bms(C, ts[i:j], V[i:j], I[i:j]) is not None,
                     "static": static(C, ts[i:j], V[i:j], I[i:j]) is not None})
    res = {"charges": rows, "faults": []}
    if first and rows:
        k0 = len(rows) // 2
        ks = [k for k in range(k0, len(rows)) if not rows[k]["proto"]] + [k for k in range(k0) if not rows[k]["proto"]]
        if ks:
            i, j = charges(ts, V, I)[ks[0]]
            t0, V0, I0 = ts[i:j], V[i:j], I[i:j]
            base = {p for p, _ in proto(C, t0, V0, I0)}
            for f in FAULTS:
                (t1, V1, I1), on = inject(f, C, t0, V0, I0)
                h = [(p, t) for p, t in proto(C, t1, V1, I1) if p not in base]
                b, s = bms(C, t1, V1, I1), static(C, t1, V1, I1)
                res["faults"].append({"group": g, "cell": c, "file": n, "fault": f,
                                      "proto": [p for p, _ in h], "proto_delay": (h[0][1] - on) if h else None,
                                      "expected_first": bool(h) and h[0][0] in EXPECTED[f],
                                      "bms": b is not None, "static": s is not None})
    pickle.dump(res, open(path, "wb"))
    return res


def declare(fl):
    """Declared CC level per group from cycling 1 of the lowest-numbered cell."""
    C = {}
    for g in SOURCES:
        x = [r for r in fl if r[0] == g and r[2] == 1]
        if not x:
            continue
        g0, c, n, src, member = sorted(x, key=lambda r: int(r[1].split("C")[-1]))[0]
        ts, V, I, _ = load(src, member)
        C[g] = (c, float(np.nanmedian([cc_level(ts[i:j], V[i:j], I[i:j]) for i, j in charges(ts, V, I)])))
    return C


def report(decl, res):
    ch = pd.DataFrame([r for x in res for r in x["charges"]])
    fa = pd.DataFrame([r for x in res for r in x["faults"]])
    ch["decl_file"] = [decl[g][0] == c and n == 1 for g, c, n in zip(ch.group, ch.cell, ch.file)]
    ch["any"] = ch.proto.str.len() > 0
    L = ["# Experiment 4a: one-step CCCV monitoring on the UConn-MathWorks LFP/Gr dataset",
         "", "experiments/uconn/one_step.py; declared CC level per group from cycling 1 of one cell (held out elsewhere).", "",
         "## Declared levels", "", "| group | from cell | C (A) | C-rate (1.2 Ah) |", "|---|---|---|---|"]
    L += [f"| {g} | {c} | {C:.3f} | {C / C_NOM:.2f} |" for g, (c, C) in decl.items()]
    L += ["", "## False alarms on unedited charges (declaration file excluded)", ""]
    ho = ch[~ch.decl_file]
    t = ho.groupby("phase").agg(charges=("any", "size"), proto=("any", "mean"), static=("static", "mean"), bms=("bms", "mean"))
    L += [t.round(4).to_markdown(), ""]
    tg = ho[ho.phase == "First life"].groupby("group").agg(cells=("cell", "nunique"), charges=("any", "size"),
                                                           proto=("any", "mean"), static=("static", "mean"), bms=("bms", "mean"))
    L += ["First life by group:", "", tg.round(4).to_markdown(), ""]
    ob = ho.explode("proto").dropna(subset=["proto"]).groupby(["phase", "proto"]).size().rename("charges")
    L += ["PROTO alarms by obligation:", "", ob.to_frame().to_markdown(), ""]
    if len(fa):
        ft = fa.assign(det=fa.proto.str.len() > 0).groupby("fault").agg(n=("det", "size"), proto=("det", "mean"),
                                                                       expected_first=("expected_first", "mean"),
                                                                       static=("static", "mean"), bms=("bms", "mean"),
                                                                       delay_med_s=("proto_delay", "median"),
                                                                       delay_max_s=("proto_delay", "max"))
        L += ["## Fault injection (middle charge of every first-life file without a PROTO alarm)", "", ft.round(3).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_ONESTEP.md"), "w").write("\n".join(L) + "\n")
    json.dump({"declared": decl, "charges": ch.drop(columns=["proto"]).assign(proto=ch.proto).to_dict("records"),
               "faults": fa.to_dict("records")}, open(os.path.join(ROOT, "results/uconn_onestep.json"), "w"))
    print("\n".join(L))


if __name__ == "__main__":
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    os.makedirs(OUT, exist_ok=True)
    fl = files()
    decl = declare(fl)
    print("declared:", {g: round(C, 3) for g, (_, C) in decl.items()}, flush=True)
    jobs = [r + (decl[r[0]][1],) for r in fl]
    print(f"{len(jobs)} files", flush=True)
    res = []
    with Pool(workers) as p:
        for k, r in enumerate(p.imap_unordered(job, jobs)):
            res.append(r)
            if k % 20 == 0:
                print(f"{k + 1}/{len(jobs)}", flush=True)
    report(decl, res)
