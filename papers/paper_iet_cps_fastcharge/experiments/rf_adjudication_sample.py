"""Fresh red team v4 #7 (R3; shared with the STL paper P1), 2026-11-15: seeded sample of charges after cycle 100 for
hand adjudication by two raters, and blind plots for the raters.

Frame: every charge after cycle 100 of the 120 cells other than the four 4.36C cells, as listed in
../paper_stl_charging/results/s1_cycles.csv.gz (comp_cat = this paper's decision-table category, DEADLINE_FIX=1,
POSTLIMIT=1; adv_verdict = the STL monitor v3 verdict). Strata (seed 20261115, sampled without replacement):
  IET-A  comp_cat = deviation                                   50
  IET-B  comp_cat = insufficient                                50
  STL-C  adv_verdict = viol and comp_cat != deviation           25
  STL-D  comp_cat = deviation and adv_verdict in {inc, inc_gap} 25
  STL-E  comp_cat = insufficient and adv_verdict = sat          25
  STL-F  comp_cat = taper and adv_verdict in {inc, inc_gap}     25
A charge drawn into several strata is rated once. Plots are named by a random ID; the key (stratum, verdicts) is in
results/adjudication/KEY_do_not_open_before_rating.csv.
Output: results/ADJUDICATION_post100_sample.csv (IDs and charge identity, no verdicts), the key file, and
results/adjudication/plots/<ID>.png (current and voltage against throughput with the declared levels, bands and limit).
usage: .venv/bin/python experiments/rf_adjudication_sample.py [--plots N | --plots all]"""
import os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
from declared_protocol import EPS_Q, END_FAST, LEVEL_TOL_ABS, LEVEL_TOL_REL
SEED = 20261115
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
STRATA = [("IET-A", lambda x: x.comp_cat == "deviation", 50),
          ("IET-B", lambda x: x.comp_cat == "insufficient", 50),
          ("STL-C", lambda x: (x.adv_verdict == "viol") & (x.comp_cat != "deviation"), 25),
          ("STL-D", lambda x: (x.comp_cat == "deviation") & x.adv_verdict.isin(["inc", "inc_gap"]), 25),
          ("STL-E", lambda x: (x.comp_cat == "insufficient") & (x.adv_verdict == "sat"), 25),
          ("STL-F", lambda x: (x.comp_cat == "taper") & x.adv_verdict.isin(["inc", "inc_gap"]), 25)]
OUT = os.path.join(ROOT, "results/adjudication")


def plot(r, fn):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{int(r.cell):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(int(r.cycle))
    t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
    w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    fig, ax = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    ax[0].plot(q, I, ".-", ms=2, lw=0.6, color="k")
    for (lo, hi, C) in ((0, r.Q1, r.C1), (r.Q1, END_FAST, r.C2), (END_FAST, 100, 1.0)):
        b = max(LEVEL_TOL_REL * C, LEVEL_TOL_ABS)
        ax[0].fill_between([lo, hi], C - b, C + b, color="tab:blue", alpha=0.2)
    for Q in (r.Q1, END_FAST):
        ax[0].axvspan(Q - EPS_Q, Q + EPS_Q, color="tab:orange", alpha=0.2)
    ax[0].set_ylabel("current (C-rate)")
    ax[1].plot(q, V, ".-", ms=2, lw=0.6, color="k"); ax[1].axhline(3.6, color="tab:red", lw=0.8)
    ax[1].set_ylim(3.0, 3.65); ax[1].set_ylabel("voltage (V)"); ax[1].set_xlabel("throughput (% of 1.1 Ah)")
    ax[0].set_title(f"{r.ID}: declared {r.policy} (blue: level bands, orange: switching bands)")
    gaps = np.flatnonzero(np.diff(ts) > 60.0)
    for g in gaps:
        for a in ax: a.axvline(q[g], color="tab:purple", ls=":", lw=0.8)
    fig.tight_layout(); fig.savefig(fn, dpi=110); plt.close(fig)


def main():
    os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
    F = pd.read_csv(os.path.join(ROOT, "../paper_stl_charging/results/s1_cycles.csv.gz"))
    F = F[(F.cycle > 100) & ~F.set_index(["batch", "cell"]).index.isin(EXCL)].reset_index(drop=True)
    if os.environ.get("COMP_SRC", "iet") == "iet":
        # 2026-11-15 (VLIM_MIN=2 default): companion categories from this paper's current cache, not from the STL file
        import pickle
        cache = pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
        cat = {(c["batch"], int(c["cell"]), int(k)): v for c in cache for k, v in c["cat"].items()}
        new = [cat.get((b, int(c), int(y))) for b, c, y in zip(F.batch, F.cell, F.cycle)]
        F["comp_cat"] = [v[0] if v else "none" for v in new]
        F["comp_cause"] = [v[1] if v else np.nan for v in new]
    feat = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))[["batch", "cell", "C1", "Q1", "C2"]]
    rng = np.random.default_rng(SEED)
    picked, sizes = {}, {}
    for name, cond, n in STRATA:
        idx = np.flatnonzero(cond(F).values); sizes[name] = int(idx.size)
        for i in rng.choice(idx, size=min(n, idx.size), replace=False):
            picked.setdefault(int(i), []).append(name)
    S = F.loc[sorted(picked)].copy()
    S["strata"] = [";".join(picked[i]) for i in S.index]
    S["ID"] = [f"R{k:03d}" for k in rng.permutation(len(S))]
    S = S.merge(feat, on=["batch", "cell"], how="left")
    S = S.sort_values("ID")
    S[["ID", "batch", "cell", "policy", "cycle"]].to_csv(os.path.join(ROOT, "results/ADJUDICATION_post100_sample.csv"), index=False)
    S[["ID", "batch", "cell", "policy", "cycle", "strata", "comp_cat", "comp_cause", "adv_verdict", "adv_clause"]].to_csv(
        os.path.join(OUT, "KEY_do_not_open_before_rating.csv"), index=False)
    pd.DataFrame([{"stratum": k, "frame_size": v, "sampled": sum(k in p for p in picked.values())} for k, v in sizes.items()]).to_csv(
        os.path.join(OUT, "strata_sizes.csv"), index=False)
    np_ = sys.argv[sys.argv.index("--plots") + 1] if "--plots" in sys.argv else "3"
    rows = list(S.itertuples()) if np_ == "all" else list(S.itertuples())[:int(np_)]
    for r in rows:
        plot(r, os.path.join(OUT, "plots", f"{r.ID}.png"))
    print(len(S), "charges;", sizes)


if __name__ == "__main__":
    main()
