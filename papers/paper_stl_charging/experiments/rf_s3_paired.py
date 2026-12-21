"""Red-team 2026-11-18, item 11: paired cell bootstrap of the band against each comparator at matched conclusive
shares. All monitors run on the same S3 charges, so we resample cells once per replicate and compute the difference
(band minus comparator) of each rate on the same resampled cells. Rates as in s3_band_curve.point_and_ci: noise
reversals on unedited and edited charges, reversals under downsampling by two, correctness on level and early-switch
edits outside the tolerance (each monitor on the charges that it decides). 2,000 replicates, seed 0.
Writes results/S3_PAIRED.md and results/s3_paired.csv.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s3_band_curve as BC
import s3_margin as SM
import s3_band as B

ROOT = os.path.join(HERE, "..")
RATES = {"noise_unedited": ("nu_rev", "nu_conc"), "noise_edited": ("ne_rev", "ne_conc"), "ds2_edited": ("ds_rev", "ds_conc"),
         "correct": ("le_ok", "le_conc"), "share": ("ed_conc", "ed_n")}


def counts():
    C = {}
    R = pd.read_csv(os.path.join(ROOT, "results/s3_band_curve.csv.gz"))
    R["mag"] = R.mag.fillna(-1)
    R["c"] = R.verdict.map(B.cls)
    O_all = R[R.pert == "orig"].copy()
    tr = O_all.drop_duplicates(BC.KEY)[BC.KEY].copy()
    tr["truth"] = BC.truth_col(tr)
    O_all = O_all.merge(tr, on=BC.KEY)
    for cname in R.conf.unique():
        O = O_all[O_all.conf == cname]
        P = R[(R.conf == cname) & (R.pert != "orig")].rename(columns={"c": "cp"})
        C[cname] = BC.cell_counts(O, P)
    Mg = pd.read_csv(os.path.join(ROOT, "results/s3_margin.csv.gz"))
    Mg["mag"] = Mg.mag.fillna(-1)
    for m in (0.1, 0.9):
        O = Mg[Mg.pert == "orig"].copy()
        O["c"] = SM.mclass(O.verdict, O.rho_min, m)
        O["truth"] = BC.truth_col(O)
        P = Mg[Mg.pert != "orig"].copy()
        P["cp"] = SM.mclass(P.verdict, P.rho_min, m)
        C[f"margin_m{m:g}"] = BC.cell_counts(O, P)
    Iv = pd.read_csv(os.path.join(ROOT, "results/s3_interval.csv.gz"))
    Iv["mag"] = Iv.mag.fillna(-1)
    for col in ("a1", "a8", "b1", "b2"):
        O = Iv[Iv.pert == "orig"].copy()
        O["c"] = O[col]
        O["truth"] = BC.truth_col(O)
        P = Iv[Iv.pert != "orig"].copy()
        P["cp"] = P[col]
        C[("interval_k" if col[0] == "a" else "clausemargin_k") + col[1:]] = BC.cell_counts(O, P)
    return C


def main():
    C = counts()
    cells = sorted(set().union(*[set(c.index) for c in C.values()]))
    X = {k: v.reindex(cells).fillna(0) for k, v in C.items()}
    rng = np.random.default_rng(0)
    idx = rng.integers(0, len(cells), size=(2000, len(cells)))

    def rate(k, a, b, sel=None):
        A = X[k][a].to_numpy(float)
        Bv = X[k][b].to_numpy(float)
        if sel is None:
            return 100 * A.sum() / max(Bv.sum(), 1)
        return 100 * A[sel].sum(axis=1) / np.clip(Bv[sel].sum(axis=1), 1, None)

    pairs = [("band_s0.5", "margin_m0.9"), ("band_s0.5", "interval_k8"), ("band_s0.5", "ical_k4"),
             ("band_s0.25", "clausemargin_k2"), ("band_s0.25", "ical_k2"),
             ("band_s0", "margin_m0.1"), ("band_s0", "interval_k1"), ("band_s0", "clausemargin_k1"),
             ("band_s0", "ical_k1"), ("band_s0", "isym_k1")]
    rows = []
    for a, b in pairs:
        r = {"band": a, "comparator": b, "share_band": rate(a, *RATES["share"]), "share_comp": rate(b, *RATES["share"])}
        for nm in ("noise_unedited", "noise_edited", "ds2_edited", "correct"):
            ra, rb = rate(a, *RATES[nm]), rate(b, *RATES[nm])
            d = rate(a, *RATES[nm], sel=idx) - rate(b, *RATES[nm], sel=idx)
            r.update({f"{nm}_band": ra, f"{nm}_comp": rb, f"{nm}_diff": ra - rb,
                      f"{nm}_lo": float(np.percentile(d, 2.5)), f"{nm}_hi": float(np.percentile(d, 97.5))})
        rows.append(r)
    T = pd.DataFrame(rows)
    T.to_csv(os.path.join(ROOT, "results/s3_paired.csv"), index=False)
    L = ["# Paired cell bootstrap, band minus comparator (experiments/rf_s3_paired.py)", "",
         f"{len(cells)} cells, 2,000 replicates; rates in per cent; [95 % interval of the difference]. Shares are conclusive "
         "shares of edited charges (x 100).", "",
         "| band | comparator | share band / comp | noise unedited | noise edited | down by 2 | correct |", "|---|---|---|---|---|---|---|"]
    f = lambda r, nm: f"{r[nm + '_band']:.2f} vs {r[nm + '_comp']:.2f}: {r[nm + '_diff']:+.2f} [{r[nm + '_lo']:+.2f}, {r[nm + '_hi']:+.2f}]"
    for r in rows:
        L.append(f"| {r['band']} | {r['comparator']} | {r['share_band']:.1f} / {r['share_comp']:.1f} | {f(r, 'noise_unedited')} | "
                 f"{f(r, 'noise_edited')} | {f(r, 'ds2_edited')} | {f(r, 'correct')} |")
    open(os.path.join(ROOT, "results/S3_PAIRED.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
