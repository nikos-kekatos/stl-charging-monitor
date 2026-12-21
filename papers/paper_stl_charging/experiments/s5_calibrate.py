"""S5 (RQ3): calibrated prediction intervals for the first-limit throughput, by age band.

Input: results/s4_predictions.csv.gz. Outcome y = q_lim, censored: 'none' (no limit before 78 %) is coded as 78.
Intervals:
  REACH        [q_lo, q_hi] of the re-identified one-RC enclosure (q_hi = inf when the limit is not forced)
  REACH+k      [q_lo - k, q_hi + k]
  PERSIST+k    [p - k, p + k], p = q_lim(n - 1) (78 if none)
  POINT+k      [m - k, m + k], m = point model prediction (78 if none)
A censored outcome is covered when the upper end is >= 78 - TOL; an observed limit when lo - TOL <= y <= hi + TOL,
TOL = 1 % (one sampling interval of a fast step). Width = min(hi, 78) - max(lo, 0).
Calibration of k (target miscoverage ALPHA = 0.1):
  split   k from the calibration cells (half of the cells, five random splits by cell), quantile of the cycle scores
          of cycles 26-100 (young) or of all cycles 26-end (pooled); applied to the other cells, all cycles > 25
  aci     adaptive conformal inference per cell over its cycles (Gibbs and Candes 2021): k_t is the (1 - alpha_t)
          quantile of the cell's previous scores (window 100), alpha_{t+1} = alpha_t + GAMMA (ALPHA - err_t)
Also: first occurrences (first cycle of a cell whose fast steps reach the limit, none in the previous 10 cycles):
the share flagged as possible (lo <= 78) by each interval.
Output: results/S5_CALIBRATION.md, results/s5_calibration.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s5_calibrate.py
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ALPHA, GAMMA, TOL, CAP = 0.1, 0.005, 1.0, 78.0
BANDS = [(26, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}


def band(n):
    for a, b in BANDS:
        if a <= n <= b:
            return f"{a}-{b if b < 99999 else 'end'}"
    return "dev"


def score(lo, hi, y):
    """Smallest k with y in [lo - k - TOL, hi + k + TOL] (censored y = CAP needs hi + k >= CAP - TOL)."""
    if y >= CAP:
        return max(0.0, CAP - TOL - hi)
    return max(0.0, lo - TOL - y, y - hi - TOL)


def covered(lo, hi, y, k):
    return score(lo, hi, y) <= k + 1e-9


def width(lo, hi, k):
    return max(0.0, min(hi + k, CAP) - max(lo - k, 0.0))


def intervals(R):
    y = np.minimum(R.q_lim.fillna(np.inf), CAP)
    p = np.minimum(R.q_persist.fillna(np.inf), CAP)
    m = np.minimum(R.q_point.fillna(np.inf), CAP)
    return {"REACH": (R.q_lo.to_numpy(), R.q_hi.fillna(np.inf).to_numpy()),
            "PERSIST": (p.to_numpy(), np.where(p >= CAP, np.inf, p)),
            "POINT": (m.to_numpy(), np.where(m >= CAP, np.inf, m))}, y.to_numpy()


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R["q_lo"] = R.q_lo.astype(float)
    R["band"] = R.cycle.map(band)
    iv, y = intervals(R)
    S = {k: np.array([score(a, b, c) for a, b, c in zip(lo, hi, y)]) for k, (lo, hi) in iv.items()}
    out, rows = {"n_cycles": int(len(R)), "alpha": ALPHA}, []
    # uncalibrated REACH
    cov0 = S["REACH"] <= 1e-9
    for b, g in R.groupby("band"):
        rows.append({"method": "REACH (uncalibrated)", "band": b, "n": len(g), "miscoverage": 1 - cov0[g.index].mean(),
                     "width": np.mean([width(iv['REACH'][0][i], iv['REACH'][1][i], 0) for i in g.index])})
    # split conformal by cells
    cells = R[["batch", "cell"]].drop_duplicates().to_numpy()
    rng = np.random.default_rng(20261115)
    key = R.batch + "|" + R.cell.astype(str)
    for meth in S:
        for calset in ("young", "pooled"):
            acc = []
            for rep in range(5):
                idx = rng.permutation(len(cells))
                cal = {f"{b}|{c}" for b, c in cells[idx[: len(cells) // 2]]}
                is_cal = key.isin(cal).to_numpy()
                sel = is_cal & ((R.cycle <= 100).to_numpy() if calset == "young" else True)
                s = np.sort(S[meth][sel])
                kq = s[min(len(s) - 1, int(np.ceil((len(s) + 1) * (1 - ALPHA))) - 1)]
                te = ~is_cal
                for b in R.band.unique():
                    ii = np.flatnonzero(te & (R.band == b).to_numpy())
                    acc.append({"band": b, "mis": float((S[meth][ii] > kq + 1e-9).mean()),
                                "width": float(np.mean([width(iv[meth][0][i], iv[meth][1][i], kq) for i in ii])), "k": kq})
            A = pd.DataFrame(acc).groupby("band").mean()
            for b, r in A.iterrows():
                rows.append({"method": f"{meth}+k split ({calset})", "band": b, "n": int((R.band == b).sum() / 2),
                             "miscoverage": r.mis, "width": r.width, "k": r.k})
    # adaptive conformal per cell
    for meth in S:
        err = np.zeros(len(R)); wid = np.zeros(len(R)); valid = np.zeros(len(R), bool)
        for _, g in R.groupby(["batch", "cell"]):
            a_t, hist = ALPHA, []
            for i in g.index:
                if len(hist) >= 20:
                    h = np.sort(hist[-100:])
                    lev = 1 - a_t
                    kq = np.inf if lev >= 1 else (0.0 if lev <= 0 else h[min(len(h) - 1, int(np.ceil((len(h) + 1) * lev)) - 1)])
                    e = float(S[meth][i] > kq + 1e-9)
                    err[i], wid[i], valid[i] = e, width(iv[meth][0][i], iv[meth][1][i], min(kq, CAP)), True
                    a_t = a_t + GAMMA * (ALPHA - e)
                hist.append(S[meth][i])
        for b in R.band.unique():
            ii = np.flatnonzero(valid & (R.band == b).to_numpy())
            rows.append({"method": f"{meth}+k aci", "band": b, "n": len(ii), "miscoverage": err[ii].mean(), "width": wid[ii].mean()})
    T = pd.DataFrame(rows)
    order = [f"{a}-{b if b < 99999 else 'end'}" for a, b in BANDS]
    P = T.pivot_table(index="method", columns="band", values=["miscoverage", "width"]).round(3)
    P = P.reindex(columns=[(v, b) for v in ("miscoverage", "width") for b in order if (v, b) in P.columns])
    # first occurrences
    R["lim"] = R.q_lim < CAP
    fo = []
    for _, g in R.groupby(["batch", "cell"]):
        lim = g.lim.to_numpy()
        for j in range(10, len(g)):
            if lim[j] and not lim[j - 10:j].any():
                fo.append(g.index[j])
    F = R.loc[fo]
    first = {"n": int(len(F)), "REACH_possible": float((F.q_lo < CAP).mean()),
             "PERSIST_possible": float((F.q_persist.fillna(np.inf) < CAP).mean()),
             "POINT_possible": float((F.q_point.fillna(np.inf) < CAP).mean()),
             "REACH_possible_all_nonlimited": float((R[~R.lim].q_lo < CAP).mean())}
    out["first_occurrences"] = first
    out["table"] = T.to_dict("records")
    json.dump(out, open(os.path.join(ROOT, "results/s5_calibration.json"), "w"), indent=1, default=float)
    L = ["# S5: calibrated prediction of the first-limit throughput (experiments/s5_calibrate.py)", "",
         f"{len(R)} cycles > 25 of {len(cells)} cells (4.36C cells excluded); target miscoverage {ALPHA}; "
         "width in % of throughput on [0, 78].", "", P.to_markdown(), "",
         f"First occurrences of a fast-step limit (none in the previous 10 cycles): {first}"]
    open(os.path.join(ROOT, "results/S5_CALIBRATION.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
