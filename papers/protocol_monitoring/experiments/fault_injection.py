"""Phase 4 (after the freeze, exploratory): controlled fault injection into recorded charge traces.

Target: cycle 50 of every cell with an observable two-step policy. Each fault edits the samples (t, V, I, T)
of the charge. By default the voltage is not re-simulated (trace perturbations). With PHYS=1 the voltage of the
current faults (F1-F4, F6) is V + model(edited I) - model(recorded I) with the cell's one-RC model (variant C
midpoints), capped at 3.6 V; sensor and data faults (F5, F7, F8, F9) stay as they are.

  F1a/F1b  step-1 current scaled by 0.92 / 1.08                       expected: levelDeclared (step 1)
  F2a/F2b  switch to C2 at Q1 - 5 % / C1 held to Q1 + 5 %             expected: startInBand (step 2)
  F3       C2 step skipped (C1 held up to 80 %)                       expected: levelDeclared or start band
  F4       step order swapped (C2 first, then C1)                     expected: levelDeclared (steps 1, 2)
  F5       90 s of samples removed inside step 2                       expected: noDataGap
  F6       30 s plateau at 0.5 C1 inserted inside step 1               expected: noExtraStep / start band
  F7       temperature sensor stuck at its value at the charge start   expected: not observable (no property)
  F8       current sensor bias +2 %                                    expected: inside tolerance (not detected)
  F9       one voltage sample at 3.62 V inside step 1                 expected: BMS limit; vlim observation

Monitors on the same edited cycle:
  BMS      per-sample limits: V > 3.605 V, I > 1.03 max(C1, C2), T > 45 degC
  STATIC   per-sample protocol-aware check without order or throughput: every charging sample is within 3 % of
           an allowed level {C1, C2, 1C}, or in the voltage-limited taper (V >= 3.59 V), or a ramp sample
           (|dI| > 0.2C to a neighbour), or part of a run of out-of-band samples shorter than 3 s (ramp);
           sampling gaps > 60 s are flagged; no notion of when or in which order a level is allowed
  PROTO    the declared-protocol automaton (declared_protocol.py, same as DejaVu on 124/124 cells), with the
           Phase 2 abstraction; reported obligation, step and verdict time
False alarms: the same monitors on the unedited cycle. Delay: verdict time minus fault onset time; for the
switch faults the bound is CONFIRM_S plus one sampling interval after the true switch.

Output: results/fault_injection.json, results/FAULTS.md; with --sweep results/fault_sweep.json, FAULT_SWEEP.md
Only violations absent from the unedited cycle are credited to a fault (deep review 2026-10-25).
usage: .venv/bin/python experiments/fault_injection.py [--sweep]   (PHYS=1 for the re-simulated voltage)
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import abstraction_causal as A
from declared_protocol import (DEADLINE_FIX, END_FAST, ProtocolMonitor, declared, declared_n, head_lines, merge_equal,
                               observable, protocol_automaton)

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CYCLE = 50
TOL = 0.03
PHYS = os.environ.get("PHYS", "0") == "1"   # re-simulate the voltage of current faults with the cell's circuit model
SPECS = None
TRANSIENT_S = 3.0
F2B_EXACT = os.environ.get("F2B_EXACT", "1") == "1"   # default 1 since 2026-11-15 (paper configuration)
CAUSAL_DELAY = os.environ.get("CAUSAL_DELAY", "1") == "1"  # loop r1 L1a: causal checker alarm times   # red team v4 R3


def run_proto_n(levels, switches, t, V, I, T, cycle=CYCLE, Qc=None):
    """Declared-protocol automaton on one charge under the N-step declaration (declared_n). Returns the hits
    (obligation, step, verdict time) other than fastStepNotVoltageLimited, and the voltage-limit events.
    Qc (Ah per sample) is used as the throughput source when given and Q_SRC=qc."""
    dsp = declared_n(levels, switches)
    head = head_lines(dsp)
    m = ProtocolMonitor(cycle)
    for x in (zip(t, V, I, T) if Qc is None else zip(t, V, I, T, Qc)):
        m.update(*map(float, x))
    if m.signals is None:
        m._finish(60.0 * float(t[-1]))
    lines = head + m.out
    ts = [None] * len(head) + m.out_ts
    v, _ = protocol_automaton(lines)
    hits = []
    for p, ix in v.items():
        if p == "fastStepNotVoltageLimited":
            continue
        for i in ix:
            e = lines[i - 1]
            hits.append({"obligation": p, "step": e[1] if len(e) > 1 else None, "t": ts[i - 1]})
    vl = [{"t": ts[i - 1]} for i in v.get("fastStepNotVoltageLimited", [])]
    return sorted(hits, key=lambda h: h["t"]), vl


def run_proto(C1, Q1, C2, t, V, I, T):
    return run_proto_n([C1, C2], [Q1], t, V, I, T)


def run_bms(C1, C2, t, V, I, T):
    bad = (V > 3.605) | (I > 1.03 * max(C1, C2)) | (T > 45.0)
    i = np.flatnonzero(bad)
    return None if i.size == 0 else 60.0 * float(t[i[0]])



def causal_first_alarm(ts, bad_raw, gap, allow):
    """2026-11-15 (loop r1 L1a): causal alarm time of a per-sample checker. An out-of-band run alarms at the first
    sample at which it has lasted the allowance, and that sample's verdict is known one sample later because the
    ramp exemption looks at the next sample. A gap alarms at the sample after it. CAUSAL_DELAY=0 restores the
    retrospective time (first sample of the run)."""
    best = None
    n = len(bad_raw)
    i = 0
    while i < n:
        if bad_raw[i]:
            k = i
            while k + 1 < n and bad_raw[k + 1]:
                k += 1
            if ts[k] - ts[i] >= allow:
                c = next(j for j in range(i, k + 1) if ts[j] - ts[i] >= allow)
                tt = ts[min(c + 1, n - 1)]
                best = tt if best is None else min(best, tt)
            i = k + 1
        else:
            i += 1
    g = np.flatnonzero(gap)
    if g.size:
        best = float(ts[g[0]]) if best is None else min(best, float(ts[g[0]]))
    return None if best is None else float(best)


def run_static(C1, C2, t, V, I, T):
    return run_static_n([C1, C2], t, V, I, T)


def run_static_n(fast_levels, t, V, I, T):
    """STATIC with the allowed levels fast_levels + [1C] (N-step entry point)."""
    ts = 60.0 * t
    levels = list(fast_levels) + [1.0]
    dI = np.abs(np.diff(I, prepend=I[0])); dIn = np.abs(np.diff(I, append=I[-1]))
    ok = (I <= 0.05) | (V >= 3.59) | (dI > 0.2) | (dIn > 0.2)
    for L in levels:
        ok |= np.abs(I - L) <= TOL * L
    # transient allowance: a run of out-of-band samples shorter than TRANSIENT_S is a ramp, not a violation
    if CAUSAL_DELAY:
        return causal_first_alarm(ts, ~ok, np.diff(ts, prepend=ts[0]) > A.GAP_S, TRANSIENT_S)
    bad_lvl = ~ok
    i = 0
    while i < len(bad_lvl):
        if bad_lvl[i]:
            k = i
            while k + 1 < len(bad_lvl) and bad_lvl[k + 1]:
                k += 1
            if ts[k] - ts[i] < TRANSIENT_S:
                bad_lvl[i:k + 1] = False
            i = k + 1
        else:
            i += 1
    gap = np.diff(ts, prepend=ts[0]) > A.GAP_S
    bad = bad_lvl | gap
    i = np.flatnonzero(bad)
    return None if i.size == 0 else float(ts[i[0]])


def charge_window(t, V, I, T):
    on = np.flatnonzero(I > 0.05)
    neg = np.flatnonzero(I[on[0]:] < -0.05)
    e = on[0] + (neg[0] if neg.size else len(I) - on[0])
    return slice(0, e)


def model_v(spec, ts, I):
    """Nominal one-RC voltage (variant C midpoints) for a current trace, from the start of the charge."""
    m = lambda a: 0.5 * (a[0] + a[1])
    Umid = 0.5 * (np.array(spec["U_lo"]) + np.array(spec["U_hi"]))
    qs = min(spec["q_switch"], 79.0)
    R0s, R0r, Rp, tau = m(spec["R0s"]), m(spec["R0r"]), m(spec["Rp"]), m(spec["tau"])
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    vp = np.zeros_like(I)
    for i in range(1, len(I)):
        a = np.exp(-(ts[i] - ts[i - 1]) / tau)
        vp[i] = vp[i - 1] * a + (1 - a) * I[i] * Rp
    R0 = R0s + (R0r - R0s) * np.clip((q - qs) / (80.0 - qs), 0.0, 1.0)
    return np.interp(q, spec["qgrid"], Umid) + I * R0 + vp


def resimulate(spec, t, V, I0, I1):
    """V + model(I1) - model(I0): keeps the measured residual and adds the model response to the edit; the
    cycler holds the voltage at 3.6 V, so the result is capped there."""
    ts = 60.0 * t
    return np.minimum(V + model_v(spec, ts, I1) - model_v(spec, ts, I0), 3.6)


def inject(f, C1, Q1, C2, t, V, I, T, spec=None, mag=None):
    out, t0 = _inject(f, C1, Q1, C2, t, V, I, T, mag)
    if PHYS and spec is not None and f in ("F1a", "F1b", "F2a", "F2b", "F3", "F4", "F6") and len(out[0]) == len(t):
        out = (out[0], resimulate(spec, t, V, I, out[2]), out[2], out[3])
    return out, t0


def _inject(f, C1, Q1, C2, t, V, I, T, mag=None):
    """Returns edited (t, V, I, T) and the onset time (s) of the fault. mag overrides the fault size (sweep):
    the current scale for F1, the switch shift in per cent for F2, the plateau duration in s for F6."""
    t, V, I, T = t.copy(), V.copy(), I.copy(), T.copy()
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    on = np.flatnonzero(I > 0.05)[0]
    s1 = (q > 0.3) & (q < Q1 - 0.3) & (np.abs(I - C1) <= TOL * C1 + 0.1)        # step-1 plateau samples
    s2 = (q > Q1 + 0.3) & (q < 79.7) & ((np.abs(I - C2) <= TOL * C2 + 0.1) | (V >= 3.59))
    if f in ("F1a", "F1b"):
        k = mag if mag is not None else (0.92 if f == "F1a" else 1.08)
        I[s1] *= k
        return (t, V, I, T), ts[np.flatnonzero(s1)[0]]
    if f == "F2a":
        m = (q >= Q1 - (5.0 if mag is None else mag)) & s1
        I[m] = C2
        return (t, V, I, T), ts[np.flatnonzero(m)[0]]
    if f == "F2b" and F2B_EXACT:
        # red team v4 R3: hold C1 until the throughput of the edited current reaches Q1 + s, so s is the real shift
        s, idx = (5.0 if mag is None else mag), np.flatnonzero(s2)
        qe, prev = q[idx[0] - 1], ts[idx[0] - 1]
        for j in range(idx[0], len(I)):
            if not s2[j] or qe >= Q1 + s:
                break
            I[j] = C1
            qe += 100.0 * C1 * (ts[j] - prev) / 3600.0
            prev = ts[j]
        return (t, V, I, T), ts[idx[0]]
    if f == "F2b":
        m = (q <= Q1 + (5.0 if mag is None else mag)) & s2
        I[m] = C1
        return (t, V, I, T), ts[np.flatnonzero(s2)[0]]
    if f == "F3":
        I[s2] = C1
        return (t, V, I, T), ts[np.flatnonzero(s2)[0]]
    if f == "F4":
        a, b = I[s1].copy(), I[s2].copy()
        I[s1] = C2; I[s2] = C1
        return (t, V, I, T), ts[np.flatnonzero(s1)[0]]
    if f == "F5":
        i2 = np.flatnonzero(s2)
        mid = ts[i2[len(i2) // 2]]
        keep = ~((ts > mid) & (ts < mid + 90.0))
        return (t[keep], V[keep], I[keep], T[keep]), mid
    if f == "F6":
        i1 = np.flatnonzero(s1)
        mid = ts[i1[len(i1) // 2]]
        m = (ts >= mid) & (ts < mid + (30.0 if mag is None else mag)) & s1
        I[m] = 0.5 * C1
        return (t, V, I, T), mid
    if f == "F7":
        T[on:] = T[on]
        return (t, V, I, T), ts[on]
    if f == "F8":
        I[I > 0.05] *= 1.02
        return (t, V, I, T), ts[on]
    if f == "F9":
        i1 = np.flatnonzero(s1)
        j = i1[len(i1) // 2]
        V[j] = 3.62
        return (t, V, I, T), ts[j]
    raise ValueError(f)


FAULT_TAIL = os.environ.get("FAULT_TAIL", "0") == "1"   # HUST: F2a/F2b also at the switch to the 1C tail


def step_masks(levels, switches, t, V, I, q=None):
    """Plateau samples of each declared fast step k (1-based) of an N-step plan, as s1 / s2 of _inject: throughput
    inside (S(k-1) + 0.3, Sk - 0.3) and current within TOL L + 0.1 of Lk; 'taper' adds the voltage-limited
    samples (V >= 3.59 V), as s2 does for the later step. q (per cent per sample) defaults to the integrated
    current; pass the monitor's throughput source (e.g. from Qc) to place the edits on it."""
    ts = 60.0 * t
    if q is None:
        q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    b = [0.0] + list(switches) + [END_FAST]
    plat, taper = {}, {}
    for k, L in enumerate(levels, start=1):
        inq = (q > b[k - 1] + 0.3) & (q < b[k] - 0.3)
        lv = np.abs(I - L) <= TOL * L + 0.1
        plat[k], taper[k] = inq & lv, inq & (lv | (V >= 3.59))
    if FAULT_TAIL:                                      # the 1C tail as step n+1 (HUST, 2026-11-16)
        inq, lv = q > END_FAST + 0.3, np.abs(I - 1.0) <= TOL * 1.0 + 0.1
        plat[len(levels) + 1], taper[len(levels) + 1] = inq & lv, inq & (lv | (V >= 3.59))
    return ts, q, plat, taper


def qc_after_edit(t, I0, I1, Qc):
    """Cycler counter after a current edit: Qc plus the integral of the change in charging current."""
    ts = 60.0 * t
    d = np.clip(I1, 0, None) - np.clip(I0, 0, None)
    return Qc + np.concatenate([[0.0], np.cumsum(d[1:] * np.diff(ts) / 3600.0)]) * 1.1


def inject_n(f, levels, switches, t, V, I, T, k=1, mag=None, q=None):
    """Fault edits for an N-step plan (2026-11-16, Attia study); equal adjacent levels are merged first.
      F1a / F1b  level of fast step k scaled by mag (default 0.92 / 1.08)               expected: level (step k)
      F2a        switch k (step k -> k+1) early: from Sk - mag % (default 5) at L(k+1)  expected: start (step k+1)
      F2b        switch k late: Lk held until the edited throughput reaches Sk + mag %  expected: start / deadline
      F3         fast step k (k >= 2) skipped: L(k-1) held over its interval            expected: level / start
    q: throughput per sample used to place the edits (default: integrated current).
    Returns edited (t, V, I, T) and the onset time (s). Raises IndexError when the step has no plateau samples."""
    L, S = merge_equal(levels, switches)
    t, V, I, T = t.copy(), V.copy(), I.copy(), T.copy()
    ts, q, plat, taper = step_masks(L, S, t, V, I, q=q)
    if FAULT_TAIL:                                      # switch n (last fast step -> 1C tail) at END_FAST
        L, S = list(L) + [1.0], list(S) + [END_FAST]
    if f in ("F1a", "F1b"):
        s = mag if mag is not None else (0.92 if f == "F1a" else 1.08)
        m = plat[k]
        I[m] *= s
        return (t, V, I, T), ts[np.flatnonzero(m)[0]]
    if f == "F2a":
        m = (q >= S[k - 1] - (5.0 if mag is None else mag)) & plat[k]
        I[m] = L[k]
        return (t, V, I, T), ts[np.flatnonzero(m)[0]]
    if f == "F2b":
        s, idx = (5.0 if mag is None else mag), np.flatnonzero(taper[k + 1])
        qe, prev = q[idx[0] - 1], ts[idx[0] - 1]
        for j in range(idx[0], len(I)):
            if not taper[k + 1][j] or qe >= S[k - 1] + s:
                break
            I[j] = L[k - 1]
            qe += 100.0 * L[k - 1] * (ts[j] - prev) / 3600.0
            prev = ts[j]
        return (t, V, I, T), ts[idx[0]]
    if f == "F3":
        if k < 2:
            raise ValueError("F3 needs k >= 2")
        m = taper[k]
        I[m] = L[k - 2]
        return (t, V, I, T), ts[np.flatnonzero(m)[0]]
    raise ValueError(f)


EXPECTED = {"F1a": {"levelDeclared", "levelConfirmed"}, "F1b": {"levelDeclared", "levelConfirmed"},
            "F2a": {"startInBand", "startInconclusive"}, "F2b": {"startInBand", "startInconclusive", "switchDeadline"}, "F3": {"levelDeclared", "levelConfirmed", "startInBand", "switchDeadline", "tailBeforeCv", "noExtraStep"},
            "F4": {"levelDeclared", "levelConfirmed"}, "F5": {"noDataGap"}, "F6": {"noExtraStep", "startInBand", "levelDeclared", "levelConfirmed"},
            "F7": set(), "F8": set(), "F9": set()}
FAULTS = list(EXPECTED)


def gap_events(t):
    ts = 60.0 * t
    i = np.flatnonzero(np.diff(ts) > A.GAP_S)
    return None if i.size == 0 else float(ts[i[0] + 1])


def main():
    global SPECS
    SPECS = {(x["batch"], x["cell"]): x for x in json.load(open(os.path.join(ROOT, "data/processed/ecm/specs_C.json")))}
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        j = list(nos).index(CYCLE)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = charge_window(*raw)
        raw = [x[w] for x in raw]
        base_hits, base_vl = run_proto(r.C1, r.Q1, r.C2, *raw)
        base_keys = {(h["obligation"], h["step"]) for h in base_hits}
        base = {"BMS": run_bms(r.C1, r.C2, *raw), "STATIC": run_static(r.C1, r.C2, *raw),
                "PROTO": base_hits[0]["t"] if base_hits else None,
                "GAPCHK": gap_events(raw[0])}
        dts = np.diff(60.0 * raw[0][(raw[2] > 1.05)])
        sampling = float(np.median(dts))
        sampling_max = float(dts[dts < A.GAP_S].max())
        for f in FAULTS:
            try:
                ed, t0 = inject(f, r.C1, r.Q1, r.C2, *raw, spec=SPECS.get((r.batch, int(r.cell))))
            except IndexError:
                continue
            hits, vl = run_proto(r.C1, r.Q1, r.C2, *ed)
            bms, sta = run_bms(r.C1, r.C2, *ed), run_static(r.C1, r.C2, *ed)
            # only violations absent from the unedited cycle are credited to the fault (deep review M4)
            hits = [h for h in hits if (h["obligation"], h["step"]) not in base_keys]
            proto_t = hits[0]["t"] if hits else None
            obligs = sorted({h["obligation"] for h in hits})
            ets = 60.0 * ed[0]
            near = np.diff(ets[(ets >= t0 - 60.0) & (ets <= t0 + A.CONFIRM_S + 60.0)])
            local_dt = float(near[near < A.GAP_S].max()) if (near < A.GAP_S).any() else sampling_max
            gaps = [h for h in hits if h["obligation"] == "noDataGap"]
            rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "fault": f, "onset": t0,
                         "sampling_s": sampling, "sampling_max_s": sampling_max,
                         "BMS": bms is not None, "BMS_delay": None if bms is None else bms - t0,
                         "STATIC": sta is not None, "STATIC_delay": None if sta is None else sta - t0,
                         "PROTO": bool(hits), "PROTO_delay": None if proto_t is None else proto_t - t0,
                         "PROTO_obligations": obligs, "PROTO_first": hits[0]["obligation"] if hits else None,
                         "local_sampling_max_s": local_dt, "PROTO_steps": sorted({h["step"] for h in hits if h["step"] is not None}),
                         "PROTO_expected": bool(set(obligs) & EXPECTED[f]) if EXPECTED[f] else (not hits),
                         "vlim_observation": bool(vl) and not base_vl,
                         "base_BMS": base["BMS"] is not None, "base_STATIC": base["STATIC"] is not None,
                         "base_PROTO": base["PROTO"] is not None})
        print(r.batch, r.cell, r.policy, flush=True)
    R = pd.DataFrame(rows)
    cells = R.drop_duplicates(["batch", "cell"])
    summ = R.groupby("fault").agg(n=("cell", "size"), BMS=("BMS", "mean"), STATIC=("STATIC", "mean"), PROTO=("PROTO", "mean"),
                                  PROTO_expected_obligation=("PROTO_expected", "mean"),
                                  PROTO_delay_median_s=("PROTO_delay", "median"), PROTO_delay_max_s=("PROTO_delay", "max"),
                                  STATIC_delay_median_s=("STATIC_delay", "median"), vlim_observation=("vlim_observation", "mean")).round(3)
    fa = {m: float(cells[f"base_{m}"].mean()) for m in ("BMS", "STATIC", "PROTO")}
    sw = R[R.fault.isin(["F2a", "F2b"]) & R.PROTO]
    # delay bound for faults decided at the confirmation of a plateau: CONFIRM_S plus one sampling interval
    conf = R[R.fault.isin(["F1a", "F1b", "F2a", "F4"]) & R.PROTO]
    bound_ok = float((conf.PROTO_delay <= A.CONFIRM_S + conf.sampling_max_s + 1e-6).mean())
    bound_ok_local = float((conf.PROTO_delay <= A.CONFIRM_S + conf.local_sampling_max_s + 1e-6).mean())
    first = R[R.PROTO].groupby("fault").PROTO_first.agg(lambda x: x.value_counts().to_dict()).to_dict()
    out = {"cycle": CYCLE, "cells": int(len(cells)), "runs": int(len(R)), "false_alarm_unedited_cycle": fa,
           "summary": summ.reset_index().to_dict("records"),
           "confirmation_delay_bound_holds": bound_ok,
           "confirmation_delay_bound_holds_local_dt": bound_ok_local,
           "first_new_obligation_by_fault": first,
           "credited": "violations absent from the unedited cycle (obligation, step)",
           "confirmation_delay_max_s": float(conf.PROTO_delay.max()),
           "switch_fault_delay_vs_bound": {"bound_s_median": float((A.CONFIRM_S + sw.sampling_s).median()) if len(sw) else None,
                                           "delay_s_max": float(sw.PROTO_delay.max()) if len(sw) else None},
           "runs_detail": rows}
    tag = ("_phys" if PHYS else "") + ("_f2bx" if F2B_EXACT else "") + ("_dl" if DEADLINE_FIX else "")
    out["physically_resimulated_voltage"] = PHYS
    json.dump(out, open(os.path.join(ROOT, f"results/fault_injection{tag}.json"), "w"), indent=1, default=str)
    L = ["# Fault injection (Phase 4, exploratory), experiments/fault_injection.py", "",
         f"cycle {CYCLE} of {len(cells)} cells with observable two-step policies; {len(R)} runs", "",
         f"False alarms on the unedited cycle (fraction of cells): {fa}", "",
         summ.to_markdown(), "", f"Switch faults: {out['switch_fault_delay_vs_bound']}",
         f"Delay <= CONFIRM_S + max sampling interval for F1a, F1b, F2a, F4: {bound_ok:.3f} of runs (max {out['confirmation_delay_max_s']:.2f} s)",
         f"Delay <= CONFIRM_S + local sampling interval (within 60 s of the onset): {bound_ok_local:.3f} of runs",
         f"First new obligation by fault: {first}"]
    open(os.path.join(ROOT, f"results/FAULTS{tag}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


SWEEP = {"F1a": [0.95, 0.96, 0.965, 0.97, 0.975, 0.98, 0.99], "F1b": [1.01, 1.02, 1.025, 1.03, 1.035, 1.04, 1.05],
         "F2a": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0], "F2b": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0],
         "F6": [2.0, 4.0, 6.0, 7.0, 8.0, 9.0, 10.0, 12.0]}


def sweep():
    """Detection against fault size for the faults defined by the monitor's own parameters (deep review M4):
    level scale against the 3 % level band, switch shift against the 2 % start band, plateau duration against
    the 8 s confirmation time. Credited as in main(): new (obligation, step) pairs only."""
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        j = list(nos).index(CYCLE)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = charge_window(*raw)
        raw = [x[w] for x in raw]
        base_hits, _ = run_proto(r.C1, r.Q1, r.C2, *raw)
        base_keys = {(h["obligation"], h["step"]) for h in base_hits}
        base_static = run_static(r.C1, r.C2, *raw) is not None
        for f, mags in SWEEP.items():
            for mg in mags:
                try:
                    ed, t0 = inject(f, r.C1, r.Q1, r.C2, *raw, mag=mg)
                except IndexError:
                    continue
                hits, _ = run_proto(r.C1, r.Q1, r.C2, *ed)
                new = [h for h in hits if (h["obligation"], h["step"]) not in base_keys]
                rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "fault": f, "mag": mg,
                             "PROTO": bool(new), "PROTO_conclusive": any(h["obligation"] != "startInconclusive" for h in new),
                             "STATIC": run_static(r.C1, r.C2, *ed) is not None and not base_static})
        print(r.batch, r.cell, flush=True)
    R = pd.DataFrame(rows)
    t = R.groupby(["fault", "mag"])[["PROTO", "PROTO_conclusive", "STATIC"]].mean().round(3)
    t["n"] = R.groupby(["fault", "mag"]).size()
    out = {"cycle": CYCLE, "cells": int(R.drop_duplicates(["batch", "cell"]).shape[0]), "runs": len(R),
           "table": t.reset_index().to_dict("records"), "runs_detail": rows}
    json.dump(out, open(os.path.join(ROOT, "results/fault_sweep.json"), "w"), indent=1, default=str)
    L = ["# Fault-size sweep (deep review 2026-10-25), experiments/fault_injection.py --sweep", "",
         f"cycle {CYCLE}, {out['cells']} cells, {len(R)} runs; detection = a violation absent from the unedited cycle", "",
         t.to_markdown()]
    open(os.path.join(ROOT, "results/FAULT_SWEEP.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    sweep() if "--sweep" in sys.argv else main()
