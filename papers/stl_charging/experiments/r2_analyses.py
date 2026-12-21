"""Review r2 (2026-11-15) analyses on existing result files (seconds; no monitor rerun except part D).
A  S3: correctness of the two-valued monitor on the edits where the band is conclusive / inconclusive (matched subset),
   by family (level and early switch; late switch) and truth (in/out of tolerance).
B  S5: miscoverage on limited charges for reach (uncalibrated), persistence and point (split pooled, same splits and
   seed as s5_calibrate.py); flag-everything baseline; AUROC of 78 - q for "limited".
C  S2a: BMS baseline (V > 3.605 V, I > 1.03 max(C1, C2), T > 45 C, raw samples) with uniform crediting; STL
   inconclusive share on unedited charges.
D  S2b aged U4: the STL runs that are not violated; is A1 (permissive reading) set when the rest starts?
Output: results/R2_ANALYSES.md, results/r2_analyses.json
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.join(HERE, "..")
import s5_calibrate as C
import s5_split as SP


def wil(k, n):
    lo, hi = SP.wilson(k, n)
    return [round(100 * lo, 1), round(100 * hi, 1)]


def part_a(L, out):
    import s3_band as S3
    import stl_monitor as MM
    R = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
    pol = pd.read_csv(os.path.join(MM.COMP, "data/processed/severson_features.csv"))
    C1 = {(b, int(c)): v for b, c, v in zip(pol.batch, pol.cell, pol.C1)}
    U = R[R.pert == "noise0"].copy()
    U["o"] = U.orig.map(S3.cls)
    base = U[U.fault == "none"].set_index(["conf", "batch", "cell", "cycle"]).o
    E = U[(U.fault != "none") & U.conf.isin(["band", "two_valued"])].copy()
    E["base"] = [base.get((cf, b, c, n)) for cf, b, c, n in zip(E.conf, E.batch, E.cell, E.cycle)]
    E = E[E.base == "ok"]

    def truth(r):
        if r.fault in ("F1a", "F1b"):
            d = abs(C1[(r.batch, r.cell)] * (r.mag - 1.0)) - float(MM.delta(C1[(r.batch, r.cell)]))
        else:
            d = r.mag - MM.EPS
        return "edge" if abs(d) < 1e-9 else ("out" if d > 0 else "in")
    E["truth"] = [truth(r) for r in E.itertuples()]
    E = E[E.truth != "edge"]
    E["family"] = np.where(E.fault == "F2b", "late", "level_early")
    E["correct"] = ((E.truth == "out") & (E.o == "viol")) | ((E.truth == "in") & (E.o == "ok"))
    k = ["batch", "cell", "cycle", "fault", "mag"]
    B = E[E.conf == "band"].set_index(k)
    T = E[E.conf == "two_valued"].set_index(k)
    J = B[["o", "truth", "family", "correct"]].join(T[["o", "correct"]], rsuffix="_tv", how="inner")
    rows = []
    for (fam, tr), g in J.groupby(["family", "truth"]):
        bc = g[g.o != "inc"]
        bi = g[g.o == "inc"]
        rows.append({"family": fam, "truth": tr, "runs": len(g), "band_conclusive": len(bc),
                     "band_correct": int(bc.correct.sum()), "tv_correct_on_band_conclusive": int(bc.correct_tv.sum()),
                     "band_inconclusive": len(bi), "tv_correct_on_band_inconclusive": int(bi.correct_tv.sum()),
                     "tv_conclusive_all": int((g.o_tv != "inc").sum()), "tv_correct_all": int(g.correct_tv.sum())})
    A = pd.DataFrame(rows)
    out["A"] = A.to_dict("records")
    L += ["## A. S3 matched subset (band vs two-valued on the same edited charges, noise0)", "",
          A.to_markdown(index=False), ""]


def part_b(L, out):
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R["q_lo"] = R.q_lo.astype(float)
    R["band"] = R.cycle.map(C.band)
    iv, y = C.intervals(R)
    S = {m: np.array([C.score(a, b, c) for a, b, c in zip(lo, hi, y)]) for m, (lo, hi) in iv.items()}
    lim = y < C.CAP
    res = {"n": int(len(R)), "n_limited": int(lim.sum()), "base_rate_limited": float(lim.mean())}
    # replicate the split loop of s5_calibrate.main (same seed and order) and score limited charges only
    cells = R[["batch", "cell"]].drop_duplicates().to_numpy()
    rng = np.random.default_rng(20261115)
    key = R.batch + "|" + R.cell.astype(str)
    rows = []
    for meth in S:
        for calset in ("young", "pooled"):
            for rep in range(5):
                idx = rng.permutation(len(cells))
                cal = {f"{b}|{c}" for b, c in cells[idx[: len(cells) // 2]]}
                is_cal = key.isin(cal).to_numpy()
                sel = is_cal & ((R.cycle <= 100).to_numpy() if calset == "young" else True)
                s = np.sort(S[meth][sel])
                kq = s[min(len(s) - 1, int(np.ceil((len(s) + 1) * (1 - C.ALPHA))) - 1)]
                te = ~is_cal & lim
                for b in list(R.band.unique()) + ["all"]:
                    ii = np.flatnonzero(te & ((R.band == b).to_numpy() if b != "all" else True))
                    rows.append({"method": meth, "calset": calset, "band": b, "rep": rep, "k": kq,
                                 "miss": int((S[meth][ii] > kq + 1e-9).sum()), "n": len(ii)})
    T = pd.DataFrame(rows).groupby(["method", "calset", "band"]).agg(k=("k", "mean"), miss=("miss", "sum"), n=("n", "sum"))
    T["mis_pct"] = (100 * T.miss / T.n).round(1)
    m0 = {meth: int((S[meth][lim] > 1e-9).sum()) for meth in S}
    res["limited_uncalibrated_miss"] = {m: [m0[m], int(lim.sum()), round(100 * m0[m] / lim.sum(), 1)] for m in m0}
    # flags and AUROC
    lo = R.q_lo.clip(upper=C.CAP).to_numpy()
    flag = lo < C.CAP
    res["flag_reach"] = {"flags": int(flag.sum()), "tp": int((flag & lim).sum()),
                         "precision_pct": round(100 * (flag & lim).sum() / flag.sum(), 1),
                         "always_flag_precision_pct": round(100 * lim.mean(), 1),
                         "flag_share_pct": round(100 * flag.mean(), 1)}

    def auroc(score, pos):
        from scipy.stats import rankdata
        r = rankdata(score)
        npos, nneg = pos.sum(), (~pos).sum()
        return float((r[pos].sum() - npos * (npos + 1) / 2) / (npos * nneg))
    p = np.minimum(R.q_persist.fillna(np.inf), C.CAP).to_numpy()
    m = np.minimum(R.q_point.fillna(np.inf), C.CAP).to_numpy()
    res["auroc_limited"] = {"reach_78_minus_qlo": round(auroc(C.CAP - lo, lim), 3),
                            "persist_78_minus_q": round(auroc(C.CAP - p, lim), 3),
                            "point_78_minus_q": round(auroc(C.CAP - m, lim), 3)}
    out["B"] = res
    out["B_split_limited"] = T.reset_index().to_dict("records")
    L += ["## B. S5 on limited charges", "", json.dumps(res, indent=1), "",
          "Split calibration (five splits, same seed as s5_calibrate.py), miscoverage on the limited test charges:", "",
          T.reset_index().to_markdown(index=False), ""]


def part_c(L, out):
    d = pd.read_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz"))
    d = d[d.mag.isna()]
    rows = []
    for (f, n), g in d.groupby(["fault", "cycle"]):
        cl = g[~g.base_bms]
        rows.append({"fault": f, "cycle": n, "BMS_n": len(cl), "BMS_k": int(cl.bms.sum()),
                     "BMS": round(cl.bms.mean(), 3)})
    T = pd.DataFrame(rows)
    base = d.drop_duplicates(["batch", "cell", "cycle"])
    U = base.groupby("cycle").agg(cells=("cell", "size"), stl_inc=("base_stl", lambda s: s.isin(["inc", "inc_gap"]).mean()),
                                  stl_inc_k=("base_stl", lambda s: int(s.isin(["inc", "inc_gap"]).sum())),
                                  bms_alarm=("base_bms", "mean")).round(3)
    out["C"] = {"bms": T.to_dict("records"), "unedited": U.reset_index().to_dict("records")}
    L += ["## C. S2a BMS baseline (uniform crediting) and STL inconclusive on unedited charges", "", T.to_markdown(index=False),
          "", U.to_markdown(), ""]


def part_d(L, out):
    import stl_monitor as MM
    import fault_injection as FI
    d = pd.read_csv(os.path.join(ROOT, "results/s2b_runs.csv.gz"))
    tr = pickle.load(open(os.path.join(HERE, "out/s2b_traces.pkl"), "rb"))
    g = d[(d.regime == "aged") & (d.fault == "U4")]
    rows = []
    for x in g.itertuples():
        t, V, I, T = (np.asarray(tr[("aged", x.policy)]["U4"][k], float) for k in "tVIT")
        w = FI.charge_window(t, V, I, T)
        t, V, I = t[w], V[w], I[w]
        raw = MM.charge_raw(t, V, I)
        S = MM.grid(*raw)
        C, _, Lg, A1, A2 = MM.reading(S, x.C1, x.Q1, x.C2, "viol")
        t0 = 60.0 * t[np.flatnonzero(I > MM.I_ON)[0]]
        j = int(np.searchsorted(S["t"], x.onset - t0)) if pd.notna(x.onset) else None
        a1 = bool(A1[min(j, len(A1) - 1)]) if j is not None else None
        MM.VARIANT = "hold"
        hv = MM.verdict(S, x.C1, x.Q1, x.C2)["verdict"]
        MM.VARIANT = "adv"
        rows.append({"policy": x.policy, "stl": x.stl, "A1_at_rest": a1, "hold_verdict": hv})
    D = pd.DataFrame(rows)
    out["D"] = D.groupby(["stl", "A1_at_rest", "hold_verdict"]).size().reset_index(name="n").to_dict("records")
    L += ["## D. S2b aged U4: A1 (permissive) at the rest onset, and the verdict without advance (hold)", "",
          D.groupby(["stl", "A1_at_rest", "hold_verdict"]).size().reset_index(name="n").to_markdown(index=False), ""]


def main():
    import stl_monitor as MM
    sys.path.insert(1, os.path.join(MM.COMP, "experiments"))
    L, out = ["# Review r2 analyses (experiments/r2_analyses.py, 2026-11-15)", ""], {}
    for p in (part_a, part_b, part_c, part_d):
        p(L, out)
    json.dump(out, open(os.path.join(ROOT, "results/r2_analyses.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "results/R2_ANALYSES.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
