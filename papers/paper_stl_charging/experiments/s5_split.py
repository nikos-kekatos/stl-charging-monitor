"""S5 split (r1 review, 2026-11-15): the reachable prediction reported separately for limited and censored charges.

Input: results/s4_predictions.csv.gz (cycles > 25, 4.36C cells excluded, as in s5_calibrate.py). Limited = the fast
steps reach V >= VL_S before 78 % (y < 78), censored otherwise.
Reports, by age band and overall:
  - share of cycles whose upper end q_hi is unbounded (inf), on all and on limited charges;
  - miscoverage (TOL = 1 %) and width of the uncalibrated reachable interval on limited and censored charges;
  - the flag "limit possible" (q_lo < 78): recall on limited charges, precision, with Wilson 95 % intervals;
  - persistence with k = 0: share of limited charges for which the previous cycle reached no limit (a miss);
  - the enclosure check: cycles where q_lo of the sound recursion differs from the 41- and 401-point tau grids.
Output: results/S5_SPLIT.md, results/s5_split.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s5_split.py
"""
import json
import os

import numpy as np
import pandas as pd

import s5_calibrate as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)


def block(g):
    y = np.minimum(g.q_lim.fillna(np.inf), C.CAP).to_numpy()
    lo, hi = g.q_lo.to_numpy(float), g.q_hi.fillna(np.inf).to_numpy(float)
    lim = y < C.CAP
    cov = np.array([C.covered(a, b, c, 0.0) for a, b, c in zip(lo, hi, y)])
    wid = np.array([C.width(a, b, 0.0) for a, b in zip(lo, hi)])
    flag = lo < C.CAP
    p = np.minimum(g.q_persist.fillna(np.inf), C.CAP).to_numpy()
    r = {"n": int(len(g)), "n_limited": int(lim.sum()), "n_censored": int((~lim).sum()),
         "qhi_inf_all": float(np.isinf(hi).mean()), "qhi_inf_limited": float(np.isinf(hi[lim]).mean()) if lim.any() else np.nan,
         "mis_limited": float(1 - cov[lim].mean()) if lim.any() else np.nan, "mis_limited_k": int((~cov[lim]).sum()),
         "mis_censored": float(1 - cov[~lim].mean()) if (~lim).any() else np.nan,
         "width_limited": float(wid[lim].mean()) if lim.any() else np.nan,
         "width_censored": float(wid[~lim].mean()) if (~lim).any() else np.nan,
         "recall_k": int((flag & lim).sum()), "recall": float((flag & lim).sum() / max(1, lim.sum())),
         "precision_k": int((flag & lim).sum()), "flags": int(flag.sum()),
         "precision": float((flag & lim).sum() / max(1, flag.sum())),
         "persist_miss_k": int((lim & (p >= C.CAP)).sum()),
         "persist_miss": float((lim & (p >= C.CAP)).sum() / max(1, lim.sum()))}
    r["recall_ci"] = wilson(r["recall_k"], r["n_limited"])
    r["precision_ci"] = wilson(r["precision_k"], r["flags"])
    r["mis_limited_ci"] = wilson(r["mis_limited_k"], r["n_limited"])
    r["persist_miss_ci"] = wilson(r["persist_miss_k"], r["n_limited"])
    return r


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R["band"] = R.cycle.map(C.band)
    out = {"all": block(R)}
    for b, g in R.groupby("band"):
        out[b] = block(g)
    chk = {}
    for col in ("q_lo_g41", "q_lo_g401"):
        if col in R:
            a, b = R.q_lo.to_numpy(float), R[col].to_numpy(float)
            chk[col] = {"differs": int((a != b).sum()), "sound_earlier": int((a < b).sum()),
                        "sound_later": int((a > b).sum()), "max_shift": float(np.nanmax(np.abs(np.where(np.isfinite(a) & np.isfinite(b), b - a, 0.0))))}
    if {"q_lo_g41", "q_lo_g401"} <= set(R.columns):
        a, b = R.q_lo_g41.to_numpy(float), R.q_lo_g401.to_numpy(float)
        chk["g41_vs_g401"] = {"differs": int((a != b).sum())}
    out["enclosure_check"] = chk
    json.dump(out, open(os.path.join(ROOT, "results/s5_split.json"), "w"), indent=1, default=float)
    order = ["all"] + [f"{a}-{b if b < 99999 else 'end'}" for a, b in C.BANDS]
    T = pd.DataFrame({k: out[k] for k in order if k in out}).T
    cols = ["n", "n_limited", "qhi_inf_all", "qhi_inf_limited", "mis_limited", "mis_limited_ci", "mis_censored",
            "width_limited", "width_censored", "recall", "recall_ci", "precision", "precision_ci", "persist_miss",
            "persist_miss_ci"]
    T = T[cols]
    fmt = lambda v: f"[{v[0]:.4f}, {v[1]:.4f}]" if isinstance(v, (tuple, list)) else (f"{v:.4f}" if isinstance(v, float) else v)
    T = T.apply(lambda c: c.map(fmt))
    L = ["# S5 split: reachable prediction on limited and censored charges (experiments/s5_split.py)", "",
         f"{out['all']['n']} cycles > 25; limited = V >= VL_S before 78 %. Uncalibrated reachable interval (TOL 1 %).", "",
         T.to_markdown(), "", f"Enclosure check (cycles where q_lo differs): {chk}"]
    open(os.path.join(ROOT, "results/S5_SPLIT.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
