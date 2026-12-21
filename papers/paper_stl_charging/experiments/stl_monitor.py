"""Past-time STL specification of a declared fast-charging protocol with a voltage-limit clause (v6, 2026-11-16).

HUST (2026-11-16): declared(..., end=) sets the end of the fast phase per declaration (default END_FAST = 80, so every
Severson and Attia output is unchanged; experiments/regress_hust_end.py). The HUST policy is one 5C step to 78 % of
1.1 Ah, then 1C CC-CV: declared([5], [], end=78). Every use of END_FAST in the N-step functions reads P["end"].

v6 = v5 + the ramp exemption R evaluated on raw samples (RAMP_RAW=1, the default; RAMP_RAW=0 gives v5, whose two-step
outputs equal v4). R (permissive reading only) exempts a grid point whose held raw sample is not below its predecessor
raw sample by more than TAU_ABS and exceeds the smallest raw current of the last T_R s (raw samples with time in
[t - T_R, t], at least the held one) by more than RAMP_C. v5 evaluated R on the 1 s grid values (I - min_[0,T_R] I >
RAMP_C and I >= Y I - TAU_ABS); a switch dip logged between two grid points was then invisible to R, and the first
grid point on the rising edge violated lev (results/ATTIA_VIOL_MECH.md). The strict reading is unchanged (no R), so
Proposition 1 still holds. stl_monitor_before_rampraw.py is v5 with the flag off by default.

v5 (2026-11-16) generalises the declared protocol from two fast steps (C1, Q1, C2) to N fast steps with levels
[L1..Ln] and switch points [S1..S(n-1)] (per cent of 1.1 Ah, increasing, below 80), for the Attia et al. 2020 batch9
policies (CC1-CC2-CC3-CC4 at 20/40/60/80 %). The two-step functions keep their signatures and outputs
(monitor_charge, verdict, reading, levels, advance, evidence; experiments/regress_nstep.py checks exact equality with
stl_monitor_v4.py) and call the N-step ones with the declaration declared([C1, C2], [Q1], merge="equal").
  Merge rule (declared()). Adjacent levels that are equal (|Lk - Lk+1| <= 1e-9) are one step and their switch is
  dropped (as C1 = C2 in v4). With merge="observable" (the default of monitor_charge_n) adjacent levels whose switch
  the companion's abstraction cannot observe (declared_protocol.observable: |Lk+1 - Lk| <= 0.03 Lk + 0.01 Lk+1, e.g.
  5.2-5.25) are merged into one declared step whose admissible set is all its levels, over the union of the
  throughput ranges; the merged switch is no step boundary for the advance flags and the evidence obligation (the
  evidence of the merged step is any of its levels), but its band stays a switching band (rest admitted, mon exempt).
  A chain of unobservable switches merges into one step. The wrapper monitor_charge merges only equal levels, as v4.
  Levels D(q): the levels of step k between its switches, within EPS of a switch the levels of both neighbouring
  steps and 0, within EPS of 80 the levels of the last step, 1 and 0; where two bands overlap the later band replaces
  the earlier one (v4 behaviour). Non-monotone level sequences need nothing special.
  Advance per switch: s1 = true, A1 = O L; for k >= 1, s(k+1) = O(q >= Sk + EPS or (Ak and not L') or
  (q >= Sk - EPS and mu(Lk+1) and not L')), A(k+1) = O(L and Y s(k+1)). Ak (k < n) admits the levels of step k+1 and
  a rest; An admits the levels of step n, a rest and 1C (for n <= 2 exactly the v4 sets). end: q >= 80 - EPS or An.
  Evidence windows: step k ends at the latest at ek = O(q >= Sk + EPS or Ak) (Sn = 80; flags on V >= VL_S, negated on
  V >= VL_P) and starts at the earliest at bk = O(q >= S(k-1) - EPS or (V >= VL_P and Y b(k-1))), b1 = true.

v4 = v3 + grid time rounded to 1e-6 s (the start-up window t >= T_R missed a grid point by float error; found by the
RTAMT check of v3) + ablation switches DQ_ON, TWO_SAMPLE, RAMP_EXEMPT, VOLT_W for S3 (defaults = the paper's monitor).

v2 follows the red-team review reviews/redteam_fresh_v0_2026-11-15.md (T1-T5): an evidence obligation per step and a
four-valued verdict (T1), a three-valued voltage guard and robustness normalised per clause (T2, T3), clauses for
over-voltage, over-current everywhere and the end of the charge (T4). v1 is kept as stl_monitor_v1.py.

Signals. One charge runs from the first charging sample (I > 0.05C) to the last charging sample before the first
discharging sample (the final rest is not part of the charge). Samples are held
(zero-order, causal) on a 1 s grid. Throughput q (per cent of 1.1 Ah) is integrated from the raw samples with the
current at the later sample; intervals above GAP_S are excluded.

Declared levels. Stages of a two-step policy (C1, Q1, C2): C1 below Q1, C2 from Q1 to 80 %, then a rest and the 1C
tail. Throughput levels D(q): C1 for q < Q1, C2 for Q1 <= q < 80, 1C above 80; within EPS of Q1 the set {C1, C2, 0},
within EPS of 80 the set {C2, 0, 1}. Single-step policies (C1 = C2) have no Q1 switch. delta(C) = max(0.03 C, 0.05C). The permissive reading widens the
switching bands by the throughput uncertainty dq of the held sample (I times the time since the last raw sample plus
one raw interval), the strict reading narrows them by dq.

Voltage guard, three-valued: L+ (the sample may be at the limit) = V >= VL_P, or L+ at the previous point and the current
has not risen by more than KAPPA and V >= VL_P - DV_H (a taper continues after a limit contact while the voltage
relaxes); L- (it is at the limit) = V >= VL_S, or L- at the previous point, the current not rising and
V >= VL_S - DV_S (voltage noise inside a constant-voltage phase). A violation of lev or up needs at least two raw samples inside the persistence window. The
permissive reading also drops the level and current obligations on a current that is still rising (a ramp). A violation must
hold under the permissive reading, satisfaction under the strict reading. The permissive reading widens every tolerance
by tau and takes the guard that removes obligations: L+ where L exempts (lev, advance), L- where L imposes (mon). The
strict reading does the opposite. The nominal reading (L-, no tau) gives the reported robustness. G = no fresh evidence: the grid point lies more than T_R s after the last raw sample, or more than
RAMP_S s after a ramp sample (a raw sample whose current range over the preceding RAMP_S s exceeds RAMP_C).

Advance (SPECV=adv). A1 = O L: once the limit is reached, C2 and a rest are admissible. A2 = O(L and Y s2): a limit
reached after step 2 started admits the rest and 1C, with s2 = O(q >= Q1 + EPS or (A1 and not L) or (q >= Q1 - EPS and
|I - C2| <= delta(C2) and not L)). Single-step: A1 = A2 = O L.
SPECV=hold drops A1, A2 (taper only); SPECV=none also drops the limit guard of the level clause before the tail.

Clauses (robustness divided by the clause tolerance, so 1 = on target, 0 = at the edge, < 0 = violated):
  lev   H( (not L and not G and t >= T_R) -> O[0,T_P] ok_lev ),  ok_lev = max_D (delta(D) - |I - D|) / delta(D)
  up    H( (not G and t >= T_R) -> O[0,T_P] (Dmax + delta(Dmax) - I) / delta(Dmax) ),  Dmax the largest admissible level
  mon   H( (L and Y L and not G and not inband) -> (Y I + KAPPA - I) / KAPPA )   (a new step may start at the limit)
  volt  H( not G -> (V_OV - V) / NU_OV )
  end   at the last point: q >= 80 - EPS, or A2 (the charge ended after a limit episode)
  ev_k  at the latest end of step k (e1 = O(q >= Q1 + EPS or L+) for step 1, e2 = O(q >= 80 + EPS or A2) for the last
        fast step; step 2 starts at the earliest at O(q >= Q1 - EPS or L+)): O H[0,T_E](P_k),
        P_k = not L+ and not G and in step k and |I - C_k| <= delta(C_k)   (the level was seen below the limit)
Verdict: viol (a clause fails under the permissive reading, before any gap), inc_gap (a raw interval above GAP_S),
inc (a clause fails under the strict reading only), vac (no failure, but an ended step has no evidence), sat.

No pandas dependency: the RTAMT environment (.venv-rtamt, Python 3.9) imports this module.
"""
import os
import sys

import numpy as np

IET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../paper_iet_cps_fastcharge")
I_ON = 0.05
VL_S = float(os.environ.get("VL_S", "3.5995"))      # V, at or above: at the limit (strict; below every CV sample of S0)
VL_P = float(os.environ.get("VL_P", "3.590"))       # V, at or above: possibly at the limit (the companion checker's bound)
VLIM, ETA_V = 0.5 * (VL_S + VL_P), 0.5 * (VL_S - VL_P)
V_OV, NU_OV = 3.605, 0.005                           # V, over-voltage bound and its normalisation
EPS = float(os.environ.get("EPS", "2.0"))            # per cent of 1.1 Ah, switching band half-width
T_R = int(os.environ.get("T_R", "6"))                # s, start-up window and staleness bound of a held sample
T_P = int(os.environ.get("T_P", "2"))                # s, persistence window of the level and current clauses
T_E = int(os.environ.get("T_E", "8"))                # s, evidence window (the companion's confirmation time)
DV_H = float(os.environ.get("DV_H", "0.015"))       # V, largest relaxation below VL_P that continues a taper
DV_S = float(os.environ.get("DV_S", "0.002"))       # V, voltage noise below VL_S tolerated inside a taper (strict guard)
KAPPA = float(os.environ.get("KAPPA", "0.05"))       # C, admissible rise of the current between two grid points at the limit
TAU_REL = float(os.environ.get("TAU_REL", "0.01"))   # robustness band, relative to the level
TAU_ABS = float(os.environ.get("TAU_ABS", "0.01"))   # C, floor of the band
VARIANT = os.environ.get("SPECV", "adv")             # none | hold | adv
RAMP_C, RAMP_S = 0.2, 1.0                            # C and s, ramp samples (see grid())
# ablation switches for S3 (r1 review 2026-11-15); the defaults give the monitor of the paper
DQ_ON = os.environ.get("DQ_ON", "1") == "1"            # widen/narrow the switching bands by dq
TWO_SAMPLE = os.environ.get("TWO_SAMPLE", "1") == "1"  # a lev/up violation needs two raw samples (permissive)
RAMP_EXEMPT = os.environ.get("RAMP_EXEMPT", "1") == "1"  # permissive reading drops lev/up on a rising current
VOLT_W = float(os.environ.get("VOLT_W", "0.001"))      # V, widening of the volt clause per reading
# ablation (2026-11-16, Attia switch dips; default off = the frozen monitor): inside the band of every declared switch
# point Sk (including equal-level switches), admit any current between rest and max(Lk, Lk+1) ("hull"), or only in a dip
# context ("dip": the current is falling, or it was below min(Lk, Lk+1) - delta within the last T_R s)
DIP_ADMIT = os.environ.get("DIP_ADMIT", "0")     # ablation only (results/ABLATION_DIP.md); default off
# v6 (2026-11-16, default on; RAMP_RAW=0 gives v5): the ramp exemption R of the permissive reading on raw samples
# instead of grid values: the held raw sample is not below its predecessor raw sample (- TAU_ABS) and exceeds the
# smallest raw current of the last T_R s by RAMP_C (the 1 s grid misses a dip minimum logged between two grid points;
# results/ATTIA_VIOL_MECH.md, results/ABLATION_DIP.md)
RAMP_RAW = os.environ.get("RAMP_RAW", "1") == "1"
GAP_S = 60.0
END_FAST = 80.0
CLAUSES = ("lev", "up", "mon", "volt", "end")
PARAMS = {k: globals()[k] for k in ("VL_S", "VL_P", "DV_H", "DV_S", "EPS", "T_R", "T_P", "T_E", "KAPPA", "TAU_REL", "TAU_ABS", "VARIANT")}


def delta(C):
    return np.maximum(0.03 * C, 0.05)


def tau(C):
    return np.maximum(TAU_REL * C, TAU_ABS)


def charge_raw(t, V, I):
    on = np.flatnonzero(I > I_ON)
    if on.size == 0:
        return None
    a = on[0]
    neg = np.flatnonzero(I[a:] < -I_ON)
    e = a + (neg[0] if neg.size else len(I) - a)
    ts = np.round(60.0 * t[a:e].astype(float), 3)        # ms: removes float jitter of the minute timestamps (B3)
    V, I = V[a:e].astype(float), I[a:e].astype(float)
    dt = np.diff(ts, prepend=ts[0])
    q = np.cumsum(np.where(dt <= GAP_S, 100.0 * np.clip(I, 0, None) * dt / 3600.0, 0.0))
    # the horizon ends at the last charging sample: the final rest before the discharge is not part of the charge
    # (correctness check 2026-11-15, B1: the earlier rule needed a limit sample at q >= 82 % and missed aged charges)
    e2 = np.flatnonzero(I > I_ON)[-1] + 1
    ts, V, I, q = ts[:e2], V[:e2], I[:e2], q[:e2]
    return ts, V, I, q


def charge_raw_q(t, V, I, Qc, cap=1.1):
    """As charge_raw, with the throughput taken from the cycler's charge counter Qc (Ah) instead of the integrated
    current: q = 100 (Qc - Qc at the first charging sample) / cap (v5, for Attia, where the integrated current runs
    ahead of the counter in aged cycles)."""
    raw = charge_raw(t, V, I)
    if raw is None:
        return None
    a = np.flatnonzero(I > I_ON)[0]
    n = len(raw[0])
    Qc = np.asarray(Qc, float)[a:a + n]
    return raw[0], raw[1], raw[2], 100.0 * (Qc - Qc[0]) / cap


def _observable():
    """declared_protocol.observable of the companion (import only); the RTAMT environment has no pandas, so a copy
    of its rule (LEVEL_TOL 0.03, PLATEAU_EPS 0.01, 2026-11-16) is the fallback."""
    try:
        sys.path.insert(1, os.path.join(IET, "experiments"))
        from declared_protocol import observable
        return observable
    except ImportError:
        return lambda C1, C2: abs(C2 - C1) > 0.03 * C1 + 0.01 * C2


def declared(levels_, switches, merge="observable", end=END_FAST):
    """Declared N-step protocol: steps (tuples of admissible levels), their latest ends (switch points, then the end of
    the fast phase, 80 % unless end is given; HUST: 78 %), the switching bands (switch, levels before, levels after)
    and the merge log. See the module docstring."""
    end = float(end)
    L = [float(x) for x in levels_]
    Sw = [float(x) for x in switches]
    if len(Sw) != len(L) - 1:
        raise ValueError("need len(switches) == len(levels) - 1")
    obs = _observable() if merge == "observable" else None
    groups, ends, bands, log = [[L[0]]], [], [], []
    for k in range(1, len(L)):
        a, b = L[k - 1], L[k]
        if abs(a - b) <= 1e-9:
            log.append((k, Sw[k - 1], "equal"))
            continue
        if merge == "observable" and not obs(a, b):
            groups[-1].append(b)
            bands.append([Sw[k - 1], len(groups) - 1, len(groups) - 1])
            log.append((k, Sw[k - 1], "unobservable"))
            continue
        ends.append(Sw[k - 1])
        groups.append([b])
        bands.append([Sw[k - 1], len(groups) - 2, len(groups) - 1])
    sw = [x for x, _, _ in bands]       # switches between distinct levels (an equal-level switch is no switch)
    if any(b <= a for a, b in zip(sw, sw[1:])) or (sw and (sw[0] <= 0 or sw[-1] >= end)):
        raise ValueError(f"switch points must increase inside (0, {end}): {sw}")
    ends.append(end)
    steps = [tuple(dict.fromkeys(g)) for g in groups]
    return {"steps": steps, "ends": ends, "bands": [(x, steps[i], steps[j]) for x, i, j in bands],
            "levels": L, "switches": Sw, "merged": log, "end": end}


def _two(C1, Q1, C2):
    return declared([C1, C2], [Q1], merge="equal")


def levels_n(q, P, eps=EPS):
    """Admissible levels per point (columns, NaN = none). eps: switching band half-width, a scalar or one value per
    point (the readings widen or narrow it by the throughput uncertainty of the held sample)."""
    steps, ends = P["steps"], P["ends"]
    END = P.get("end", END_FAST)
    W = max([len(x) for x in steps] + [len(a) + len(b) + 1 for _, a, b in P["bands"]] + [len(steps[-1]) + 2])
    n = len(q)
    D = np.full((n, W), np.nan)
    k = np.searchsorted(np.asarray(ends[:-1], float), q, side="right")
    for j, lv in enumerate(steps):
        r = (k == j) & (q < END)
        D[r, :len(lv)] = lv
    D[q >= END, 0] = 1.0
    for x, a, b in P["bands"]:
        r = np.abs(q - x) <= eps
        v = list(a) + list(b) + [0.0]
        D[r, :] = np.nan
        D[r, :len(v)] = v
    r = np.abs(q - END) <= eps
    v = list(steps[-1]) + [1.0, 0.0]
    D[r, :] = np.nan
    D[r, :len(v)] = v
    return D


def levels(q, C1, Q1, C2, eps=EPS):
    """Two-step wrapper of levels_n (v4 signature)."""
    return levels_n(q, _two(C1, Q1, C2), eps)


def once(x):
    return np.maximum.accumulate(x)


def prev(x, init):
    return np.concatenate([[init], x[:-1]])


def prev_n(x, k):
    return np.concatenate([np.full(k, x[0]), x[:-k]]) if k > 0 else x


def _mu(I, lv):
    m = np.zeros(len(I), bool)
    for c in lv:
        m |= np.abs(I - c) <= delta(c)
    return m


def advance_n(L, q, I, P, Lneg=None):
    """Advance flags A_k and start flags s_k (k = 1..number of declared steps), see the module docstring. L is used
    positively, Lneg (default L) under negation, so a reading can make both uses permissive (correctness check v2, B2)."""
    Ln = L if Lneg is None else Lneg
    A, s = [once(L)], [np.ones(len(q), bool)]
    for k in range(1, len(P["steps"])):
        Sk = P["ends"][k - 1]
        sk = once((q >= Sk + EPS) | (A[-1] & ~Ln) | ((q >= Sk - EPS) & _mu(I, P["steps"][k]) & ~Ln))
        A.append(once(L & prev(sk, False)))
        s.append(sk)
    return A, s


def advance(L, q, I, C1, Q1, C2, Lneg=None):
    """Two-step wrapper (v4 signature): A1, A2 and s2 (step 2 has started); single-step A1 = A2 = s2 = O L."""
    A, s = advance_n(L, q, I, _two(C1, Q1, C2), Lneg)
    return A[0], A[-1], (s[-1] if len(s) > 1 else A[0])


def window_max(x, w, pad):
    if w <= 0:
        return x
    xp = np.concatenate([np.full(w, pad, dtype=x.dtype), x])
    return np.lib.stride_tricks.sliding_window_view(xp, w + 1).max(axis=1)


def window_min(x, w, pad):
    if w <= 0:
        return x
    xp = np.concatenate([np.full(w, pad, dtype=x.dtype), x])
    return np.lib.stride_tricks.sliding_window_view(xp, w + 1).min(axis=1)


def grid(ts, V, I, q, dt=1.0):
    g = np.arange(ts[0], ts[-1] + 1e-9, dt)
    j = np.searchsorted(ts, g, side="right") - 1
    # v4 (r1, 2026-11-15): t rounded to 1e-6 s; g - ts[0] carried float error (5.999999 < T_R), found by the RTAMT check
    S = {"t": np.round(g - ts[0], 6), "I": I[j], "V": V[j], "q": q[j], "age": g - ts[j], "raw": j}
    # throughput uncertainty of the held sample: charge since the last raw sample plus one raw interval of
    # integration error (rectangle rule), at the held current
    dprev = np.diff(ts, prepend=ts[0])[j]
    S["dq"] = 100.0 * np.clip(S["I"], 0, None) * (S["age"] + np.minimum(dprev, GAP_S)) / 3600.0
    # a raw sample that ends a current change above RAMP_C (a ramp sample) is fresh for RAMP_S only: the logger
    # samples densely during a ramp and then every 1-5 s, so the hold would otherwise keep a ramp value for seconds
    k = np.clip(np.searchsorted(ts, ts - RAMP_S, side="left") - 1, 0, None)   # last raw sample before t - RAMP_S
    idx = np.arange(len(I))
    W = int((idx - k).max()) + 1
    win = np.lib.stride_tricks.sliding_window_view(np.concatenate([np.full(W - 1, np.nan), I]), W)
    keep = (idx[:, None] - (W - 1) + np.arange(W)[None, :]) >= k[:, None]
    win = np.where(keep, win, np.nan)
    ramp = (np.nanmax(win, axis=1) - np.nanmin(win, axis=1)) > RAMP_C
    S["G"] = (S["age"] > T_R) | (ramp[j] & (S["age"] > RAMP_S))
    big = np.flatnonzero(np.diff(ts) > GAP_S)
    S["gap_t"] = float(ts[big[0]] - ts[0]) if big.size else None
    if RAMP_RAW:
        lo = np.minimum(np.searchsorted(ts, g - T_R, side="left"), j)   # a stale hold: the held sample only
        # min of I[lo:j+1] per grid point (reduceat over interleaved bounds; lo <= j, so every slice is non-empty)
        cm = np.minimum.reduceat(np.append(I, np.inf), np.ravel(np.column_stack([lo, j + 1])))[::2]
        S["rawmin"], S["rawprev"] = cm, I[np.maximum(j - 1, 0)]
    return S


def hysteresis(V, I, vl, dv=None):
    """L_j = V_j >= vl, or L_{j-1} and I_j <= I_{j-1} + KAPPA and V_j >= vl - DV_H (a taper continues while the current
    does not rise after a limit contact; the voltage relaxes by R0 times the cut when the cycler cuts the current)."""
    n = len(V)
    idx = np.arange(n)
    hit = np.maximum.accumulate(np.where(V >= vl, idx, -1))
    dv = DV_H if dv is None else dv
    brk = np.maximum.accumulate(np.where((I > prev(I, np.inf) + KAPPA) | (V < vl - dv), idx, -1))
    return (hit >= 0) & (hit >= brk)


def reading(S, C1, Q1, C2, mode):
    """Two-step wrapper of reading_n (v4 signature; returns A1 and A2 = A_last)."""
    C, end_ok, L, A, _ = reading_n(S, _two(C1, Q1, C2), mode)
    return C, end_ok, L, A[0], A[-1]


def reading_n(S, P, mode):
    """Clause values and guards for one reading: 'viol' (L+, tolerances + tau), 'sat' (L-, - tau), 'nom'.
    Returns (clauses, end_ok, L, [A_k], [s_k])."""
    V, I, q, G, t = S["V"], S["I"], S["q"], S["G"], S["t"]
    END = P.get("end", END_FAST)
    sg = {"viol": 1.0, "sat": -1.0, "nom": 0.0}[mode]
    L = hysteresis(V, I, VL_P) if mode == "viol" else hysteresis(V, I, VL_S, DV_S)   # exempting guard
    Lm = V >= {"viol": VL_S, "sat": VL_P, "nom": VL_S}[mode]         # imposing guard (mon)
    D = levels_n(q, P, np.maximum(EPS + sg * S["dq"] * DQ_ON, 0.0))
    m = len(P["steps"])
    if VARIANT == "adv":
        A, sk = advance_n(L, q, I, P, Lneg={"viol": V >= VL_S, "sat": V >= VL_P, "nom": L}[mode])
        # A_k (k < n) admits the levels of step k+1 and a rest, A_n the levels of step n, a rest and 1C
        adm = [list(P["steps"][k + 1]) + [0.0] for k in range(m - 1)] + [list(P["steps"][-1]) + [0.0, 1.0]]
        X = np.full((len(q), sum(len(a) for a in adm)), np.nan)
        c = 0
        for Ak, a in zip(A, adm):
            X[Ak, c:c + len(a)] = a
            c += len(a)
        D = np.concatenate([D, X], axis=1)
    else:
        A = [np.zeros(len(q), bool)] * m
        sk = A
    Dn = np.nan_to_num(D, nan=1.0)
    ok = np.nanmax((delta(Dn) + sg * tau(Dn) - np.abs(I[:, None] - D)) / delta(Dn), axis=1)
    if DIP_ADMIT != "0":
        w = np.maximum(EPS + sg * S["dq"] * DQ_ON, 0.0)
        wmin = window_min(I, T_R, np.inf)
        for x, a, b in zip(P["switches"], P["levels"][:-1], P["levels"][1:]):
            hi, lo = max(a, b), min(a, b)
            m = np.abs(q - x) <= w
            if DIP_ADMIT == "dip":
                m &= (I < prev(I, np.inf) - TAU_ABS) | (wmin < lo - delta(lo))
            hull = (delta(hi) + sg * tau(hi) - np.maximum(np.maximum(-I, I - hi), 0.0)) / delta(hi)
            ok = np.where(m, np.maximum(ok, hull), ok)
    Dmax = np.nanmax(D, axis=1)
    up = (Dmax + delta(Dmax) + sg * tau(Dmax) - I) / delta(Dmax)
    mon = (prev(I, np.nan) + KAPPA + sg * TAU_ABS - I) / KAPPA
    volt = (V_OV + sg * VOLT_W - V) / NU_OV
    st = t >= T_R
    inband = np.abs(q - END) <= EPS
    for x, _, _ in P["bands"]:
        inband |= np.abs(q - x) <= EPS
    if mode == "viol" and RAMP_EXEMPT:
        # permissive reading: a current still rising (by more than RAMP_C over the last T_R s) is a ramp towards a
        # level, which the cycler slows down near the voltage limit; the strict reading keeps the obligation
        rising = (I - window_min(I, T_R, np.inf) > RAMP_C) & (I >= prev(I, -np.inf) - TAU_ABS)
        if RAMP_RAW:
            rising = (I - S["rawmin"] > RAMP_C) & (I >= S["rawprev"] - TAU_ABS)
        st = st & ~rising
    if VARIANT == "none":
        lev_g = ~(L & (q >= END + EPS)) & ~G & st
    else:
        lev_g = ~L & ~G & st
    lev, upp = window_max(ok, T_P, -np.inf), window_max(up, T_P, -np.inf)
    if mode == "viol" and TWO_SAMPLE:
        # a violation needs at least two raw samples in the persistence window; one deviating sample is inconclusive
        single = S["raw"] == prev_n(S["raw"], T_P)
        lev, upp = np.where(single, np.maximum(lev, 0.0), lev), np.where(single, np.maximum(upp, 0.0), upp)
    C = {"lev": (lev_g, lev),
         "up": (~G & st, upp),
         "mon": (Lm & prev(Lm, False) & ~G & ~inband, mon),
         "volt": (~G, volt)}
    end_ok = bool(q[-1] >= END - EPS or A[-1][-1])
    return C, end_ok, L, A, sk


def evidence(S, C1, Q1, C2):
    """Two-step wrapper of evidence_n (v4 signature)."""
    return evidence_n(S, _two(C1, Q1, C2))


def evidence_n(S, P):
    """Per declared fast step: (ended, evidence seen). A sample counts as below the limit only under the permissive
    guard (V < VL_P)."""
    V, I, q, G = S["V"], S["I"], S["q"], S["G"]
    Lp, Ls = V >= VL_P, V >= VL_S
    # step windows close at their latest possible end (strict guard in the positive uses, permissive under
    # negation) and open at their earliest possible start; a sample counts as evidence only if it is definitely
    # below the limit (V < VL_P)
    A, _ = advance_n(Ls, q, I, P, Lneg=Lp)
    m = len(P["steps"])
    e = [once((q >= P["ends"][k] + EPS) | A[k]) for k in range(m)]   # latest end of step k
    b = [np.ones(len(q), bool)]                                        # earliest start of step k
    for k in range(1, m):
        b.append(once((q >= P["ends"][k - 1] - EPS) | (Lp & prev(b[-1], k == 1))))
    out = []
    for k, lv in enumerate(P["steps"]):
        inside = ~prev(e[k], False) if k == 0 else prev(b[k], False) & ~prev(e[k], False)
        Pk = ~Lp & ~G & inside & _mu(I, lv)
        W = window_min(Pk, T_E, False)
        out.append((bool(e[k][-1]), bool(W.any())))
    return out


def verdict(S, C1, Q1, C2):
    """Two-step wrapper of verdict_n (v4 signature)."""
    return verdict_n(S, _two(C1, Q1, C2))


def verdict_n(S, P):
    res = {"rho": {}, "clause": {}}
    R = {m: reading_n(S, P, m) for m in ("viol", "sat", "nom")}
    first = None
    for c in CLAUSES:
        if c == "end":
            fv, fs, rn = not R["viol"][1], not R["sat"][1], 1.0 if R["nom"][1] else -1.0
            tv, qv = (float(S["t"][-1]), float(S["q"][-1])) if fv else (None, None)
        else:
            g, v = R["viol"][0][c]
            bad = np.flatnonzero(g & (v < 0))
            fv = bad.size > 0
            tv, qv = (float(S["t"][bad[0]]), float(S["q"][bad[0]])) if fv else (None, None)
            g, v = R["sat"][0][c]
            fs = bool((g & (v < 0)).any())
            g, v = R["nom"][0][c]
            rn = float(v[g].min()) if g.any() else float("inf")
        res["rho"][c] = rn
        res["clause"][c] = "viol" if fv else ("inc" if fs else "sat")
        if fv and (first is None or tv < first[1]):
            first = (c, tv, qv)
    ev = evidence_n(S, P)
    res["evidence"] = ev
    if first is not None and (S["gap_t"] is None or first[1] <= S["gap_t"]):
        res["verdict"], res["first"] = "viol", first
    elif S["gap_t"] is not None:
        res["verdict"], res["first"] = "inc_gap", None
    elif "inc" in res["clause"].values():
        res["verdict"], res["first"] = "inc", None
    elif any(e and not s for e, s in ev):
        res["verdict"], res["first"] = "vac", None
    else:
        res["verdict"], res["first"] = "sat", None
    L = R["nom"][2]
    fast = L & (S["q"] < P.get("end", END_FAST) - EPS)
    res["fast_vlim"] = bool(fast.any())
    res["q_vlim"] = float(S["q"][np.flatnonzero(fast)[0]]) if fast.any() else None
    res["advanced"] = bool(len(P["steps"]) > 1 and fast.any() and res["q_vlim"] < P["ends"][0] - EPS)
    return res


def monitor_charge(t, V, I, C1, Q1, C2):
    raw = charge_raw(t, V, I)
    if raw is None or len(raw[0]) < 10:
        return None, None
    S = grid(*raw)
    return verdict(S, C1, Q1, C2), S


def monitor_charge_n(t, V, I, levels_, switches, merge="observable", Qc=None, end=END_FAST):
    """N-step monitor: levels [L1..Ln] (C-rate), switch points [S1..S(n-1)] (per cent of 1.1 Ah). Qc (Ah, per raw
    sample): take the throughput from the cycler counter (charge_raw_q) instead of the integrated current. Returns
    (verdict dict with the declaration under "declared", grid) or (None, None)."""
    P = declared(levels_, switches, merge, end)
    raw = charge_raw(t, V, I) if Qc is None else charge_raw_q(t, V, I, Qc)
    if raw is None or len(raw[0]) < 10:
        return None, None
    S = grid(*raw)
    res = verdict_n(S, P)
    res["declared"] = P
    return res, S


def cell_cycles(batch, cell):
    z = np.load(os.path.join(IET, "data/processed", batch, f"cell{cell:03d}.npz"))
    o, nos = z["offsets"], z["cycle_no"]
    A = {k: z[k] for k in "tVIT"}
    for j, n in enumerate(nos):
        if n < 1:
            continue
        yield int(n), [A[k][o[j]:o[j + 1]] for k in "tVIT"]
