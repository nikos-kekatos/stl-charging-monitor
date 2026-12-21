"""EXPLORATORY analyses requested by the second review (reviews/review_external2_2026-10-24.md), run
AFTER the freeze of ANALYSIS_PLAN.FROZEN-20261024.md. Nothing here changes a pre-registered result.

1. Feature-family ablation (review 3.6): instantaneous (last value), aggregate (mean), window (slope,
   largest 25-cycle rise) and the temporal properties R1..R4, each added to B3 under leave-one-policy-out.
   R1, R3 and R4 are order-invariant extremes; R2 depends on the order of the cycles.
2. Order control: R2 recomputed after shuffling the cycle order within each cell (distribution kept,
   order destroyed); partial Spearman and B3+R2 error over the shuffles.
3. Bootstrap intervals for the primary H1 comparison (review 4.2).
4. Horizon n = 20 (review 4.2): policy-based comparison, because the variance feature needs cycle 100.
5. Abstraction sensitivity (review 4.4): H1 and the R2 partial Spearman for signals produced with other
   plateau tolerances, confirmation times and half the sampling rate (data/processed/sensitivity/).

The features are computed directly from the per-cycle signals; for the primary configuration they equal
the RTAMT outputs exactly (results/rq2_rtamt.json, max_abs_diff 0.0), and this script asserts it.
Output: results/exploratory.json and results/EXPLORATORY.md.
usage: .venv/bin/python experiments/exploratory.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from baselines import SEED, grouped
from rq1 import B1, B3, compare, holm, oof, partial_spearman

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
N, W, REF = 100, 25, (2, 5)
SIG = {"cv": "cv_s", "hv": "hv_mV", "dT": "dT_dC"}


def cell_features(g, n=N, w=W, ref=REF, rng=None):
    g = g[g.gaps == 0].set_index("cycle").sort_index()
    out = {}
    for k, col in SIG.items():
        refv = g[col].loc[ref[0]:ref[1]].median()
        z = (g[col].loc[ref[1] + 1:n] - refv).to_numpy(float)
        c = g[col].loc[ref[1] + 1:n].index.to_numpy(float)
        if rng is not None and k == "cv":
            z = rng.permutation(z)
        out[f"last_{k}"] = z[-1]
        out[f"mean_{k}"] = z.mean()
        out[f"slope_{k}"] = np.polyfit(c, z, 1)[0]
        if k == "cv":
            pos = {int(x): i for i, x in enumerate(c)}
            d = [z[i] - z[pos[int(x) - w]] for i, x in enumerate(c) if int(x) - w in pos]
            out["R1"] = -z.max()
            out["R2"] = -max(d) if d else np.nan
            out["maxrise_cv"] = max(d) if d else np.nan
        if k == "hv":
            out["R3"] = z.min()
        if k == "dT":
            out["R4"] = -z.max()
    return out


def features(signals, **kw):
    s = pd.read_csv(signals)
    rows = [{"batch": b, "cell": c, **cell_features(g, **kw)} for (b, c), g in s.groupby(["batch", "cell"])]
    return pd.DataFrame(rows)


def base():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    d["y"] = np.log10(d.cycle_life)
    return d


def merged(f):
    return base().merge(f, on=["batch", "cell"], validate="one_to_one")


def boot_ci(y, pb, pn, rng, B=2000):
    e_b, e_n = (y - pb) ** 2, (y - pn) ** 2
    idx = rng.integers(0, len(y), (B, len(y)))
    rb = np.sqrt(e_b.to_numpy()[idx].mean(1)); rn = np.sqrt(e_n.to_numpy()[idx].mean(1))
    q = lambda a: [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    return {"rmse_log10_B3": q(rb), "rmse_log10_B3R": q(rn), "difference_B3R_minus_B3": q(rn - rb)}


def main():
    rng = np.random.default_rng(SEED)
    sig = os.path.join(ROOT, "data/processed/rv_signals.csv")
    F = features(sig)
    # consistency with the RTAMT features of the frozen analysis
    rt = pd.read_csv(os.path.join(ROOT, "data/processed/rv_features.csv"))
    chk = F.merge(rt, on=["batch", "cell"])
    for i in (1, 2, 3, 4):
        assert np.allclose(chk[f"R{i}"], chk[f"R{i}_w25_ref2-5"], atol=1e-6), f"R{i} mismatch"
    d = merged(F)
    lopo = grouped(d, "policy")
    out = {"note": "EXPLORATORY, after the freeze"}

    # 1. ablation
    fam = {"instantaneous (last z)": ["last_cv", "last_hv", "last_dT"],
           "aggregate (mean z)": ["mean_cv", "mean_hv", "mean_dT"],
           "window (slopes)": ["slope_cv", "slope_hv", "slope_dT"],
           "window (largest 25-cycle CV rise)": ["maxrise_cv"],
           "temporal properties R1..R4": ["R1", "R2", "R3", "R4"]}
    abl = {k: compare(d, lopo, B3, B3 + v, rng) for k, v in fam.items()}
    singles = ["last_cv", "mean_cv", "slope_cv", "maxrise_cv", "R1", "R2", "R3", "R4"]
    ps = {c: partial_spearman(d, c) for c in singles}
    keys = list(abl) + [f"partial {c}" for c in singles]
    pv = [abl[k]["p_one_sided"] for k in abl] + [ps[c][1] for c in singles]
    adj = dict(zip(keys, holm(pv)))
    out["ablation"] = {k: {**v, "p_holm_exploratory": adj[k]} for k, v in abl.items()}
    out["partial_spearman"] = {c: {"rho": ps[c][0], "p": ps[c][1], "p_holm_exploratory": adj[f"partial {c}"]} for c in singles}

    # 2. order control on R2
    s = pd.read_csv(sig)
    rho_sh, err_sh = [], []
    for i in range(200):
        r = np.random.default_rng(SEED + 1 + i)
        Fs = pd.DataFrame([{"batch": b, "cell": c, **cell_features(g, rng=r)} for (b, c), g in s.groupby(["batch", "cell"])])
        ds = merged(Fs)
        rho_sh.append(partial_spearman(ds, "R2")[0])
        if i < 20:
            p = oof(ds, lopo, B3 + ["R2"])
            err_sh.append(float(np.sqrt(np.mean((ds.y - p) ** 2))))
    obs = ps["R2"][0]
    out["order_control_R2"] = {"partial_rho_observed": obs,
                               "partial_rho_shuffled_median": float(np.median(rho_sh)),
                               "partial_rho_shuffled_95pct": float(np.percentile(rho_sh, 95)),
                               "p_order": float((1 + np.sum(np.array(rho_sh) >= obs)) / (1 + len(rho_sh))),
                               "shuffles": len(rho_sh),
                               "lopo_rmse_log10_B3R2_observed": abl["window (largest 25-cycle CV rise)"]["new"]["rmse_log10"],
                               "lopo_rmse_log10_B3R2_shuffled_median": float(np.median(err_sh))}

    # 3. bootstrap intervals for H1
    pb, pn = oof(d, lopo, B3), oof(d, lopo, B3 + ["R1", "R2", "R3", "R4"])
    out["H1_bootstrap"] = boot_ci(d.y, pb, pn, rng)

    # 4. horizon n = 20 (w = 10 for R2)
    d20 = merged(features(sig, n=20, w=10))
    l20 = grouped(d20, "policy")
    out["horizon_n20"] = {"B1 + R vs B1": compare(d20, l20, B1, B1 + ["R1", "R2", "R3", "R4"], rng),
                          "R alone vs B1": compare(d20, l20, B1, ["R1", "R2", "R3", "R4"], rng),
                          "partial R2": dict(zip(("rho", "p"), partial_spearman(d20, "R2")))}

    # 5. abstraction sensitivity
    sens = {}
    sd = os.path.join(ROOT, "data/processed/sensitivity")
    for tag in ("tol2", "tol5", "conf5", "conf15", "ds2"):
        f = os.path.join(sd, f"rv_signals_{tag}.csv")
        if not os.path.exists(f):
            continue
        dd = merged(features(f))
        sens[tag] = {"H1": compare(dd, grouped(dd, "policy"), B3, B3 + ["R1", "R2", "R3", "R4"], rng),
                     "partial R2": dict(zip(("rho", "p"), partial_spearman(dd, "R2")))}
    out["abstraction_sensitivity"] = sens
    json.dump(out, open(os.path.join(ROOT, "results/exploratory.json"), "w"), indent=1)

    L = ["# EXPLORATORY results (after the freeze), generated by experiments/exploratory.py", "",
         "## Feature-family ablation (LOPO, B3 + family vs B3)", "", "| Family | B3 + family RMSE log10 | p | p (Holm, exploratory) |", "|---|---|---|---|"]
    for k, v in out["ablation"].items():
        L.append(f"| {k} | {v['new']['rmse_log10']:.4f} | {v['p_one_sided']:.4f} | {v['p_holm_exploratory']:.4f} |")
    L.append(f"| B3 alone | {abl['temporal properties R1..R4']['base']['rmse_log10']:.4f} | | |")
    L += ["", "## Partial Spearman given policy and batch", "", "| Feature | rho | p | p (Holm, exploratory) |", "|---|---|---|---|"]
    for c, v in out["partial_spearman"].items():
        L.append(f"| {c} | {v['rho']:.3f} | {v['p']:.4f} | {v['p_holm_exploratory']:.4f} |")
    oc = out["order_control_R2"]
    L += ["", "## Order control for R2", "",
          f"- observed partial rho {oc['partial_rho_observed']:.3f}; shuffled median {oc['partial_rho_shuffled_median']:.3f}, "
          f"95th percentile {oc['partial_rho_shuffled_95pct']:.3f}; p_order = {oc['p_order']:.4f} over {oc['shuffles']} shuffles",
          f"- LOPO RMSE log10 of B3 + R2: observed {oc['lopo_rmse_log10_B3R2_observed']:.4f}, shuffled median {oc['lopo_rmse_log10_B3R2_shuffled_median']:.4f}",
          "", "## H1 bootstrap 95% intervals (LOPO)", "", f"- {json.dumps(out['H1_bootstrap'])}",
          "", "## Horizon n = 20 (w = 10)", ""]
    for k, v in out["horizon_n20"].items():
        L.append(f"- {k}: " + (f"rho {v['rho']:.3f}, p {v['p']:.4f}" if "rho" in v else
                                f"{v['base']['rmse_log10']:.4f} -> {v['new']['rmse_log10']:.4f}, p {v['p_one_sided']:.4f}"))
    L += ["", "## Abstraction sensitivity (H1 and R2 partial rho)", "", "| Signals | B3 + R RMSE log10 | p | partial rho R2 | p |", "|---|---|---|---|---|"]
    for k, v in sens.items():
        L.append(f"| {k} | {v['H1']['new']['rmse_log10']:.4f} | {v['H1']['p_one_sided']:.4f} | {v['partial R2']['rho']:.3f} | {v['partial R2']['p']:.4f} |")
    open(os.path.join(ROOT, "results/EXPLORATORY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
