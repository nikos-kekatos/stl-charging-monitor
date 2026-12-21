"""Reanalyses requested by external review 3 (reviews/external_review3_2026-10-25.md), run AFTER the freeze
of ANALYSIS_PLAN.FROZEN-20261024.md. The frozen results in results/rq1.json are not changed; this script
reports corrected or additional analyses next to them.

1. Horizon n = 50 (review 2.3): the frozen secondary test added 50-cycle R features to B3, whose variance
   feature uses cycle 100. Here B3_50 uses log10 var(Q_50(V) - Q_10(V)) instead, so both models only see
   cycles up to 50.
2. Batch in the baseline (review 2.4): B3 + batch indicators against B3 + batch + R under leave-one-policy-out.
3. Grouped inference (review 2.8): inner hyperparameter CV grouped by policy (GroupKFold), a paired
   sign-flip test that flips whole policies, and a policy-cluster bootstrap interval of the RMSE change.
4. Partial Spearman revalidated (review 2.1): t test with the residual degrees of freedom, the same
   statistic on the 81 cells of replicated policies, a permutation test that permutes the feature within
   policy x batch strata, and a policy-cluster bootstrap interval.
5. Variance explained by policy and batch (review 2.9): in-sample R2, parameters, adjusted R2, and the
   out-of-fold R2 of the numeric policy (and batch) under leave-one-policy-out.
6. R2 and the reference window (review 2.5): R2 must be identical for references 2-5 and 2-10.

Output: results/review3.json and results/REVIEW3.md.
usage: .venv/bin/python experiments/review3.py
"""
import json
import os
import sys

import h5py
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import ElasticNetCV, LinearRegression
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baselines import SEED, grouped, model
from exploratory import features
from rq1 import B1, B3, holm, load, rcols, summary

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw")
TAG = "w25_ref2-5"
NPERM = 10000
NBOOT = 2000


def logvar50(k=50):
    """log10 var(Q_k(V) - Q_10(V)), same record-index convention as features_severson.py (cached)."""
    p = os.path.join(ROOT, f"data/processed/severson_logvar{k}.csv")
    if os.path.exists(p):
        return pd.read_csv(p)
    d, rows, fs = load(), [], {}
    for b, c in d[["batch", "cell"]].itertuples(index=False):
        f = fs.setdefault(b, h5py.File(os.path.join(RAW, f"{b}_batchdata_updated_struct_errorcorrect.mat"), "r"))
        cyc = f[f["batch"]["cycles"][int(c), 0]]
        q10 = np.asarray(f[cyc["Qdlin"][10, 0]]).ravel()
        qk = np.asarray(f[cyc["Qdlin"][k, 0]]).ravel()
        rows.append({"batch": b, "cell": int(c), f"logvar{k}": float(np.log10(np.var(qk - q10)))})
    out = pd.DataFrame(rows)
    out.to_csv(p, index=False)
    return out


def model_grouped(groups):
    cv = list(GroupKFold(5).split(np.zeros(len(groups)), groups=groups))
    return make_pipeline(StandardScaler(), ElasticNetCV(
        l1_ratio=[.1, .5, .7, .9, .95, .99, 1.0], cv=cv, max_iter=100000, random_state=SEED))


def oof(d, folds, cols, inner):
    p = pd.Series(np.nan, index=d.index)
    for _, tr, te in folds:
        m = model() if inner == "kfold" else model_grouped(d.loc[tr, "policy"].to_numpy())
        p.loc[te] = m.fit(d.loc[tr, cols], d.loc[tr, "y"]).predict(d.loc[te, cols])
    return p


def paired_tests(d, pb, pn, rng):
    """Cell-level and policy-level one-sided sign-flip tests, and a policy-cluster bootstrap CI."""
    diff = ((d.y - pb) ** 2 - (d.y - pn) ** 2).to_numpy()
    obs = diff.mean()
    null = (rng.choice([-1.0, 1.0], size=(NPERM, diff.size)) * diff).mean(1)
    p_cell = (1 + np.sum(null >= obs)) / (NPERM + 1)
    g = pd.Series(diff).groupby(d.policy.to_numpy()).sum().to_numpy()
    nullg = (rng.choice([-1.0, 1.0], size=(NPERM, g.size)) * g).sum(1) / diff.size
    p_pol = (1 + np.sum(nullg >= obs)) / (NPERM + 1)
    pols = d.policy.unique()
    idx = {q: np.flatnonzero(d.policy.to_numpy() == q) for q in pols}
    eb, en = ((d.y - pb) ** 2).to_numpy(), ((d.y - pn) ** 2).to_numpy()
    bs = []
    for _ in range(NBOOT):
        ii = np.concatenate([idx[q] for q in rng.choice(pols, pols.size)])
        bs.append(np.sqrt(en[ii].mean()) - np.sqrt(eb[ii].mean()))
    return {"p_cell_signflip": float(p_cell), "p_policy_signflip": float(p_pol),
            "rmse_change_log10": float(np.sqrt(en.mean()) - np.sqrt(eb.mean())),
            "rmse_change_ci95_policy_bootstrap": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}


def compare(d, folds, base_cols, new_cols, inner, rng):
    pb, pn = oof(d, folds, base_cols, inner), oof(d, folds, new_cols, inner)
    return {"base": summary(d.y, pb), "new": summary(d.y, pn), **paired_tests(d, pb, pn, rng)}


def residual_maker(X):
    X = np.column_stack([np.ones(len(X)), X])
    return np.eye(len(X)) - X @ np.linalg.pinv(X), int(np.linalg.matrix_rank(X))


def dummies(d):
    return pd.get_dummies(d[["policy", "batch"]], drop_first=True).astype(float).to_numpy()


def partial(d, col, rng):
    """Partial Spearman of col with y given policy and batch, with four kinds of inference."""
    M, k = residual_maker(dummies(d))
    ry, rx = stats.rankdata(d.y), stats.rankdata(d[col])
    ey, ex = M @ ry, M @ rx
    r = float(np.corrcoef(ex, ey)[0, 1])
    informative = int(np.sum(np.abs(ex) > 1e-9))
    df = len(d) - k - 1                      # residual degrees of freedom after intercept + dummies
    t = r * np.sqrt(df / (1 - r ** 2))
    p_df = float(2 * stats.t.sf(abs(t), df))
    # permutation of the feature within policy x batch strata (singleton strata cannot move)
    strata = (d.policy + "|" + d.batch).to_numpy()
    groups = [np.flatnonzero(strata == s) for s in np.unique(strata)]
    groups = [g for g in groups if g.size > 1]
    cnt = 0
    for _ in range(NPERM):
        rp = rx.copy()
        for g in groups:
            rp[g] = rx[rng.permutation(g)]
        cnt += abs(np.corrcoef(M @ rp, ey)[0, 1]) >= abs(r) - 1e-12
    p_perm = (1 + cnt) / (NPERM + 1)
    # policy-cluster bootstrap (each drawn policy is a new cluster label)
    pols = d.policy.unique()
    idx = {q: np.flatnonzero(d.policy.to_numpy() == q) for q in pols}
    bs = []
    for _ in range(NBOOT):
        draw = rng.choice(pols, pols.size)
        ii = np.concatenate([idx[q] for q in draw])
        lab = np.concatenate([[f"{j}"] * idx[q].size for j, q in enumerate(draw)])
        sub = d.iloc[ii].reset_index(drop=True)
        X = pd.get_dummies(pd.DataFrame({"p": lab, "b": sub.batch}), drop_first=True).astype(float).to_numpy()
        Mb, _ = residual_maker(X)
        a, b = Mb @ stats.rankdata(sub[col]), Mb @ stats.rankdata(sub.y)
        if a.std() > 0 and b.std() > 0:
            bs.append(np.corrcoef(a, b)[0, 1])
    return {"rho": r, "n": len(d), "informative_cells": informative, "residual_df": df,
            "p_t_residual_df": p_df, "p_perm_within_policy_batch": float(p_perm),
            "ci95_policy_bootstrap": [float(np.nanpercentile(bs, 2.5)), float(np.nanpercentile(bs, 97.5))]}


def main():
    rng = np.random.default_rng(SEED)
    out = {}
    d = load()
    R = rcols(TAG)
    for b in sorted(d.batch.unique())[1:]:
        d[f"batch_{b}"] = (d.batch == b).astype(float)
    BATCH = [c for c in d if c.startswith("batch_")]
    lopo = grouped(d, "policy")

    # 6. reference independence of R2
    out["R2_ref2-5_vs_ref2-10_max_abs_diff"] = float((d[f"R2_{TAG}"] - d["R2_w25_ref2-10"]).abs().max())

    # 2./3. primary comparison: as frozen, then grouped inner CV, then with batch
    out["H1_as_frozen_kfold"] = compare(d, lopo, B3, B3 + R, "kfold", rng)
    out["H1_grouped_inner"] = compare(d, lopo, B3, B3 + R, "group", rng)
    out["H1_batch_grouped_inner"] = compare(d, lopo, B3 + BATCH, B3 + BATCH + R, "group", rng)

    # 1. horizon n = 50 with a 50-cycle variance feature
    d50 = load("_n50").merge(logvar50(), on=["batch", "cell"], validate="one_to_one")
    for b in sorted(d50.batch.unique())[1:]:
        d50[f"batch_{b}"] = (d50.batch == b).astype(float)
    B3_50 = B1 + ["logvar50"]
    out["n50_B3_cycle100_as_frozen"] = compare(d50, lopo, B3, B3 + R, "kfold", rng)
    out["n50_B3_50_grouped_inner"] = compare(d50, lopo, B3_50, B3_50 + R, "group", rng)
    out["n50_B3_50_batch_grouped_inner"] = compare(d50, lopo, B3_50 + BATCH, B3_50 + BATCH + R, "group", rng)
    out["n50_B1_vs_B3_50_grouped_inner"] = compare(d50, lopo, B1, B3_50, "group", rng)

    # 1b. horizon n = 20 (w = 10) with a 20-cycle variance feature (review 4, item 2.3)
    f20 = features(os.path.join(ROOT, "data/processed/rv_signals.csv"), n=20, w=10)
    d20 = load().merge(f20[["batch", "cell", "R1", "R2", "R3", "R4"]], on=["batch", "cell"], validate="one_to_one")
    d20 = d20.merge(logvar50(20), on=["batch", "cell"], validate="one_to_one")
    R20, B3_20 = ["R1", "R2", "R3", "R4"], B1 + ["logvar20"]
    out["n20_B1_vs_B3_20_grouped_inner"] = compare(d20, lopo, B1, B3_20, "group", rng)
    out["n20_B3_20_grouped_inner"] = compare(d20, lopo, B3_20, B3_20 + R20, "group", rng)

    # 4. partial Spearman revalidated (R1..R4 as the frozen family; window features exploratory)
    f = features(os.path.join(ROOT, "data/processed/rv_signals.csv"))
    dd = d.merge(f[["batch", "cell", "slope_cv", "maxrise_cv"]], on=["batch", "cell"], validate="one_to_one")
    rep = dd.groupby("policy").policy.transform("size") > 1
    ps = {}
    for col in R + ["slope_cv"]:
        name = col.split("_")[0] if col in R else col
        ps[name] = {"all_cells": partial(dd, col, rng), "replicated_policies": partial(dd[rep].reset_index(drop=True), col, rng)}
    fam = [n for n in ps if n.startswith("R")]
    for kind in ("all_cells", "replicated_policies"):
        for key in ("p_t_residual_df", "p_perm_within_policy_batch"):
            for n, a in zip(fam, holm([ps[n][kind][key] for n in fam])):
                ps[n][kind][key + "_holm_R1-R4"] = a
    out["partial_spearman"] = ps
    out["replicated"] = {"cells": int(rep.sum()), "policies": int(dd[rep].policy.nunique()),
                         "policy_batch_strata_gt1": int((dd.groupby(["policy", "batch"]).size() > 1).sum())}

    # 5. variance explained by policy and batch
    X = dummies(d)
    lr = LinearRegression().fit(X, d.y)
    r2 = float(lr.score(X, d.y))
    k = int(np.linalg.matrix_rank(np.column_stack([np.ones(len(X)), X]))) - 1
    adj = 1 - (1 - r2) * (len(d) - 1) / (len(d) - k - 1)
    def oof_r2(cols):
        p = oof(d, lopo, cols, "group")
        return float(1 - np.sum((d.y - p) ** 2) / np.sum((d.y - d.y.mean()) ** 2))
    out["variance_explained"] = {"in_sample_r2_policy_batch_dummies": r2, "parameters": k, "n": len(d),
                                 "adjusted_r2": float(adj),
                                 "lopo_oof_r2_B1": oof_r2(B1), "lopo_oof_r2_B1_batch": oof_r2(B1 + BATCH),
                                 "lopo_oof_r2_B3": oof_r2(B3), "lopo_oof_r2_B3_batch": oof_r2(B3 + BATCH)}

    json.dump(out, open(os.path.join(ROOT, "results/review3.json"), "w"), indent=1)

    def row(name, v):
        return (f"| {name} | {v['base']['rmse_log10']:.4f} | {v['new']['rmse_log10']:.4f} | "
                f"{v['p_cell_signflip']:.4f} | {v['p_policy_signflip']:.4f} | "
                f"[{v['rmse_change_ci95_policy_bootstrap'][0]:+.4f}, {v['rmse_change_ci95_policy_bootstrap'][1]:+.4f}] |")
    L = ["# REVIEW 3 reanalyses (after the freeze), generated by experiments/review3.py", "",
         f"R2 identical for reference windows 2-5 and 2-10: max abs diff {out['R2_ref2-5_vs_ref2-10_max_abs_diff']:.3g}", "",
         "## Prediction (LOPO, RMSE log10; one-sided paired sign flips; policy-bootstrap CI of new - base)", "",
         "| Comparison | Base | New | p (cells) | p (policies) | 95% CI of change |", "|---|---|---|---|---|---|"]
    for k_ in ("H1_as_frozen_kfold", "H1_grouped_inner", "H1_batch_grouped_inner", "n50_B3_cycle100_as_frozen",
               "n50_B3_50_grouped_inner", "n50_B3_50_batch_grouped_inner", "n50_B1_vs_B3_50_grouped_inner",
               "n20_B1_vs_B3_20_grouped_inner", "n20_B3_20_grouped_inner"):
        L.append(row(k_, out[k_]))
    L += ["", f"Replicated policies: {out['replicated']}", "",
          "## Partial Spearman given policy and batch", "",
          "| Feature | Cells | rho | informative | df | p (t, df) | Holm | p (perm within policy x batch) | Holm | 95% CI (policy bootstrap) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for n, v in ps.items():
        for kind, a in v.items():
            L.append(f"| {n} | {kind} ({a['n']}) | {a['rho']:.3f} | {a['informative_cells']} | {a['residual_df']} | "
                     f"{a['p_t_residual_df']:.4f} | {a.get('p_t_residual_df_holm_R1-R4', float('nan')):.4f} | "
                     f"{a['p_perm_within_policy_batch']:.4f} | {a.get('p_perm_within_policy_batch_holm_R1-R4', float('nan')):.4f} | "
                     f"[{a['ci95_policy_bootstrap'][0]:.3f}, {a['ci95_policy_bootstrap'][1]:.3f}] |")
    L += ["", "## Variance explained", "", "- " + json.dumps(out["variance_explained"])]
    open(os.path.join(ROOT, "results/REVIEW3.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
