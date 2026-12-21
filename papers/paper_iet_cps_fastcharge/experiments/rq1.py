"""RQ1 (primary H1 and secondary analyses) and RQ3 exactly as in ANALYSIS_PLAN.FROZEN-20261024.md.

Inputs: data/processed/severson_features.csv (labels, policy, variance feature),
        data/processed/rv_features.csv and rv_features_n50.csv (R1-R4).
Outputs: results/rq1.json, results/RQ1.md.

usage: .venv/bin/python experiments/rq1.py
"""
import json
import os
import warnings

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LinearRegression

warnings.filterwarnings("ignore", category=ConvergenceWarning)
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baselines import model, grouped, severson_split, SEED  # same model and splits as the baselines

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
B1 = ["C1", "Q1", "C2"]
B3 = ["C1", "Q1", "C2", "logvar"]
NPERM = 10000


def load(suffix=""):
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    f = pd.read_csv(os.path.join(ROOT, f"data/processed/rv_features{suffix}.csv"))
    d = d.merge(f, on=["batch", "cell"], how="left", validate="one_to_one")
    d["y"] = np.log10(d.cycle_life)
    return d


def rcols(tag):
    return [f"R{i}_{tag}" for i in (1, 2, 3, 4)]


def oof(d, folds, cols):
    p = pd.Series(np.nan, index=d.index)
    for _, tr, te in folds:
        p.loc[te] = model().fit(d.loc[tr, cols], d.loc[tr, "y"]).predict(d.loc[te, cols])
    return p


def perm_test(y, p_base, p_new, rng):
    """One-sided paired sign-flip test: H1 = new model has lower squared error."""
    ok = p_base.notna() & p_new.notna()
    diff = ((y - p_base) ** 2 - (y - p_new) ** 2)[ok].to_numpy()
    obs = diff.mean()
    flips = rng.choice([-1.0, 1.0], size=(NPERM, diff.size))
    null = (flips * diff).mean(axis=1)
    return float(obs), float((1 + np.sum(null >= obs)) / (NPERM + 1)), int(diff.size)


def summary(y, p):
    ok = p.notna()
    y, p = y[ok], p[ok]
    L, P = 10 ** y, 10 ** p
    return {"n": int(ok.sum()), "rmse_cycles": float(np.sqrt(np.mean((L - P) ** 2))),
            "mape_pct": float(100 * np.mean(np.abs(L - P) / L)),
            "rmse_log10": float(np.sqrt(np.mean((y - p) ** 2)))}


def compare(d, folds, base_cols, new_cols, rng, eval_idx=None):
    pb, pn = oof(d, folds, base_cols), oof(d, folds, new_cols)
    if eval_idx is not None:
        mask = pd.Series(False, index=d.index); mask.loc[eval_idx] = True
        pb, pn = pb.where(mask), pn.where(mask)
    gain, p, n = perm_test(d.y, pb, pn, rng)
    return {"base": summary(d.y, pb), "new": summary(d.y, pn),
            "mean_sq_err_reduction_log10": gain, "p_one_sided": p, "n": n}


def partial_spearman(d, col):
    """Spearman of col with y after removing policy and batch (one-hot) from both ranks."""
    X = pd.get_dummies(d[["policy", "batch"]], drop_first=True).astype(float).to_numpy()
    ry, rx = stats.rankdata(d.y), stats.rankdata(d[col])
    ey = ry - LinearRegression().fit(X, ry).predict(X)
    ex = rx - LinearRegression().fit(X, rx).predict(X)
    r, p = stats.pearsonr(ex, ey)
    return float(r), float(p)


def holm(ps):
    order = np.argsort(ps)
    m = len(ps); adj = np.empty(m); run = 0.0
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * ps[i]); adj[i] = min(1.0, run)
    return adj.tolist()


def main():
    rng = np.random.default_rng(SEED)
    d = load()
    tag = "w25_ref2-5"
    R = rcols(tag)
    lopo = grouped(d, "policy")
    out = {"cohort_n": int(len(d)), "primary_tag": tag}

    # ---- primary H1
    out["H1_lopo"] = compare(d, lopo, B3, B3 + R, rng)

    # ---- secondary family (Holm)
    sec = {}
    for part, tr, te in severson_split(d):
        sec[f"Severson {part}: B3+R vs B3"] = compare(d, [(part, tr, te)], B3, B3 + R, rng, eval_idx=te)
    sec["LOBO: B3+R vs B3"] = compare(d, grouped(d, "batch"), B3, B3 + R, rng)
    sec["LOPO: R alone vs B1"] = compare(d, lopo, B1, R, rng)
    for r in R:
        sec[f"LOPO: B3+{r.split('_')[0]} vs B3"] = compare(d, lopo, B3, B3 + [r], rng)
    d50 = load("_n50")
    sec["LOPO n=50: B3+R vs B3"] = compare(d50, grouped(d50, "policy"), B3, B3 + R, rng)
    for r in R:
        rr, pp = partial_spearman(d, r)
        sec[f"partial Spearman {r.split('_')[0]} given policy and batch"] = {"rho": rr, "p_two_sided": pp}
    keys = list(sec)
    ps = [sec[k].get("p_one_sided", sec[k].get("p_two_sided")) for k in keys]
    for k, a in zip(keys, holm(ps)):
        sec[k]["p_holm"] = a
    out["secondary"] = sec

    # ---- RQ3 sensitivity (reported in full, unadjusted)
    rq3 = {}
    for w in (10, 25, 50):
        for ref in ("2-5", "2-10"):
            t = f"w{w}_ref{ref}"
            rq3[t] = compare(d, lopo, B3, B3 + rcols(t), rng)
    # Report one value per test: the primary configuration row shows the H1 result itself (the
    # recomputation above draws a fresh permutation sample and differs only by Monte Carlo error).
    rq3[tag + " (recomputed)"] = rq3.pop(tag)
    rq3[tag] = out["H1_lopo"]
    out["RQ3"] = rq3

    # ---- descriptive: raw Spearman of each R with y (no inference)
    out["spearman_raw"] = {r.split("_")[0]: float(stats.spearmanr(d[r], d.y)[0]) for r in R}
    json.dump(out, open(os.path.join(ROOT, "results/rq1.json"), "w"), indent=1)

    f = lambda s: f"{s['rmse_cycles']:.0f} cycles, MAPE {s['mape_pct']:.1f}%, RMSE log10 {s['rmse_log10']:.4f}"
    L = ["# RQ1 and RQ3 results, generated by experiments/rq1.py", "",
         f"Cohort: {len(d)} cells. Primary configuration {tag}. Permutation test: {NPERM} sign flips, one-sided.", "",
         "## Primary H1 (leave-one-policy-out, B3 + R1..R4 vs B3)", "",
         f"- B3: {f(out['H1_lopo']['base'])}",
         f"- B3 + R1..R4: {f(out['H1_lopo']['new'])}",
         f"- mean reduction of squared log10 error: {out['H1_lopo']['mean_sq_err_reduction_log10']:.6f}; p = {out['H1_lopo']['p_one_sided']:.4f}", "",
         "## Secondary family (Holm-adjusted)", "", "| Analysis | Base | New | p | p (Holm) |", "|---|---|---|---|---|"]
    for k, v in sec.items():
        if "base" in v:
            L.append(f"| {k} | {v['base']['rmse_cycles']:.0f} cyc / {v['base']['rmse_log10']:.4f} | {v['new']['rmse_cycles']:.0f} cyc / {v['new']['rmse_log10']:.4f} | {v['p_one_sided']:.4f} | {v['p_holm']:.4f} |")
        else:
            L.append(f"| {k} | rho = {v['rho']:.3f} | | {v['p_two_sided']:.4f} | {v['p_holm']:.4f} |")
    L += ["", "## RQ3 sensitivity (LOPO, B3 + R vs B3, unadjusted)", "", "| Config | B3 + R (cycles / log10) | p |", "|---|---|---|"]
    for k, v in rq3.items():
        L.append(f"| {k} | {v['new']['rmse_cycles']:.0f} / {v['new']['rmse_log10']:.4f} | {v['p_one_sided']:.4f} |")
    L += ["", "## Raw Spearman of each feature with log10 life (descriptive)", ""]
    L += [f"- {k}: {v:.3f}" for k, v in out["spearman_raw"].items()]
    open(os.path.join(ROOT, "results/RQ1.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
