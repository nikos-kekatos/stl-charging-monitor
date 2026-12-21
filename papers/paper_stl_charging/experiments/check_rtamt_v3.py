"""Independent RTAMT cross-check of stl_monitor.py v3 (SPECV=hold and adv), adapted from check_rtamt_v2.py (2026-11-15).

v3 additions re-implemented here: switching bands widened (viol) or narrowed (sat) by the throughput uncertainty dq of
the held sample; the strict guard L- with its own hysteresis DV_S (built by RTAMT with since); separate positive and
negated guards in the advance flags (B2); evidence windows from e1 = once(q >= Q1+EPS or V >= VL_S), b2 = once(q >= Q1-EPS
or V >= VL_P), e2 = once(q >= 80+EPS or A2) with A1/A2 built on V >= VL_S and negated on V >= VL_P.

usage: ../../paper_iet_cps_fastcharge/.venv-rtamt/bin/python check_rtamt_v3.py [out.csv] [module.py]

Taken from the module: charge_raw (the raw charge) and the verdict under test.
Re-implemented here from the v2 docstring, without calling the module:
  1 s zero-order hold, ramp samples and the staleness guard G, the levels (union of bands), tolerances,
  the 'rising' exemption (v6, 2026-11-16: on raw samples when the module has RAMP_RAW on, as stl_monitor v6) and the
  'single raw sample' rule of the viol reading (both passed to RTAMT as
  precomputed Boolean input signals), the case values Dmax for the up clause (one per advance state).
Built by RTAMT (discrete time, 1 s): every temporal operator, i.e.
  L+  = ((I - prev(I)) <= KAPPA and V >= VL_P - DV_H) since (V >= VL_P)                    (stage 1, thresholded to a Boolean signal)
  A1  = once L,  s2 = once(q >= Q1+EPS or (A1 and not L) or (q >= Q1-EPS and |I-C2| <= delta(C2) and not L)),
  A2  = once(L and Y s2)  [Y with false at the first point = once[1:1]]
  lev/up/mon/volt = historically(guard -> ...), with once[0:T_P] for lev and up,
  end = (q >= 80-EPS) or A2 at the last point,
  ev_k = once(historically[0:T_E](P_k) and once[T_E:T_E](true)) (window padded with false, as window_min).
Booleans are +-1e9 signals. Comparisons: final value of every clause in every reading, index of the first negative
value, per-point L+/A1/A2/s2 and G, evidence (ended, seen), end, and the full verdict.
"""
import csv
import hashlib
import importlib.util
import os
import sys
import time

import numpy as np
import rtamt

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "stl_monitor.py")
spec_ = importlib.util.spec_from_file_location("stl_monitor_v2", MOD)
M = importlib.util.module_from_spec(spec_)
spec_.loader.exec_module(M)
print("module", MOD, "md5", hashlib.md5(open(MOD, "rb").read()).hexdigest(), flush=True)

BIG = 1e9
EPS, T_R, T_P, T_E, KAPPA = M.EPS, M.T_R, M.T_P, M.T_E, M.KAPPA
VL_S, VL_P, TAU_REL, TAU_ABS = M.VL_S, M.VL_P, M.TAU_REL, M.TAU_ABS
V_OV, NU_OV, RAMP_C, RAMP_S = 3.605, 0.005, 0.2, 1.0
SG = {"viol": 1.0, "sat": -1.0, "nom": 0.0}


def dl(C):
    return np.maximum(0.03 * np.asarray(C, float), 0.05)


def ta(C):
    return np.maximum(TAU_REL * np.asarray(C, float), TAU_ABS)


def B(x):
    return np.where(x, BIG, -BIG)


# ---------------------------------------------------------------- independent non-temporal preprocessing
def zoh(ts):
    n = int(np.floor(ts[-1] - ts[0] + 1e-9)) + 1
    g = ts[0] + np.arange(n)
    idx, k = np.empty(n, int), 0
    for m in range(n):
        while k + 1 < len(ts) and ts[k + 1] <= g[m]:
            k += 1
        idx[m] = k
    return g, idx


def ramp_samples(ts, I):
    """Raw sample i is a ramp sample when the current range over the raw samples from the last one strictly before
    ts_i - RAMP_S up to i exceeds RAMP_C."""
    r = np.zeros(len(I), bool)
    for i in range(len(I)):
        k = i
        while k > 0 and ts[k] >= ts[i] - RAMP_S:
            k -= 1
        seg = I[k:i + 1]
        r[i] = seg.max() - seg.min() > RAMP_C
    return r


def base_levels(q, C1, Q1, C2, eps=None):
    two = abs(C1 - C2) > 1e-9
    n = len(q)
    eps = np.full(n, EPS) if eps is None else np.asarray(eps, float)
    d, v = np.ones((n, 5)), np.full((n, 5), -BIG)
    for i, x in enumerate(q):
        S = set()
        inQ, in80 = two and abs(x - Q1) <= eps[i], abs(x - 80.0) <= eps[i]
        if inQ:
            S |= {C1, C2, 0.0}
        if in80:
            S |= {C2 if two else C1, 1.0, 0.0}
        if not (inQ or in80):
            S.add(1.0 if x >= 80.0 else (C2 if two and x >= Q1 else C1))
        for k, y in enumerate(sorted(S)):
            d[i, k], v[i, k] = y, BIG
    return d, v


# ---------------------------------------------------------------- RTAMT
_SPECS = {}


def ev(formula, data):
    names = tuple(sorted(k for k in data if k != "time"))
    key = (formula, names)
    if key not in _SPECS:
        s = rtamt.StlDiscreteTimeOfflineSpecification()
        for x in names:
            s.declare_var(x, "float")
        s.declare_var("out", "float")
        s.spec = "out = " + formula
        s.parse()
        _SPECS[key] = s
    tr = _SPECS[key].evaluate(data)
    return np.array([r[1] for r in tr])


def F(variant, two, mode):
    A1 = "once(gL > 0)"
    s2 = f"once((gqh > 0) or (({A1}) and (gLn < 0)) or ((gql > 0) and (gc2 > 0) and (gLn < 0)))"
    A2 = f"once((gL > 0) and once[1:1]({s2}))" if two else A1
    lev = [f"((v{k} > 0) and (((t{k} - abs(I - d{k})) / n{k}) >= 0))" for k in range(5)]
    if variant == "adv":
        lev += [f"(({A1}) and (((tc2 - abs(I - c2)) / nc2) >= 0))", f"(({A1}) and (((tz - abs(I)) / nz) >= 0))",
                f"(({A2}) and (((tz - abs(I)) / nz) >= 0))", f"(({A2}) and (((t1 - abs(I - 1)) / n1) >= 0))"]
        up = (f"((not({A1})) and (((um0 + ut0 - I) / un0) >= 0)) or "
              f"(({A1}) and (not({A2})) and (((um1 + ut1 - I) / un1) >= 0)) or "
              f"(({A2}) and (((um2 + ut2 - I) / un2) >= 0))")
    else:
        up = "(((um0 + ut0 - I) / un0) >= 0)"
    ris = " and (gris < 0)" if mode == "viol" else ""
    sgl = " or (gsgl > 0)" if mode == "viol" else ""
    out = {
        "lev": f"historically(((gL < 0) and (gG < 0) and (gst > 0){ris}) -> (once[0:{T_P}]({' or '.join(lev)}){sgl}))",
        "up": f"historically(((gG < 0) and (gst > 0){ris}) -> (once[0:{T_P}]({up}){sgl}))",
        "mon": "historically(((gLm > 0) and once[1:1](gLm > 0) and (gG < 0) and (gin < 0)) -> "
               "(((kt - (I - prev(I))) / kn) >= 0))",
        "volt": "historically((gG < 0) -> (((vo - V) / nv) >= 0))",
        "end": f"(gq78 > 0) or ({A2 if variant == 'adv' else '(gq78 > 0)'})",
        "A1": A1, "A2": A2, "s2": s2 if two else A1,
    }
    return out


def rt_charge(ts, V, I, q, C1, Q1, C2, variants=("hold", "adv")):
    two = abs(C1 - C2) > 1e-9
    g, j = zoh(ts)
    n = len(g)
    Ig, Vg, qg, age, t = I[j], V[j], q[j], g - ts[j], g - ts[0]
    ramp = ramp_samples(ts, I)
    G = (age > T_R) | (ramp[j] & (age > RAMP_S))
    base = {"time": list(range(n)), "I": Ig, "V": Vg, "one": np.full(n, BIG)}
    # L+ with taper hysteresis, built by RTAMT
    Lh = ev("(((I - prev(I)) <= kap) and (gVH > 0)) since (gVP > 0)",
            {**base, "kap": np.full(n, KAPPA), "gVP": B(Vg >= VL_P), "gVH": B(Vg >= VL_P - M.DV_H)}) >= 0
    # strict guard L- with its own hysteresis DV_S (v3)
    Ls = ev("(((I - prev(I)) <= kap) and (gVH > 0)) since (gVP > 0)",
            {**base, "kap": np.full(n, KAPPA), "gVP": B(Vg >= VL_S), "gVH": B(Vg >= VL_S - M.DV_S)}) >= 0
    gVS, gVP = Vg >= VL_S, Vg >= VL_P
    # throughput uncertainty of the held sample (v3): held current x (age + previous raw interval, capped at the gap)
    dprev = np.diff(ts, prepend=ts[0])[j]
    dq = 100.0 * np.clip(Ig, 0, None) * (age + np.minimum(dprev, 60.0)) / 3600.0
    winmin = np.array([Ig[max(0, m - T_R):m + 1].min() for m in range(n)])
    prevI = np.concatenate([[-np.inf], Ig[:-1]])
    rising = (Ig - winmin > RAMP_C) & (Ig >= prevI - TAU_ABS)
    if getattr(M, "RAMP_RAW", False):
        # v6 (2026-11-16): R on raw samples, re-implemented with a loop: the held raw sample k is not below raw
        # sample k-1 by more than TAU_ABS and exceeds the smallest raw current with time in [g - T_R, g] (at least
        # the held sample) by more than RAMP_C
        rmin, rprev = np.empty(n), np.empty(n)
        for gi in range(n):
            k = j[gi]
            a = k
            while a > 0 and ts[a - 1] >= g[gi] - T_R:
                a -= 1
            rmin[gi], rprev[gi] = I[a:k + 1].min(), I[k - 1] if k > 0 else I[0]
        rising = (Ig - rmin > RAMP_C) & (Ig >= rprev - TAU_ABS)
    single = j == j[np.maximum(np.arange(n) - T_P, 0)]
    inband = np.abs(qg - 80.0) <= EPS
    if two:
        inband |= np.abs(qg - Q1) <= EPS
    com = {"gG": B(G), "gst": B(t >= T_R), "gris": B(rising), "gsgl": np.where(single, 0.0, -BIG), "gin": B(inband),
           "gqh": B(qg >= Q1 + EPS), "gql": B(qg >= Q1 - EPS), "gc2": B(np.abs(Ig - C2) <= dl(C2)),
           "gq78": B(qg >= 80.0 - EPS)}
    res = {"G": G, "Lh": Lh, "Ls": Ls, "n": n}
    for variant in variants:
        for mode in ("viol", "sat", "nom"):
            s = SG[mode]
            L = Lh if mode == "viol" else Ls
            Ln = {"viol": gVS, "sat": gVP, "nom": Ls}[mode]
            Lm = {"viol": gVS, "sat": gVP, "nom": gVS}[mode]
            d, v = base_levels(qg, C1, Q1, C2, np.maximum(EPS + s * dq, 0.0))
            Dm0 = np.max(np.where(v > 0, d, -np.inf), axis=1)
            Dm1 = np.maximum(Dm0, C2)
            Dm2 = np.maximum(Dm1, 1.0)
            data = dict(base, **com, gL=B(L), gLn=B(Ln), gLm=B(Lm), kt=np.full(n, KAPPA + s * TAU_ABS), kn=np.full(n, KAPPA),
                        vo=np.full(n, V_OV + s * 0.001), nv=np.full(n, NU_OV),
                        c2=np.full(n, C2), tc2=np.full(n, dl(C2) + s * ta(C2)), nc2=np.full(n, dl(C2)),
                        tz=np.full(n, dl(0.0) + s * ta(0.0)), nz=np.full(n, dl(0.0)),
                        t1=np.full(n, dl(1.0) + s * ta(1.0)), n1=np.full(n, dl(1.0)))
            for k in range(5):
                data[f"d{k}"], data[f"v{k}"] = d[:, k], v[:, k]
                data[f"t{k}"], data[f"n{k}"] = dl(d[:, k]) + s * ta(d[:, k]), dl(d[:, k])
            for k, Dm in enumerate((Dm0, Dm1, Dm2)):
                data[f"um{k}"], data[f"ut{k}"], data[f"un{k}"] = Dm, dl(Dm) + s * ta(Dm), dl(Dm)
            data = {k: (list(map(float, x)) if k != "time" else x) for k, x in data.items()}
            for c, f in F(variant, two, mode).items():
                if c in ("A1", "A2", "s2") and (variant != "adv"):
                    continue
                res[(variant, mode, c)] = ev(f, data)
    # evidence (variant-independent), guard V >= VL_P without hysteresis, as in evidence()
    data = dict(base, **com, gL=B(gVS), gLn=B(gVP), gLp=B(gVP), gq82=B(qg >= 80.0 + EPS), gc1=B(np.abs(Ig - C1) <= dl(C1)),
                gcs=B(np.abs(Ig - C2) <= dl(C2)))
    data = {k: (list(map(float, x)) if k != "time" else x) for k, x in data.items()}
    A2p = F("adv", two, "nom")["A2"]
    e2 = f"once((gq82 > 0) or ({A2p}))"
    win = f"historically[0:{T_E}]({{P}}) and once[{T_E}:{T_E}](one > 0)"
    if two:
        e1 = "once((gqh > 0) or (gL > 0))"
        b2 = "once((gql > 0) or (gLp > 0))"
        steps = [(e1, f"not(once[1:1]({e1}))", "gc1"), (e2, f"once[1:1]({b2}) and not(once[1:1]({e2}))", "gcs")]
    else:
        steps = [(e2, f"not(once[1:1]({e2}))", "gc1")]
    E = []
    for end, inside, gc in steps:
        P = f"(gLp < 0) and (gG < 0) and ({inside}) and ({gc} > 0)"
        ended = ev(end, data)[-1] > 0
        seen = ev(f"once({win.format(P=P)})", data)[-1] > 0
        E.append((bool(ended), bool(seen)))
    res["evidence"] = E
    return res


def rt_verdict(R, variant, gap_t, t, q):
    rho, cl, first = {}, {}, None
    for c in M.CLAUSES:
        tv_, ts_, tn_ = R[(variant, "viol", c)], R[(variant, "sat", c)], R[(variant, "nom", c)]
        if c == "end":
            fv, fs, rn = tv_[-1] < 0, ts_[-1] < 0, (1.0 if tn_[-1] >= 0 else -1.0)
            tv = float(t[-1]) if fv else None
            qv = float(q[-1]) if fv else None
        else:
            bad = np.flatnonzero(tv_ < 0)
            fv = bad.size > 0
            tv, qv = (float(t[bad[0]]), float(q[bad[0]])) if fv else (None, None)
            fs = bool((ts_ < 0).any())
            rn = float(tn_[-1]) if tn_[-1] < BIG / 10 else float("inf")
        rho[c] = rn
        cl[c] = "viol" if fv else ("inc" if fs else "sat")
        if fv and (first is None or tv < first[1]):
            first = (c, tv, qv)
    if first is not None and (gap_t is None or first[1] <= gap_t):
        vd = "viol"
    elif gap_t is not None:
        vd = "inc_gap"
    elif "inc" in cl.values():
        vd = "inc"
    elif any(e and not s for e, s in R["evidence"]):
        vd = "vac"
    else:
        vd = "sat"
    return rho, cl, vd, first


def same(a, b):
    return (a == b) or (np.isfinite(a) and np.isfinite(b) and abs(a - b) <= 1e-6)


def main():
    outp = sys.argv[1] if len(sys.argv) > 1 else "check_rtamt_v3_out.csv"
    pol = {}
    with open(os.path.join(M.IET, "data/processed/severson_features.csv")) as fh:
        for r in csv.DictReader(fh):
            pol[(r["batch"], int(r["cell"]))] = (float(r["C1"]), float(r["Q1"]), float(r["C2"]))
    c436 = {("2018-04-12", c) for c in (7, 10, 16, 45)}
    rows, t0, tally = [], time.time(), {}
    for (b, c), (C1, Q1, C2) in sorted(pol.items()):
        odd = os.environ.get("CELLS") == "odd"      # second pass: odd cells, cycle 300 only
        if (c % 2 == 0 if odd else (c % 2 and (b, c) not in c436)) or (odd and (b, c) in c436):
            continue
        p = os.path.join(M.IET, "data/processed", b, f"cell{c:03d}.npz")
        if not os.path.exists(p):
            continue
        for n, (t, V, I, T) in M.cell_cycles(b, c):
            if n not in ((300,) if odd else (50, 300, 600)):
                continue
            raw = M.charge_raw(t, V, I)
            if raw is None or len(raw[0]) < 10:
                continue
            S = M.grid(*raw)
            R = rt_charge(*raw, C1, Q1, C2)
            checks = {}
            checks["G"] = bool(np.array_equal(R["G"], S["G"]))
            checks["Lplus"] = bool(np.array_equal(R["Lh"], M.hysteresis(S["V"], S["I"], M.VL_P)))
            checks["Lminus"] = bool(np.array_equal(R["Ls"], M.hysteresis(S["V"], S["I"], M.VL_S, M.DV_S)))
            ev_np = M.evidence(S, C1, Q1, C2)
            checks["evidence"] = ev_np == R["evidence"]
            for variant in ("hold", "adv"):
                M.VARIANT = variant
                for mode in ("viol", "sat", "nom"):
                    C, end_ok, L, A1, A2 = M.reading(S, C1, Q1, C2, mode)
                    for cl in ("lev", "up", "mon", "volt"):
                        g_, v_ = C[cl]
                        vv = np.where(g_, v_, np.inf)
                        fin = float(vv.min()) if g_.any() else float("inf")
                        bad = np.flatnonzero(vv < 0)
                        tr = R[(variant, mode, cl)]
                        fr = float(tr[-1]) if tr[-1] < BIG / 10 else float("inf")
                        br = np.flatnonzero(tr < 0)
                        checks[f"{variant}.{mode}.{cl}.rho"] = same(fin, fr)
                        checks[f"{variant}.{mode}.{cl}.first"] = (int(bad[0]) if bad.size else None) == (
                            int(br[0]) if br.size else None)
                        rows.append([b, c, n, C1, Q1, C2, variant, mode, cl, fin, fr,
                                     int(bad[0]) if bad.size else "", int(br[0]) if br.size else ""])
                    checks[f"{variant}.{mode}.end"] = end_ok == bool(R[(variant, mode, "end")][-1] >= 0)
                    if variant == "adv":
                        for nm, arr in (("A1", A1), ("A2", A2)):
                            checks[f"adv.{mode}.{nm}"] = bool(np.array_equal(arr, R[("adv", mode, nm)] > 0))
                        Lneg = {"viol": S["V"] >= M.VL_S, "sat": S["V"] >= M.VL_P, "nom": L}[mode]
                        _, _, s2 = M.advance(L, S["q"], S["I"], C1, Q1, C2, Lneg=Lneg)
                        checks[f"adv.{mode}.s2"] = bool(np.array_equal(s2, R[("adv", mode, "s2")] > 0))
                res = M.verdict(S, C1, Q1, C2)
                rho, cl_, vd, first = rt_verdict(R, variant, S["gap_t"], S["t"], S["q"])
                checks[f"{variant}.verdict"] = (vd == res["verdict"] and cl_ == res["clause"]
                                                and all(same(rho[k], res["rho"][k]) for k in rho)
                                                and (first == res["first"] or (vd != "viol" and res["first"] is None)))
            for k, ok in checks.items():
                tally.setdefault(k, [0, 0])
                tally[k][0] += int(ok)
                tally[k][1] += 1
                if not ok:
                    print("DISAGREE", b, c, n, (C1, Q1, C2), k, flush=True)
            print(b, c, n, f"{time.time() - t0:.0f}s", flush=True)
    with open(outp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["batch", "cell", "cycle", "C1", "Q1", "C2", "variant", "reading", "clause", "rho_numpy",
                    "rho_rtamt", "first_numpy", "first_rtamt"])
        w.writerows(rows)
    print("charges", len({(r[0], r[1], r[2]) for r in rows}))
    tot = [0, 0]
    for k in sorted(tally):
        print(f"  {k:28s} {tally[k][0]}/{tally[k][1]}")
        tot[0] += tally[k][0]
        tot[1] += tally[k][1]
    print("TOTAL", f"{tot[0]}/{tot[1]}")


if __name__ == "__main__":
    main()
