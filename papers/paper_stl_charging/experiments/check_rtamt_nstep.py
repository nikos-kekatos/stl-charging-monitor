"""Independent RTAMT cross-check of the N-step monitor (stl_monitor.py v5: reading_n, advance_n, evidence_n, verdict_n)
on synthetic four-step charges (2026-11-16). N-step variant of check_rtamt_v3.py (two steps, Appendix A).

Charges: nstep_synth.synth_charge from recorded single-step Severson charges (cycles 50 and 300) under seven declared
four-step policies (switches 20/40/60 %): 3.6-6-5.6-4.755 (non-monotone), 7-4.8-4.8-3.652 and 8-4.4-4.4-3 (equal
merge), 5.2-5.2-5.2-4.16 (two equal merges), 4.8-5.2-5.2-4.9, 5.6-5.6-4.8-4.8, 5.2-5.25-5.3-4 (unobservable chain
merged into one step with three levels), plus the edits F1a, F2a, F3, F9 of nstep_synth.inject_n on cycle 50 (to
have violations and their first indices) and limit episodes with early starts in steps 1, 2 and all steps
(limit_edit, to raise A_k for k >= 2 inside the fast phase). Variants hold and adv, readings viol/sat/nom.

Taken from the module: charge_raw (the raw charge) and declared() (the merge of the declaration, non-temporal).
Re-implemented here without calling the module: 1 s zero-order hold, ramp samples and G, dq, the rising exemption and
the single-raw-sample rule (precomputed Boolean inputs; v6: R on raw samples when the module has RAMP_RAW on), the admissible base levels per point (bands in order, a later
band replacing an earlier one, the 80 % band last), the admissible sets of the advance flags, Dmax for the up clause
(computed pointwise from the RTAMT advance flags).
Built by RTAMT (discrete time, 1 s), in stages whose Boolean outputs are thresholded and passed on:
  1. L+ / L- = ((I - prev(I)) <= KAPPA and V >= VL - DV) since (V >= VL)
  2. A1 = once L; s(k+1) = once(q >= Sk + EPS or (Ak and not L') or (q >= Sk - EPS and mu(k+1) and not L'));
     A(k+1) = once(L and once[1:1] s(k+1))  (nested formulas, one per k)
  3. lev/up/mon/volt = historically(guard -> ...), once[0:T_P] for lev and up; end = (q >= 78) or An at the last point
  4. evidence: ek = once(q >= Sk + EPS or Ak) (flags on V >= VL_S, negated on V >= VL_P), b2 = once(q >= S1 - EPS or
     V >= VL_P), bk = once(q >= S(k-1) - EPS or (V >= VL_P and once[1:1] b(k-1))); seen = once(historically[0:T_E](Pk)
     and once[T_E:T_E](true)).
Compared: per point G, L+, L-, Ak and sk of every reading; final robustness and first failing index of every clause in
every reading and variant; end; evidence; the verdict (rho, clause outcomes, first).
usage: ../../paper_iet_cps_fastcharge/.venv-rtamt/bin/python check_rtamt_nstep.py [out.csv] [--hust]
(--hust, 2026-11-16: recorded HUST charges under the one-step declaration ending at 78 %; charges_hust())
"""
import csv
import hashlib
import os
import sys
import time

import numpy as np
import rtamt

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nstep_synth as NS
import stl_monitor as M

MOD = os.path.join(HERE, "stl_monitor.py")
print("module", MOD, "md5", hashlib.md5(open(MOD, "rb").read()).hexdigest(), flush=True)

BIG = 1e9
EPS, T_R, T_P, T_E, KAPPA = M.EPS, M.T_R, M.T_P, M.T_E, M.KAPPA
VL_S, VL_P, TAU_REL, TAU_ABS = M.VL_S, M.VL_P, M.TAU_REL, M.TAU_ABS
V_OV, NU_OV, RAMP_C, RAMP_S, END = 3.605, 0.005, 0.2, 1.0, 80.0
SG = {"viol": 1.0, "sat": -1.0, "nom": 0.0}
SW = [20.0, 40.0, 60.0]
POLICIES = [[3.6, 6.0, 5.6, 4.755], [7.0, 4.8, 4.8, 3.652], [8.0, 4.4, 4.4, 3.0], [5.2, 5.2, 5.2, 4.16],
            [4.8, 5.2, 5.2, 4.9], [5.6, 5.6, 4.8, 4.8], [5.2, 5.25, 5.3, 4.0]]
BASES = [("2017-05-12", 3, 4.0), ("2017-05-12", 5, 4.4), ("2017-06-30", 24, 4.8), ("2017-05-12", 6, 4.8),
         ("2017-05-12", 0, 3.6), ("2017-05-12", 4, 4.0), ("2017-05-12", 1, 3.6)]


def dl(C):
    return np.maximum(0.03 * np.asarray(C, float), 0.05)


def ta(C):
    return np.maximum(TAU_REL * np.asarray(C, float), TAU_ABS)


def B(x):
    return np.where(x, BIG, -BIG)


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
    r = np.zeros(len(I), bool)
    for i in range(len(I)):
        k = i
        while k > 0 and ts[k] >= ts[i] - RAMP_S:
            k -= 1
        seg = I[k:i + 1]
        r[i] = seg.max() - seg.min() > RAMP_C
    return r


def base_levels_n(q, P, eps):
    """Admissible base levels per point: interior level set of the step, or the set of the last band (in order,
    the 80 % band last) that contains the point."""
    steps, ends = P["steps"], P["ends"]
    END = P.get("end", 80.0)        # HUST (2026-11-16): end of the fast phase per declaration
    bands = [(x, list(a) + list(b) + [0.0]) for x, a, b in P["bands"]] + [(END, list(steps[-1]) + [1.0, 0.0])]
    W = max(len(v) for _, v in bands)
    W = max(W, max(len(s) for s in steps))
    n = len(q)
    d, v = np.ones((n, W)), np.full((n, W), -BIG)
    for i, x in enumerate(q):
        S = None
        for c, vals in bands:
            if abs(x - c) <= eps[i]:
                S = vals
        if S is None:
            if x >= END:
                S = [1.0]
            else:
                k = 0
                while k < len(ends) - 1 and x >= ends[k]:
                    k += 1
                S = list(steps[k])
        for k, y in enumerate(S):
            d[i, k], v[i, k] = y, BIG
    return d, v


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


def lst(data):
    return {k: (list(map(float, x)) if k != "time" else x) for k, x in data.items()}


def mu(Ig, lv):
    m = np.zeros(len(Ig), bool)
    for c in lv:
        m |= np.abs(Ig - c) <= dl(c)
    return m


def flag_formulas(m):
    A, s = ["once(gL > 0)"], [None]
    for k in range(1, m):
        sk = f"once((gqh{k} > 0) or (({A[k - 1]}) and (gLn < 0)) or ((gql{k} > 0) and (gmu{k} > 0) and (gLn < 0)))"
        A.append(f"once((gL > 0) and once[1:1]({sk}))")
        s.append(sk)
    return A, s


def flags(base, P, qg, Ig, L, Ln):
    m = len(P["steps"])
    data = dict(base, gL=B(L), gLn=B(Ln))
    for k in range(1, m):
        Sk = P["ends"][k - 1]
        data[f"gqh{k}"], data[f"gql{k}"] = B(qg >= Sk + EPS), B(qg >= Sk - EPS)
        data[f"gmu{k}"] = B(mu(Ig, P["steps"][k]))
    data = lst(data)
    Af, sf = flag_formulas(m)
    A = [ev(f, data) > 0 for f in Af]
    s = [np.ones(len(qg), bool)] + [ev(f, data) > 0 for f in sf[1:]]
    return A, s


def rt_charge(ts, V, I, q, P, variants=("hold", "adv")):
    m = len(P["steps"])
    END = P.get("end", 80.0)
    g, j = zoh(ts)
    n = len(g)
    Ig, Vg, qg, age, t = I[j], V[j], q[j], g - ts[j], g - ts[0]
    ramp = ramp_samples(ts, I)
    G = (age > T_R) | (ramp[j] & (age > RAMP_S))
    base = {"time": list(range(n)), "I": Ig, "V": Vg, "one": np.full(n, BIG)}
    Lh = ev("(((I - prev(I)) <= kap) and (gVH > 0)) since (gVP > 0)",
            lst({**base, "kap": np.full(n, KAPPA), "gVP": B(Vg >= VL_P), "gVH": B(Vg >= VL_P - M.DV_H)})) >= 0
    Ls = ev("(((I - prev(I)) <= kap) and (gVH > 0)) since (gVP > 0)",
            lst({**base, "kap": np.full(n, KAPPA), "gVP": B(Vg >= VL_S), "gVH": B(Vg >= VL_S - M.DV_S)})) >= 0
    gVS, gVP = Vg >= VL_S, Vg >= VL_P
    dprev = np.diff(ts, prepend=ts[0])[j]
    dq = 100.0 * np.clip(Ig, 0, None) * (age + np.minimum(dprev, 60.0)) / 3600.0
    winmin = np.array([Ig[max(0, k - T_R):k + 1].min() for k in range(n)])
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
    inband = np.abs(qg - END) <= EPS
    for x, _, _ in P["bands"]:
        inband |= np.abs(qg - x) <= EPS
    com = {"gG": B(G), "gst": B(t >= T_R), "gris": B(rising), "gsgl": np.where(single, 0.0, -BIG), "gin": B(inband),
           "gq78": B(qg >= END - EPS)}
    adm = [list(P["steps"][k + 1]) + [0.0] for k in range(m - 1)] + [list(P["steps"][-1]) + [0.0, 1.0]]
    res = {"G": G, "Lh": Lh, "Ls": Ls, "n": n}
    for mode in ("viol", "sat", "nom"):
        L = Lh if mode == "viol" else Ls
        Ln = {"viol": gVS, "sat": gVP, "nom": Ls}[mode]
        res[("flags", mode)] = flags(base, P, qg, Ig, L, Ln)
    for variant in variants:
        for mode in ("viol", "sat", "nom"):
            s = SG[mode]
            L = Lh if mode == "viol" else Ls
            Lm = {"viol": gVS, "sat": gVP, "nom": gVS}[mode]
            A, _ = res[("flags", mode)]
            d, v = base_levels_n(qg, P, np.maximum(EPS + s * dq, 0.0))
            Dm = np.max(np.where(v > 0, d, -np.inf), axis=1)
            data = dict(base, **com, gL=B(L), gLm=B(Lm), kt=np.full(n, KAPPA + s * TAU_ABS), kn=np.full(n, KAPPA),
                        vo=np.full(n, V_OV + s * 0.001), nv=np.full(n, NU_OV))
            W = d.shape[1]
            lev = []
            for k in range(W):
                data[f"d{k}"], data[f"v{k}"] = d[:, k], v[:, k]
                data[f"t{k}"], data[f"n{k}"] = dl(d[:, k]) + s * ta(d[:, k]), dl(d[:, k])
                lev.append(f"((v{k} > 0) and (((t{k} - abs(I - d{k})) / n{k}) >= 0))")
            if variant == "adv":
                for k, a in enumerate(adm):
                    data[f"gA{k}"] = B(A[k])
                    for i, y in enumerate(a):
                        data[f"a{k}_{i}"] = np.full(n, y)
                        data[f"ta{k}_{i}"], data[f"na{k}_{i}"] = np.full(n, dl(y) + s * ta(y)), np.full(n, dl(y))
                        lev.append(f"((gA{k} > 0) and (((ta{k}_{i} - abs(I - a{k}_{i})) / na{k}_{i}) >= 0))")
                    Dm = np.where(A[k], np.maximum(Dm, max(a)), Dm)
            data["um"], data["ut"], data["un"] = Dm, dl(Dm) + s * ta(Dm), dl(Dm)
            ris = " and (gris < 0)" if mode == "viol" else ""
            sgl = " or (gsgl > 0)" if mode == "viol" else ""
            F = {"lev": f"historically(((gL < 0) and (gG < 0) and (gst > 0){ris}) -> (once[0:{T_P}]({' or '.join(lev)}){sgl}))",
                 "up": f"historically(((gG < 0) and (gst > 0){ris}) -> (once[0:{T_P}](((um + ut - I) / un) >= 0){sgl}))",
                 "mon": "historically(((gLm > 0) and once[1:1](gLm > 0) and (gG < 0) and (gin < 0)) -> "
                        "(((kt - (I - prev(I))) / kn) >= 0))",
                 "volt": "historically((gG < 0) -> (((vo - V) / nv) >= 0))",
                 "end": f"(gq78 > 0) or (gA{m - 1} > 0)" if variant == "adv" else "(gq78 > 0)"}
            data = lst(data)
            for c, f in F.items():
                res[(variant, mode, c)] = ev(f, data)
    # evidence: flags on V >= VL_S, negated on V >= VL_P
    Ae, _ = flags(base, P, qg, Ig, gVS, gVP)
    data = dict(base, **com, gLp=B(gVP))
    for k in range(m):
        data[f"gAe{k}"] = B(Ae[k])
        data[f"gqe{k}"] = B(qg >= P["ends"][k] + EPS)
        data[f"gm{k}"] = B(mu(Ig, P["steps"][k]))
        if k:
            data[f"gqb{k}"] = B(qg >= P["ends"][k - 1] - EPS)
    data = lst(data)
    b = [None, "once((gqb1 > 0) or (gLp > 0))"] if m > 1 else [None]
    for k in range(2, m):
        b.append(f"once((gqb{k} > 0) or ((gLp > 0) and once[1:1]({b[k - 1]})))")
    win = f"historically[0:{T_E}]({{P}}) and once[{T_E}:{T_E}](one > 0)"
    E = []
    for k in range(m):
        e = f"once((gqe{k} > 0) or (gAe{k} > 0))"
        inside = f"not(once[1:1]({e}))" if k == 0 else f"once[1:1]({b[k]}) and not(once[1:1]({e}))"
        Pk = f"(gLp < 0) and (gG < 0) and ({inside}) and (gm{k} > 0)"
        E.append((bool(ev(e, data)[-1] > 0), bool(ev(f"once({win.format(P=Pk)})", data)[-1] > 0)))
    res["evidence"] = E
    return res


def rt_verdict(R, variant, gap_t, t, q):
    rho, cl, first = {}, {}, None
    for c in M.CLAUSES:
        tv_, ts_, tn_ = R[(variant, "viol", c)], R[(variant, "sat", c)], R[(variant, "nom", c)]
        if c == "end":
            fv, fs, rn = tv_[-1] < 0, ts_[-1] < 0, (1.0 if tn_[-1] >= 0 else -1.0)
            tv, qv = (float(t[-1]), float(q[-1])) if fv else (None, None)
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


def limit_edit(P, x, ks):
    """Test signal for the advance flags: in each declared step k of ks, a limit episode (V = 3.6 V, current tapering
    to 0.7 of the level) for 3 % of throughput from 8 % before the step's end, then the next declared step's level
    (early start); for the last step a rest of 5 samples and the remaining samples at 1C instead. The edit changes the
    throughput, so later steps can fall outside their bands (LIM0 on 3.6-6-5.6-4.755 and 8-4.4-4.4-3 is violated by
    lev at a later step); that is part of the check, not a monitor error."""
    t, V, I, T = (np.asarray(y, float).copy() for y in x)
    q = NS.throughput(60.0 * t, I)
    m = len(P["steps"])
    for k in ks:
        e, L = P["ends"][k], P["steps"][k][0]
        w = np.flatnonzero((q >= e - 8.0) & (q < e - 5.0) & (I > M.I_ON))
        if not w.size:
            continue
        V[w] = 3.6
        I[w] = L * (1.0 - 0.3 * np.linspace(0, 1, len(w)))
        nx = np.flatnonzero((q >= e - 5.0) & (q < e) & (I > M.I_ON))
        if k + 1 < m:
            I[nx] = P["steps"][k + 1][0]
        else:
            I[nx[:5]] = 0.0
            I[nx[5:]] = 1.0
    return t, V, I, T


def charges():
    for (b, c, C0), lv in zip(BASES, POLICIES):
        P = M.declared(lv, SW)
        for n, (t, V, I, T) in M.cell_cycles(b, c):
            if n > 300:
                break
            if n not in (50, 300):
                continue
            x = NS.synth_charge(t, V, I, T, C0, lv, SW)
            yield f"{b}/{c}/{n}", "-".join(f"{y:g}" for y in lv), "none", P, x
            if n == 50:
                for f in ("F1a", "F2a", "F3", "F9"):
                    try:
                        y, _ = NS.inject_n(f, P, *x)
                    except (IndexError, ValueError):
                        continue
                    yield f"{b}/{c}/{n}", "-".join(f"{z:g}" for z in lv), f, P, y
                m = len(P["steps"])
                for ks in ([0], [1], list(range(m))):
                    if max(ks) < m:
                        yield (f"{b}/{c}/{n}", "-".join(f"{z:g}" for z in lv), "LIM" + "".join(map(str, ks)), P,
                               limit_edit(P, x, ks))


def charges_hust():
    """HUST (2026-11-16): recorded charges of four cells under the declaration 5C to 78 % then 1C (declared([5], [],
    end=78)): cycles 50 and 300, the first and the last charge whose 5C step ends at the voltage limit (V >= 3.5945 V at
    the last 5C sample, data/processed_hust/hust_switch_points.csv), and on cycle 50 the edits F1a, F9 (inject_n on the
    one-step declaration) and F2a (5 % early) / F2a20 (20 % early) placed with the two-step geometry [5, 1] at 78 %."""
    import csv as _csv
    D = os.path.join(M.IET, "data/processed_hust")
    sw = {}
    with open(os.path.join(D, "hust_switch_points.csv")) as fh:
        for r in _csv.DictReader(fh):
            if float(r["V_last_fast"]) >= 3.5945:
                sw.setdefault(int(r["cell"]), []).append(int(r["cycle"]))
    P = M.declared([5.0], [], end=78.0)
    P2 = M.declared([5.0, 1.0], [78.0])
    for c in (0, 12, 40, 76):
        z = np.load(os.path.join(D, "hust", f"cell{c:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        want = {50, 300, min(sw[c]), max(sw[c])}
        for jj, n in enumerate(nos):
            if int(n) not in want:
                continue
            x = [z[k][o[jj]:o[jj + 1]].astype(float) for k in "tVIT"]
            yield f"hust/{c}/{n}", "5C(78%)-1C", "none", P, x
            if int(n) == 50:
                for f, PP, mag in (("F1a", P, None), ("F9", P, None), ("F2a", P2, None), ("F2a20", P2, 20.0)):
                    y, _ = NS.inject_n(f[:3], PP, *x, mag=mag)
                    yield f"hust/{c}/{n}", "5C(78%)-1C", f, P, y


def main():
    outp = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(
        HERE, "check_rtamt_nstep_out.csv" if "--hust" not in sys.argv else "check_rtamt_hust_out.csv")
    rows, t0, tally, verdicts = [], time.time(), {}, {}
    for src, pol, fault, P, (t, V, I, T) in (charges_hust() if "--hust" in sys.argv else charges()):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        R = rt_charge(*raw, P)
        checks = {"G": bool(np.array_equal(R["G"], S["G"])),
                  "Lplus": bool(np.array_equal(R["Lh"], M.hysteresis(S["V"], S["I"], M.VL_P))),
                  "Lminus": bool(np.array_equal(R["Ls"], M.hysteresis(S["V"], S["I"], M.VL_S, M.DV_S))),
                  "evidence": M.evidence_n(S, P) == R["evidence"]}
        for variant in ("hold", "adv"):
            M.VARIANT = variant
            for mode in ("viol", "sat", "nom"):
                C, end_ok, L, A, sk = M.reading_n(S, P, mode)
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
                    rows.append([src, pol, fault, variant, mode, cl, fin, fr, int(bad[0]) if bad.size else "",
                                 int(br[0]) if br.size else ""])
                checks[f"{variant}.{mode}.end"] = end_ok == bool(R[(variant, mode, "end")][-1] >= 0)
                if variant == "adv":
                    Ar, sr = R[("flags", mode)]
                    checks[f"adv.{mode}.A"] = len(A) == len(Ar) and all(np.array_equal(x, y) for x, y in zip(A, Ar))
                    checks[f"adv.{mode}.s"] = len(sk) == len(sr) and all(np.array_equal(x, y) for x, y in zip(sk, sr))
            res = M.verdict_n(S, P)
            rho, cl_, vd, first = rt_verdict(R, variant, S["gap_t"], S["t"], S["q"])
            checks[f"{variant}.verdict"] = (vd == res["verdict"] and cl_ == res["clause"]
                                            and all(same(rho[k], res["rho"][k]) for k in rho)
                                            and (first == res["first"] or (vd != "viol" and res["first"] is None)))
            verdicts[(variant, res["verdict"])] = verdicts.get((variant, res["verdict"]), 0) + 1
            if variant == "adv":
                Anom = M.reading_n(S, P, "nom")[3]
                for k, a in enumerate(Anom):
                    if k and a.any():
                        verdicts[("adv A_k raised, k>=2", k + 1)] = verdicts.get(("adv A_k raised, k>=2", k + 1), 0) + 1
                if res["advanced"]:
                    verdicts[("adv", "advanced")] = verdicts.get(("adv", "advanced"), 0) + 1
        M.VARIANT = "adv"
        for k, ok in checks.items():
            tally.setdefault(k, [0, 0])
            tally[k][0] += int(ok)
            tally[k][1] += 1
            if not ok:
                print("DISAGREE", src, pol, fault, k, flush=True)
        print(src, pol, fault, "steps", len(P["steps"]), M.verdict_n(S, P)["verdict"], f"{time.time() - t0:.0f}s",
              flush=True)
    with open(outp, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["source", "policy", "fault", "variant", "reading", "clause", "rho_numpy", "rho_rtamt",
                    "first_numpy", "first_rtamt"])
        w.writerows(rows)
    print("charges", len({(r[0], r[1], r[2]) for r in rows}), "verdicts", verdicts)
    tot = [0, 0]
    for k in sorted(tally):
        print(f"  {k:28s} {tally[k][0]}/{tally[k][1]}")
        tot[0] += tally[k][0]
        tot[1] += tally[k][1]
    print("TOTAL", f"{tot[0]}/{tot[1]}")


if __name__ == "__main__":
    main()
