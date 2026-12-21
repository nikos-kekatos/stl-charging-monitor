"""S3 equal-coverage comparators (steelman review r2, MAJOR M4, 2026-11-16).

Two abstaining monitors on the clauses of the two-valued configuration of s3_band.py (identical guards in both readings,
no tau, no permissive rules), evaluated on the same charges, edits and perturbations as s3_band.py / s3_margin.py:

(a) interval robustness: every sample carries the interval V +- k eta_V, I +- k eta_I (eta_V = 0.5 mV and
    eta_I = 0.3 % of I, the standard deviations of the S3 noise model); guards (voltage limit, step windows,
    advance flags) and the throughput bands are fixed at their nominal values. For each clause the per-sample
    robustness interval in physical units is computed exactly:
      lev:  max_D (delta(D) - |I - D|) over the declared levels D admissible at the sample; interval ends
            max_D (delta(D) - |I - D| - k eta_I) and max_D (delta(D) - max(|I - D| - k eta_I, 0))  [C]
      up:   Dmax + delta(Dmax) - I -+ k eta_I  [C]
      mon:  I_prev + KAPPA - I -+ 2 k eta_I  [C]
      volt: V_OV - V -+ k eta_V  [V]
    then the persistence window (T_P) and the minimum over guarded samples, end by end. Verdict viol if some clause
    has its upper end below 0 (or the nominal end clause fails), ok if every clause has its lower end above 0;
    otherwise inconclusive. Gaps stay inconclusive.
(b) per-clause margin in physical units: the nominal per-clause robustness rho_c in the units above (uncapped by the
    normalisation; lev and up remain bounded by delta of the level), with margin m_c = k eta_c (eta_c = eta_I for
    lev, up; 2 eta_I for mon; eta_V for volt): viol if some rho_c < -m_c, ok if every rho_c > m_c. (b) is the
    first-order version of (a); they differ where |I - D| < k eta_I.
k is swept; the matched point is the k whose conclusive share on edited charges is closest to the band's.
Metrics: s3_margin.metrics (reversals under noise and downsampling, correctness on edits outside the tolerance).
Output: results/s3_interval.csv.gz, results/S3_INTERVAL.md, results/s3_interval_curve.csv
usage: F2B_EXACT=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s3_interval.py [--summary]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M
import s3_band as B
import s3_margin as SM

ROOT = os.path.join(HERE, "..")
CONF = B.CONF["two_valued"]
ETA_V, ETA_IREL = 0.0005, 0.003
K = [0.0, 0.5, 1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 80, 100]


def clause_series(S, P):
    """Nominal guards and physical per-sample clause terms (lev as level distances)."""
    V, I, q = S["V"], S["I"], S["q"]
    C, end_ok, L, A, sk = M.reading_n(S, P, "nom")
    D = M.levels_n(q, P, np.full(len(q), M.EPS))
    m = len(P["steps"])
    if M.VARIANT == "adv":
        A2, _ = M.advance_n(L, q, I, P, Lneg=L)
        adm = [list(P["steps"][k + 1]) + [0.0] for k in range(m - 1)] + [list(P["steps"][-1]) + [0.0, 1.0]]
        X = np.full((len(q), sum(len(a) for a in adm)), np.nan)
        c = 0
        for Ak, a in zip(A2, adm):
            X[Ak, c:c + len(a)] = a
            c += len(a)
        D = np.concatenate([D, X], axis=1)
    return C, end_ok, D


def interval_classes(S, P, res):
    """Per k: class of (a) and (b)."""
    if res["verdict"] == "inc_gap":
        return ["inc"] * len(K), ["inc"] * len(K)
    end_fail = res["clause"]["end"] == "viol"
    C, _, D = clause_series(S, P)
    I, V = S["I"], S["V"]
    dD = M.delta(np.nan_to_num(D, nan=1.0))
    dist = np.abs(I[:, None] - D)
    Dmax = np.nanmax(D, axis=1)
    eI = ETA_IREL * np.abs(I)
    out_a, out_b = [], []
    base_up = Dmax + M.delta(Dmax) - I
    base_mon = M.prev(I, np.nan) + M.KAPPA - I
    base_volt = M.V_OV - V
    base_lev = np.nanmax(dD - dist, axis=1)

    def agg(g, x):
        x = M.window_max(x, M.T_P, -np.inf)
        return float(x[g].min()) if g.any() else np.inf

    rho = {c: agg(C[c][0], s) for c, s in (("lev", base_lev), ("up", base_up), ("mon", base_mon), ("volt", base_volt))}
    for k in K:
        ei = k * eI
        lo = {"lev": np.nanmax(dD - dist - ei[:, None], axis=1), "up": base_up - ei, "mon": base_mon - 2 * ei,
              "volt": base_volt - k * ETA_V}
        hi = {"lev": np.nanmax(dD - np.maximum(dist - ei[:, None], 0.0), axis=1), "up": base_up + ei,
              "mon": base_mon + 2 * ei, "volt": base_volt + k * ETA_V}
        lo_c = {c: agg(C[c][0], lo[c]) for c in lo}
        hi_c = {c: agg(C[c][0], hi[c]) for c in hi}
        if end_fail or any(v < 0 for v in hi_c.values()):
            a = "viol"
        elif all(v > 0 for v in lo_c.values()):
            a = "ok"
        else:
            a = "inc"
        # (b) first-order margins, using the k eta_I of the median fast current of the charge
        eim = k * ETA_IREL * float(np.median(np.abs(I[I > 1.0]))) if (I > 1.0).any() else k * ETA_IREL
        mc = {"lev": eim, "up": eim, "mon": 2 * eim, "volt": k * ETA_V}
        if end_fail or any(rho[c] < -mc[c] for c in rho):
            b = "viol"
        elif all(rho[c] > mc[c] for c in rho):
            b = "ok"
        else:
            b = "inc"
        out_a.append(a)
        out_b.append(b)
    return out_a, out_b


def job(r):
    sys.path.insert(1, os.path.join(M.IET, "experiments"))
    import fault_injection as FI
    for k, v in CONF.items():
        setattr(M, k, v)
    P = M._two(r["C1"], r["Q1"], r["C2"])
    z = np.load(os.path.join(M.IET, "data/processed", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    A = {k: z[k] for k in "tVIT"}
    rows = []
    for n in B.CYCLES:
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [A[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        for f, mag in B.EDITS:
            if f is None:
                t, V, I = raw[0], raw[1], raw[2]
            else:
                try:
                    (t, V, I, _), _ = FI._inject(f, r["C1"], r["Q1"], r["C2"], *raw, mag=mag)
                except (IndexError, ValueError):
                    continue
            base = {"batch": r["batch"], "cell": r["cell"], "cycle": n, "fault": f or "none", "mag": mag}
            for pert in [("orig", None)] + B.PERT:
                tt, VV, II = (t, V, I) if pert[0] == "orig" else B.perturb(t, V, I, *pert)
                res, S = M.monitor_charge(tt, VV, II, r["C1"], r["Q1"], r["C2"])
                if res is None:
                    continue
                a, b = interval_classes(S, P, res)
                rows.append(dict(base, pert="orig" if pert[0] == "orig" else f"{pert[0]}{pert[1]}", verdict=res["verdict"],
                                 **{f"a{k:g}": x for k, x in zip(K, a)}, **{f"b{k:g}": x for k, x in zip(K, b)}))
    return rows


def summarise():
    R = pd.read_csv(os.path.join(ROOT, "results/s3_interval.csv.gz"))
    R["mag"] = R.mag.fillna(-1)
    O0 = R[R.pert == "orig"].copy()
    O0["truth"] = ["none" if f == "none" else t for f, t in zip(O0.fault, SM.truth_table(O0.assign(mag=O0.mag.replace(-1, np.nan))))]
    P0 = R[R.pert != "orig"].copy()
    rows = []
    two = SM.metrics(O0.assign(c=O0.verdict.map(B.cls)), P0.assign(cp=P0.verdict.map(B.cls)), "two-valued (check)")
    two["k"] = np.nan
    rows.append(two)
    for fam, name in (("a", "interval"), ("b", "clause margin")):
        for k in K:
            col = f"{fam}{k:g}"
            d = SM.metrics(O0.assign(c=O0[col]), P0.assign(cp=P0[col]), f"{name} k={k:g}")
            d["k"], d["family"] = k, name
            rows.append(d)
    Cv = pd.DataFrame(rows)
    # band row with the same metric code (as in s3_margin.summarise)
    S = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
    S = S[S.conf == "band"].copy()
    S["mag"] = S.mag.fillna(-1)
    Ob = S[S.pert == "noise0"].drop_duplicates(["batch", "cell", "cycle", "fault", "mag"]).copy()
    Ob["c"] = Ob.orig.map(B.cls)
    Ob["truth"] = ["none" if f == "none" else t for f, t in zip(Ob.fault, SM.truth_table(Ob.assign(mag=Ob.mag.replace(-1, np.nan))))]
    band = SM.metrics(Ob, S.assign(cp=S.pert_verdict.map(B.cls)), "band")
    Cv = pd.concat([pd.DataFrame([band]), Cv], ignore_index=True)
    for k in ("noise_unedited", "noise_edited", "ds2_edited"):
        Cv[k + "_pct"] = 100 * Cv[k + "_rev"] / Cv[k + "_conc"].clip(lower=1)
    Cv["le_out_correct_of_conc_pct"] = 100 * Cv.le_out_correct / Cv.le_out_conc.clip(lower=1)
    Cv["le_in_correct_of_conc_pct"] = 100 * Cv.le_in_correct / Cv.le_in_conc.clip(lower=1)
    Cv.to_csv(os.path.join(ROOT, "results/s3_interval_curve.csv"), index=False)
    bshare = band["edited_conclusive_share"]
    match = []
    for name in ("interval", "clause margin"):
        g = Cv[Cv.family == name]
        match.append(g.iloc[(g.edited_conclusive_share - bshare).abs().argsort()[:1]])
    cols = ["monitor", "edited_conclusive_share", "noise_unedited_pct", "noise_unedited_rev", "noise_unedited_conc",
            "noise_edited_pct", "noise_edited_rev", "noise_edited_conc", "ds2_edited_pct", "ds2_edited_rev",
            "ds2_edited_conc", "le_out_conc", "le_out_correct", "le_out_n", "le_out_correct_of_conc_pct",
            "le_in_conc", "le_in_correct", "le_in_correct_of_conc_pct"]
    T = pd.concat([Cv[Cv.monitor == "band"]] + match)[cols]
    chk = (O0.verdict.map(B.cls) == O0["a0"]).mean()
    L = ["# S3 equal-coverage comparators (experiments/s3_interval.py; steelman r2 MAJOR M4)", "",
         "(a) interval robustness with V +- k 0.5 mV and I +- k 0.3 % (the S3 noise sd), nominal guards and throughput "
         "bands; (b) per-clause margin in physical units, m_c = k eta_c. Clauses of the two-valued configuration of "
         "s3_band.py. Metrics as in S3_MARGIN.md (s3_margin.metrics).", "",
         f"Check: at k = 0 the interval class equals the two-valued class on {100 * chk:.2f} % of original charges.", "",
         f"Band conclusive share on edited charges: {bshare:.4f}. Matched points: "
         f"{', '.join(m.monitor.iloc[0] for m in match)}.", "",
         T.round(4).to_markdown(index=False), "", "## Curve", "", Cv[cols].round(4).to_markdown(index=False)]
    open(os.path.join(ROOT, "results/S3_INTERVAL.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:12]))


def main():
    sys.path.insert(1, os.path.join(M.IET, "experiments"))
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()
            if abs(x.C1 - x.C2) > 1e-9 and observable(x.C1, x.C2) and x.C1 > 1.05 and (x.batch, int(x.cell)) not in B.EXCL]
    if "--cells" in sys.argv:
        jobs = jobs[:int(sys.argv[sys.argv.index("--cells") + 1])]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    pd.DataFrame(out).to_csv(os.path.join(ROOT, "results/s3_interval.csv.gz"), index=False)
    summarise()


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise()
    else:
        main()
