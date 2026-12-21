"""S4c (steelman review r1, MAJOR 4, 2026-11-16): a headroom baseline for the first-limit prediction, the tightness
of the enclosure's lower bound, precision at recall 1 on first episodes, and cell-clustered bootstrap intervals.

Headroom baseline: for cycle n, h(n) = largest fast-step grid voltage (grid points with q < 78 %, I > 1.05C, fresh
evidence) over cycles n-10..n-1 of the same cell. It flags cycle n when h(n) >= V_S - d. d is set so that its flag
rate over all predicted charges equals the enclosure's (flag = q_lo < 78). The score h(n) is also used as a ranking
score. Only data before cycle n enter, as for the enclosure.
Population: results/s4_predictions.csv.gz rows used by experiments/s5_calibrate.py (cycles > 25, q_lo defined, 4.36C
cells excluded); limited = q_lim < 78; first episodes = limited cycles with no limited cycle among the previous 10
of the cell (s5_calibrate.py definition).
Reported: flag rate, recall on limited charges, precision, recall on the first episodes; AUROC (limited vs not) of
78 - q_lo, 78 - q_persist, 78 - q_point and h, with 95 % intervals from 1,000 bootstrap resamples of cells;
precision at recall 1 on first episodes (threshold = smallest score among first episodes); tightness q_lim - q_lo on
limited charges per age band (median, 90th percentile).
Output: results/s4c_headroom.csv.gz (per cycle h), results/S4C_HEADROOM.md, results/s4c_headroom.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s4c_headroom.py [--summary]
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M
import s5_calibrate as C

ROOT = os.path.join(HERE, "..")
W, QCAP = 10, 78.0


def job(bc):
    batch, cell = bc
    out = []
    for n, (t, V, I, T) in M.cell_cycles(batch, cell):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        m = (S["I"] > 1.05) & (S["q"] < QCAP) & ~S["G"]
        out.append({"batch": batch, "cell": cell, "cycle": n, "vmax_fast": float(S["V"][m].max()) if m.any() else np.nan})
    return out


def auroc(y, s):
    y = np.asarray(y, bool)
    s = np.asarray(s, float)
    pos, neg = s[y], s[~y]
    if len(pos) == 0 or len(neg) == 0:
        return np.nan
    r = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
    return (r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def summarise():
    H = pd.read_csv(os.path.join(ROOT, "results/s4c_headroom.csv.gz")).sort_values(["batch", "cell", "cycle"])
    H["h"] = H.groupby(["batch", "cell"]).vmax_fast.transform(lambda s: s.shift(1).rolling(W, min_periods=W).max())
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R = R.merge(H[["batch", "cell", "cycle", "h"]], on=["batch", "cell", "cycle"], how="left")
    R["band"] = R.cycle.map(C.band)
    R["lim"] = R.q_lim < QCAP
    fo = []
    for _, g in R.groupby(["batch", "cell"]):
        lim = g.lim.to_numpy()
        for j in range(10, len(g)):
            if lim[j] and not lim[j - 10:j].any():
                fo.append(g.index[j])
    R["first"] = False
    R.loc[fo, "first"] = True
    R["s_reach"] = QCAP - np.minimum(R.q_lo, QCAP)
    R["s_persist"] = QCAP - np.minimum(R.q_persist.fillna(np.inf), QCAP)
    R["s_point"] = QCAP - np.minimum(R.q_point.fillna(np.inf), QCAP)
    R["s_head"] = R.h.fillna(-np.inf)
    nh = int(R.h.isna().sum())
    flag_reach = R.q_lo < QCAP
    rate = float(flag_reach.mean())
    # d matched to the enclosure's flag rate: threshold at the (1 - rate) quantile of h
    thr = float(np.quantile(R.s_head[np.isfinite(R.s_head)], 1 - rate * len(R) / np.isfinite(R.s_head).sum()))
    d_mV = 1000 * (M.VL_S - thr)
    flag_head = R.s_head >= thr

    def stats(flag):
        f = np.asarray(flag, bool)
        return {"flag_rate": float(f.mean()), "recall_limited": float(f[R.lim].mean()),
                "precision": float(R.lim[f].mean()) if f.any() else np.nan,
                "first_recall": float(f[R["first"]].mean()), "first_hits": int(f[R["first"]].sum()),
                "nonlimited_flag": float(f[~R.lim].mean())}
    out = {"n": int(len(R)), "n_limited": int(R.lim.sum()), "n_first": int(R["first"].sum()), "h_missing": nh,
           "base_rate": float(R.lim.mean()), "headroom_d_mV": d_mV, "headroom_threshold_V": thr,
           "reach": stats(flag_reach), "headroom_matched": stats(flag_head),
           "persist": stats(R.q_persist.fillna(np.inf) < QCAP), "point": stats(R.q_point.fillna(np.inf) < QCAP)}
    # fixed-d variants for context
    out["headroom_fixed"] = {f"{d} mV": stats(R.s_head >= M.VL_S - d / 1000) for d in (5, 10, 20, 30, 50)}
    # precision at recall 1 on first episodes
    pr1 = {}
    for k in ("s_reach", "s_persist", "s_point", "s_head"):
        t = R.loc[R["first"], k].min()
        f = R[k] >= t
        pr1[k] = {"threshold": float(t), "flag_rate": float(f.mean()), "precision": float(R.lim[f].mean())}
    out["precision_at_first_recall1"] = pr1
    # AUROC with cell-clustered bootstrap
    rng = np.random.default_rng(20261116)
    groups = [g.index.to_numpy() for _, g in R.groupby(["batch", "cell"])]
    au = {k: auroc(R.lim, R[k]) for k in ("s_reach", "s_persist", "s_point", "s_head")}
    boot = {k: [] for k in au}
    for _ in range(1000):
        ii = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        y = R.lim.to_numpy()[ii]
        for k in au:
            boot[k].append(auroc(y, R[k].to_numpy()[ii]))
    out["auroc"] = {k: {"est": float(v), "lo": float(np.nanpercentile(boot[k], 2.5)), "hi": float(np.nanpercentile(boot[k], 97.5))}
                    for k, v in au.items()}
    diff = np.array(boot["s_head"]) - np.array(boot["s_reach"])
    out["auroc_head_minus_reach"] = {"est": au["s_head"] - au["s_reach"], "lo": float(np.nanpercentile(diff, 2.5)),
                                     "hi": float(np.nanpercentile(diff, 97.5))}
    # tightness
    Lm = R[R.lim].copy()
    Lm["gap"] = Lm.q_lim - Lm.q_lo
    tg = Lm.groupby("band").gap.agg(n="size", median="median", p90=lambda s: s.quantile(0.9), neg_share=lambda s: (s < -1).mean())
    tg.loc["all"] = [len(Lm), Lm.gap.median(), Lm.gap.quantile(0.9), (Lm.gap < -1).mean()]
    out["tightness"] = tg.reset_index().to_dict("records")
    json.dump(out, open(os.path.join(ROOT, "results/s4c_headroom.json"), "w"), indent=1, default=float)
    S = pd.DataFrame({k: out[k] for k in ("reach", "headroom_matched", "persist", "point")}).T
    L = ["# S4c: headroom baseline, tightness, precision at recall 1 (experiments/s4c_headroom.py; steelman r1 MAJOR 4)", "",
         f"{out['n']} predicted charges (cycles > 25, 120 cells), {out['n_limited']} limited, {out['n_first']} first episodes; "
         f"base rate {out['base_rate']:.4f}; h missing (fewer than 10 previous cycles with a fast step) {nh}.", "",
         f"Headroom flag matched to the enclosure's flag rate {rate:.4f}: threshold {thr:.4f} V, d = {d_mV:.1f} mV below V_S.", "",
         S.round(4).to_markdown(), "", "## Headroom at fixed d", "",
         pd.DataFrame(out["headroom_fixed"]).T.round(4).to_markdown(), "",
         "## Precision when every first episode is flagged (threshold = smallest score among the first episodes)", "",
         pd.DataFrame(pr1).T.round(4).to_markdown(), "",
         "## AUROC, limited vs not, 95 % interval from 1,000 bootstrap resamples of cells", "",
         pd.DataFrame(out["auroc"]).T.round(3).to_markdown(), "",
         f"headroom minus enclosure: {out['auroc_head_minus_reach']}", "",
         "## Tightness: q_lim - q_lo on limited charges, percentage points (neg_share: q_lo above q_lim + 1)", "",
         tg.round(3).to_markdown()]
    open(os.path.join(ROOT, "results/S4C_HEADROOM.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"), usecols=["batch", "cell"]).drop_duplicates()
    jobs = [(b, int(c)) for b, c in R.itertuples(index=False)]
    rows = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, o in enumerate(pool.imap_unordered(job, jobs)):
            rows += o
            print(k + 1, len(jobs), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(ROOT, "results/s4c_headroom.csv.gz"), index=False)
    summarise()


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise()
    else:
        main()
