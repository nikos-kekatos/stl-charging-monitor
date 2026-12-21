"""Synthetic N-step charges and N-step fault edits for the Attia study (numpy only; the RTAMT environment imports it).

synth_charge: a declared N-step charge built from a recorded single-step Severson charge at level C0. Every charging
sample of the fast phase (throughput before the sample below 80 %) gets the current I * Lk / C0 of the declared step
k that its throughput falls in, and its raw interval is divided by Lk / C0, so the charge per sample and the
throughput profile stay the same and the switches fall on the declared switch points (within one raw interval).
Voltage, temperature and the rest/1C/CV tail are unchanged. This is a test signal for the pipeline, not a battery
model (the voltage of a 4C trace under a 7C step is optimistic).

inject_n: the S2a edits of experiments/s2a_recorded_faults.py (fault_injection._inject with F2B_EXACT=1) for an
N-step declaration P = stl_monitor.declared(...), applied to the first declared step and the first declared switch:
  F1a/F1b level of declared step 1 x 0.92 / 1.08; F2a switch 5 % early (step-1 plateau samples from S1 - 5 get the
  level of step 2); F2b switch 5 % late (step 1 held until the edited throughput reaches S1 + 5); F3 skipped step
  (the samples of declared step 2 keep the level of step 1); F5 90 s gap in the middle of declared step 2 (step 1 for
  a one-step declaration); F9 one 3.62 V sample in the middle of the step-1 plateau.
Plateau samples of step k: throughput inside (start + 0.3, end - 0.3) and |I - L| <= 0.03 L + 0.1 for a level L of
the step (as the companion's s1/s2 masks); the step-2 mask also takes samples at V >= 3.59 (the companion's s2).
"""
import numpy as np

I_ON = 0.05
TOL = 0.03


def throughput(ts, I):
    """Per cent of 1.1 Ah, current at the later sample, from the first sample (the companion's _inject rule)."""
    return np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])


def synth_charge(t, V, I, T, C0, levels, switches, end=80.0):
    """t in minutes (npz convention). Returns (t', V, I', T)."""
    t, V, I, T = (np.asarray(x, float).copy() for x in (t, V, I, T))
    ts = 60.0 * t
    on = np.flatnonzero(I > I_ON)
    if on.size == 0:
        return t, V, I, T
    on = on[0]
    dt = np.diff(ts, prepend=ts[0])
    qprev = np.zeros(len(I))
    q = np.cumsum(np.where((np.arange(len(I)) > on) & (dt <= 60.0), 100.0 * np.clip(I, 0, None) * dt / 3600.0, 0.0))
    qprev[1:] = q[:-1]
    neg = np.flatnonzero(I[on:] < -I_ON)
    stop = on + (neg[0] if neg.size else len(I) - on)
    idx = np.arange(len(I))
    fast = (idx >= on) & (idx < stop) & (qprev < end) & (I > I_ON)
    k = np.searchsorted(np.asarray(switches, float), qprev, side="right")
    r = np.where(fast, np.asarray(levels, float)[np.clip(k, 0, len(levels) - 1)] / C0, 1.0)
    I2 = I * r
    dt2 = dt / r
    dt2[on] = dt[on]                                 # the interval into the first charging sample carries no charge
    ts2 = ts[0] + np.cumsum(np.concatenate([[0.0], dt2[1:]]))
    return ts2 / 60.0, V, I2, T


def _plateau(q, I, V, P, k, with_limit=False):
    starts = [0.0] + list(P["ends"][:-1])
    a, b = starts[k], P["ends"][k]
    m = np.zeros(len(I), bool)
    for L in P["steps"][k]:
        m |= np.abs(I - L) <= TOL * L + 0.1
    if with_limit:
        m |= V >= 3.59
    return (q > a + 0.3) & (q < b - 0.3) & m


def inject_n(f, P, t, V, I, T, mag=None):
    """Edited (t, V, I, T) and the onset time (s). Raises IndexError/ValueError when the edit does not apply."""
    t, V, I, T = t.copy(), V.copy(), I.copy(), T.copy()
    ts = 60.0 * t
    q = throughput(ts, I)
    m = len(P["steps"])
    s1 = _plateau(q, I, V, P, 0)
    if f in ("F1a", "F1b"):
        I[s1] *= mag if mag is not None else (0.92 if f == "F1a" else 1.08)
        return (t, V, I, T), ts[np.flatnonzero(s1)[0]]
    if f == "F9":
        i1 = np.flatnonzero(s1)
        j = i1[len(i1) // 2]
        V[j] = 3.62
        return (t, V, I, T), ts[j]
    if f == "F5":
        i2 = np.flatnonzero(_plateau(q, I, V, P, 1, True) if m > 1 else s1)
        mid = ts[i2[len(i2) // 2]]
        keep = ~((ts > mid) & (ts < mid + 90.0))
        return (t[keep], V[keep], I[keep], T[keep]), mid
    if m < 2:
        raise ValueError("needs a declared switch")
    S1, L1, L2 = P["ends"][0], P["steps"][0][0], P["steps"][1][0]
    s2 = _plateau(q, I, V, P, 1, True)
    sh = 5.0 if mag is None else mag
    if f == "F2a":
        mm = (q >= S1 - sh) & s1
        I[mm] = L2
        return (t, V, I, T), ts[np.flatnonzero(mm)[0]]
    if f == "F2b":
        idx = np.flatnonzero(s2)
        qe, pv = q[idx[0] - 1], ts[idx[0] - 1]
        for j in range(idx[0], len(I)):
            if not s2[j] or qe >= S1 + sh:
                break
            I[j] = L1
            qe += 100.0 * L1 * (ts[j] - pv) / 3600.0
            pv = ts[j]
        return (t, V, I, T), ts[idx[0]]
    if f == "F3":
        I[s2] = L1
        return (t, V, I, T), ts[np.flatnonzero(s2)[0]]
    raise ValueError(f)
