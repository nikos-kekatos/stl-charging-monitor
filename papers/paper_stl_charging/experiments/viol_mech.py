"""Mechanism of each adv violation (2026-11-16): which grid point and raw samples trigger it and why the ramp exemption
R, the staleness guard G, the two-sample rule and the band admissions do not cover it.

Attia: every charge with adv_verdict viol in results/attia_s1_cycles.csv.gz (Q_SRC=int).
Severson: the adv violations rated protective by both raters (consensus 2) in
../paper_iet_cps_fastcharge/results/adjudication/adjudication_merged.csv.

For the first failing clause (violation = permissive reading) at its first failing grid point j:
  t, q, I, V of j; held raw sample (index, age, current of the previous two raw samples); band at j (switch S with
  |q - S| <= EPS + dq, the 80 % band, or none) and the levels admitted at j; flags of the guard (G, rising, its two
  conditions I - min_[0,T_R] I > 0.2C and I >= Y I - 0.01C, t >= T_R, L+ ), the raw samples inside [j - T_P, j].
Mechanisms (lev):
  partial dip at a switch: j in the band of a declared switch point (equal-level switches included; not 80 %), the held
    current is between rest
    (> delta(0) + tau(0) = 0.06C) and the lower edge of the larger adjacent level, and a raw sample within 30 s after
    j is back at an admitted adjacent level (the current dips at the boundary and the logger caught it part-way)
  other in-band: any other lev failure inside a declared switching band
  partial dip at a switch outside the band: as a partial dip, with q outside the band but within 5 % of a switch point
    (in aged Attia cycles the integrated throughput runs ahead of the cycler counter Qc, so the switch at Qc = S lies
    beyond S + w in q_int)
  80 % band: lev failure inside the 80 % band
  voltage-limit related: outside the bands, and L+ held within the 30 s before j or V >= VL_P - DV_H at j
  level shortfall outside band / level excess outside band: outside the bands, no limit context, current below /
    above every admitted level
  1C tail: q > 80 + w
Other clauses: volt, mon, up, end by name.
Output: results/viol_mech_attia.csv, results/viol_mech_severson.csv, results/ATTIA_VIOL_MECH.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/viol_mech.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
os.environ.setdefault("Q_SRC", "int")
import attia_stl as AT


def first_fail(S, P):
    M.VARIANT = "adv"
    res = M.verdict_n(S, P)
    if res["verdict"] != "viol":
        return res, None, None
    C, _, L, A, _ = M.reading_n(S, P, "viol")
    c = res["first"][0]
    if c == "end":
        return res, c, len(S["t"]) - 1
    g, v = C[c]
    return res, c, int(np.flatnonzero(g & (v < 0))[0])


def describe(S, raw_ts, raw_I, P, c, j):
    I, V, q, t = S["I"], S["V"], S["q"], S["t"]
    w = M.EPS + S["dq"][j]
    Lp = M.hysteresis(V, I, M.VL_P)
    wmin = M.window_min(I, M.T_R, np.inf)
    prevI = M.prev(I, -np.inf)
    r = int(S["raw"][j])
    win_raw = sorted(set(int(x) for x in S["raw"][max(0, j - M.T_P):j + 1]))
    band, adj = "none", []
    # declared switch points with their raw adjacent levels (equal-level switches included: the cycler still
    # changes step there and the current dips)
    raw_sw = list(zip(P["switches"], P["levels"][:-1], P["levels"][1:]))
    for x, a, b in raw_sw:
        if abs(q[j] - x) <= w:
            band, adj = f"S={x:g}", [a, b]
    near = [(abs(q[j] - x), x, [a, b]) for x, a, b in raw_sw if abs(q[j] - x) <= 5.0]
    near = min(near) if near else None
    if abs(q[j] - M.END_FAST) <= w:
        band, adj = "80", list(P["steps"][-1]) + [1.0]
    D = M.levels_n(q[j:j + 1], P, w)[0]
    D = [float(x) for x in D if np.isfinite(x)]
    k = np.searchsorted(np.asarray(P["ends"][:-1]), q[j], side="right")
    rec = {"clause": c, "t": float(t[j]), "q": round(float(q[j]), 3), "I": round(float(I[j]), 3),
           "V": round(float(V[j]), 4), "w": round(float(w), 3), "band": band, "admitted": "/".join(f"{x:g}" for x in D),
           "raw_idx": r, "age": round(float(S["age"][j]), 2),
           "raw_I_prev2": ",".join(f"{x:.2f}" for x in raw_I[max(0, r - 2):r + 1]),
           "raw_I_next3": ",".join(f"{x:.2f}" for x in raw_I[r + 1:r + 4]),
           "raw_dt_next": round(float(raw_ts[r + 1] - raw_ts[r]), 2) if r + 1 < len(raw_ts) else None,
           "raws_in_window": len(win_raw), "G": bool(S["G"][j]), "t_ge_TR": bool(t[j] >= M.T_R),
           "rise_c1": bool(I[j] - wmin[j] > 0.2), "rise_c2": bool(I[j] >= prevI[j] - M.TAU_ABS),
           "falling": bool(raw_I[r] < raw_I[r - 1] - M.TAU_ABS) if r > 0 else False,
           "Lplus_30s": bool(Lp[max(0, j - 30):j + 1].any()), "step": int(k) + 1,
           "Lplus_in_window": bool(Lp[max(0, j - M.T_P):j].any()), "prev_grid_I": round(float(I[j - 1]), 3),
           "grid_min_TR": round(float(wmin[j]), 3)}
    sel = (raw_ts >= raw_ts[0] + t[j] - M.T_R) & (raw_ts <= raw_ts[0] + t[j])
    rec["raw_min_TR"] = round(float(raw_I[sel].min()), 3) if sel.any() else None
    rec["rising_raw"] = bool(sel.any() and I[j] - raw_I[sel].min() > 0.2 and r > 0 and raw_I[r] >= raw_I[r - 1] - M.TAU_ABS)
    if c != "lev":
        rec["mech"] = {"volt": "voltage-limit related: over-voltage (volt)",
                       "mon": "voltage-limit related: current rise at the limit (mon)"}.get(c, c)
        return rec
    after = (raw_ts > raw_ts[r]) & (raw_ts <= raw_ts[r] + 30.0)
    back = any((np.abs(raw_I[after] - a) <= M.delta(a)).any() for a in adj if a > 0)
    if band.startswith("S="):
        hi = max(adj)
        if 0.06 < I[j] < hi - M.delta(hi) and back:
            rec["mech"] = "partial dip at a switch"
        else:
            rec["mech"] = "other in-band"
    elif band == "80":
        rec["mech"] = "80 % band"
    elif q[j] > M.END_FAST + w:
        rec["mech"] = "1C tail"
    elif near is not None and 0.06 < I[j] < max(near[2]) - M.delta(max(near[2])) and any(
            (np.abs(raw_I[after] - a) <= M.delta(a)).any() for a in near[2] if a > 0):
        rec["mech"] = "partial dip at a switch outside the band (q within 5 % of S)"
        rec["band"] = f"near S={near[1]:g}"
    elif rec["Lplus_30s"] or V[j] >= M.VL_P - M.DV_H:
        rec["mech"] = "voltage-limit related (lev near a limit episode)"
    elif I[j] < min(D):
        rec["mech"] = "level shortfall outside band"
    else:
        rec["mech"] = "level excess outside band"
    return rec


def run_attia():
    R = pd.read_csv(os.path.join(ROOT, "results/attia_s1_cycles.csv.gz"))
    V = R[R.adv_verdict == "viol"]
    F = AT.features().set_index("cell")
    out = []
    for cell, g in V.groupby("cell"):
        r = F.loc[cell]
        lv = [float(r[f"CC{k}"]) for k in range(1, 5)]
        sw = AT.switches(dict(r, cell=cell))
        P = M.declared(lv, sw)
        want = set(g.cycle)
        for n, (t, Vv, I, Q), _ in AT.cycles(cell, np.inf):
            if n not in want:
                continue
            raw = M.charge_raw(t, Vv, I)
            S = M.grid(*raw)
            res, c, j = first_fail(S, P)
            if c is None:
                out.append({"cell": cell, "cycle": n, "mech": "not violated on rerun"})
                continue
            out.append({"cell": cell, "policy": r["policy"], "cycle": n, **describe(S, raw[0], raw[2], P, c, j)})
    return pd.DataFrame(out)


def run_severson():
    A = pd.read_csv(os.path.join(M.IET, "results/adjudication/adjudication_merged.csv"))
    A = A[(A.adv_verdict == "viol") & (A.consensus == 2)]
    pol = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv")).set_index(["batch", "cell"])
    out = []
    for x in A.itertuples():
        p = pol.loc[(x.batch, x.cell)]
        P = M.declared([p.C1, p.C2], [p.Q1], merge="equal")
        for n, (t, Vv, I, T) in M.cell_cycles(x.batch, x.cell):
            if n != x.cycle:
                continue
            raw = M.charge_raw(t, Vv, I)
            S = M.grid(*raw)
            res, c, j = first_fail(S, P)
            rec = {"ID": x.ID, "batch": x.batch, "cell": x.cell, "policy": x.policy, "cycle": n,
                   "adj_clause": x.adv_clause, "A_cause": x.A_cause, "B_cause": x.B_cause}
            rec.update(describe(S, raw[0], raw[2], P, c, j) if c else {"mech": "not violated on rerun"})
            out.append(rec)
            break
    return pd.DataFrame(out)


def main():
    a = run_attia()
    s = run_severson()
    qc = os.path.join(ROOT, "results/attia_s1_cycles_qc.csv.gz")
    if os.path.exists(qc):
        a = a.merge(pd.read_csv(qc)[["cell", "cycle", "adv_verdict", "adv_clause", "adv_q"]].rename(
            columns={"adv_verdict": "qc_verdict", "adv_clause": "qc_clause", "adv_q": "qc_q"}), on=["cell", "cycle"], how="left")
    a.to_csv(os.path.join(ROOT, "results/viol_mech_attia.csv"), index=False)
    s.to_csv(os.path.join(ROOT, "results/viol_mech_severson.csv"), index=False)
    lev_a = a[a.clause == "lev"]
    flags = ["G", "t_ge_TR", "rise_c1", "rise_c2", "falling", "Lplus_30s"]

    def trig(d):
        d = d.copy()
        for c in ("falling", "rise_c1", "rise_c2", "rising_raw", "Lplus_in_window"):
            d[c] = d[c].fillna(False).astype(bool)
        d["trigger"] = np.select(
            [d.falling, ~d.rise_c1 & d.rise_c2, d.rise_c1 & ~d.rise_c2],
            ["held raw sample falling (below the previous raw sample)",
             "rising, but by <= 0.2C over T_R (ramp exemption needs > 0.2C)",
             "rise > 0.2C over T_R but below the previous grid value (not 'rising')"],
            "other (flat held value)")
        return d

    def trig2(d):
        d = d.copy()
        d["context"] = np.select(
            [d.rising_raw & d.Lplus_in_window, d.rising_raw & ~d.Lplus_in_window, ~d.rising_raw & d.Lplus_in_window],
            ["rising on raw samples, not on the grid; window reaches back into a limit episode",
             "rising on raw samples, not on the grid; no limit episode in the window",
             "not rising on raw samples; window reaches back into a limit episode"],
            "not rising on raw samples; no limit episode in the window")
        return d

    lev_a = trig2(trig(lev_a))
    lev_s = trig2(trig(s[s.clause == "lev"])) if (s.clause == "lev").any() else s.iloc[0:0]
    L = ["# Mechanisms of the adv violations (experiments/viol_mech.py)", "",
         "First failing clause of the permissive reading at its first failing grid point j. Columns of the csv files: "
         "results/viol_mech_attia.csv, results/viol_mech_severson.csv (held raw sample, its neighbours, band, admitted "
         "levels, guard flags, raw samples in [j - T_P, j]).", "",
         f"## Attia batch9, Q_SRC=int ({len(a)} violated charges)", "",
         a.mech.value_counts().to_frame("charges").to_markdown(), "",
         "### The same charges with the throughput from the cycler counter (Q_SRC=qc): verdict and median q of the "
         "first violation", "",
         (a.groupby("mech").agg(charges=("cycle", "size"), qc_viol=("qc_verdict", lambda x: int((x == "viol").sum())),
                                q_int_med=("q", "median"), q_qc_med=("qc_q", "median")).round(2).to_markdown()
          if "qc_verdict" in a else "qc run missing"), "",
         "### lev violations: band and admitted set at j", "",
         lev_a.groupby(["mech", "band"]).size().to_frame("charges").to_markdown(), "",
         "### lev violations: why the ramp exemption R does not apply at j (G is false and t >= T_R by construction)", "",
         lev_a.groupby(["mech", "trigger"]).size().to_frame("charges").to_markdown(), "",
         "### lev violations: precise context at j (rising_raw = the held raw sample is not below its predecessor raw "
         "sample and exceeds the smallest raw current of the last T_R s by 0.2C, i.e. R evaluated on raw samples; "
         "limit episode in the window = L+ at one of the grid points j - T_P .. j - 1, whose lev margins enter "
         "O[0,T_P] although the guard exempted them)", "",
         lev_a.groupby(["mech", "context"]).size().to_frame("charges").to_markdown(), "",
         "### lev violations: raw samples inside [j - T_P, j] (two-sample rule: >= 2 needed)", "",
         lev_a.groupby(["mech", "raws_in_window"]).size().to_frame("charges").to_markdown(), "",
         "### lev violations: held sample age at j (s) and gap to the next raw sample", "",
         lev_a.groupby("mech")[["age", "raw_dt_next", "I", "q"]].describe().round(2).T.to_markdown(), "",
         "### Examples (first 12 partial dips)", "",
         lev_a[lev_a.mech == "partial dip at a switch"][["cell", "cycle", "q", "I", "band", "admitted", "raw_I_prev2",
                                                         "raw_I_next3", "age", "raw_dt_next", "trigger"]].head(12).to_markdown(index=False), "",
         "### Per cell", "", a.groupby(["cell", "policy", "mech"]).size().unstack(fill_value=0).to_markdown(), "",
         f"## Severson, adv violations rated protective (consensus 2) in the adjudication ({len(s)} charges)", "",
         s.groupby(["adj_clause", "mech"]).size().to_frame("charges").to_markdown(), "",
         "### lev: trigger at j", "",
         (lev_s.groupby(["mech", "trigger"]).size().to_frame("charges").to_markdown() if len(lev_s) else "none"), "",
         (lev_s.groupby(["mech", "context"]).size().to_frame("charges").to_markdown() if len(lev_s) else "none"), "",
         "### lev rows", "",
         (lev_s[["ID", "batch", "cell", "policy", "cycle", "q", "I", "band", "admitted", "raw_I_prev2", "raw_I_next3",
                 "age", "raws_in_window", "trigger", "context", "mech", "A_cause"]].to_markdown(index=False) if len(lev_s) else "none")]
    open(os.path.join(ROOT, "results/ATTIA_VIOL_MECH.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:60]))


if __name__ == "__main__":
    main()
