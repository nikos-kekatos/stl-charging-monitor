"""Held-out adjudication sample (steelman round 1, 2026-11-16; internal critiques A MAJOR 1, B MAJOR 2).

Rules frozen (paper configuration). Frames: every charge of the Attia batch (45 cells, cycles 1..cycle_life) and the
HUST batch (77 cells), with this paper's category from the cached runs (experiments/out/attia_categories/,
experiments/out/hust_categories/, Q_SRC=int); a charge without an entry is "none" (no finding). Age: young = cycle
<= cycle_life / 2, aged = later. Strata per dataset (seed 20261116, without replacement): taper, insufficient and none,
20 charges each, 10 young and 10 aged (the other age fills a shortfall); every deviation charge is included.
Output (blind): results/adjudication_heldout/SAMPLE.csv (ID, dataset, cell, cell_id, declared policy, cycle),
plots/<ID>.png, rater_kit/RATER_INSTRUCTIONS.md (written separately); key with categories:
results/adjudication_heldout/KEY_do_not_open_before_rating.csv
usage: .venv/bin/python experiments/heldout_sample.py
"""
import glob
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI
from declared_protocol import EPS_Q, LEVEL_TOL_ABS, LEVEL_TOL_REL
SEED = 20261116
OUT = os.path.join(ROOT, "results/adjudication_heldout")
DS = {"Attia": ("experiments/out/attia_categories", "data/processed_attia/2019-01-24", "data/processed_attia/attia_features.csv", 80.0),
      "HUST": ("experiments/out/hust_categories", "data/processed_hust/hust", "data/processed_hust/hust_features.csv", 78.0)}
PER = 20


def frame():
    rows = []
    for ds, (cdir, _, ff, end) in DS.items():
        feat = pd.read_csv(os.path.join(ROOT, ff)).set_index("cell")
        for f in sorted(glob.glob(os.path.join(ROOT, cdir, "cell*.pkl"))):
            o = pickle.load(open(f, "rb"))
            life = int(o["cycle_life"])
            cid = feat.loc[o["cell"], "cell_id"] if "cell_id" in feat.columns else str(o["cell"])
            for n in o["cycles"]:
                if n < 1 or n > life:
                    continue
                c = o["cat"].get(n)
                rows.append({"dataset": ds, "cell": int(o["cell"]), "cell_id": cid, "policy": o["policy"],
                             "levels": "-".join(f"{x:g}" for x in o["levels"]),
                             "switches": "-".join(f"{x:g}" for x in o["switches"]), "end_fast": end, "cycle": int(n),
                             "life": life, "age": "young" if n <= life / 2 else "aged",
                             "cat": c[0] if c else "none", "cause": c[1] if c else ""})
    return pd.DataFrame(rows)


def series(r):
    _, ddir, _, _ = DS[r.dataset]
    z = np.load(os.path.join(ROOT, ddir, f"cell{int(r.cell):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(int(r.cycle))
    t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
    w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
    ts = 60.0 * t; ts = ts - ts[0]
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    return ts, q, I, V


def plot(r, fn):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ts, q, I, V = series(r)
    L = [float(x) for x in r.levels.split("-")]
    S = [float(x) for x in str(r.switches).split("-") if x not in ("", "nan")]
    edges = [0.0] + S + [r.end_fast]
    fig, ax = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    ax[0].plot(q, I, ".-", ms=2, lw=0.6, color="k")
    for k, C in enumerate(L + [1.0]):
        lo, hi = (edges[k], edges[k + 1]) if k < len(L) else (r.end_fast, 100)
        b = max(LEVEL_TOL_REL * C, LEVEL_TOL_ABS)
        ax[0].fill_between([lo, hi], C - b, C + b, color="tab:blue", alpha=0.2)
    for Q in S + [r.end_fast]:
        ax[0].axvspan(Q - EPS_Q, Q + EPS_Q, color="tab:orange", alpha=0.2)
    ax[0].set_ylabel("current (C-rate)")
    ax[1].plot(q, V, ".-", ms=2, lw=0.6, color="k"); ax[1].axhline(3.6, color="tab:red", lw=0.8)
    ax[1].set_ylim(3.0, 3.65); ax[1].set_ylabel("voltage (V)"); ax[1].set_xlabel("throughput (% of 1.1 Ah)")
    ax[0].set_title(f"{r.ID}: declared {r.policy_decl} (blue: level bands, orange: switching bands)", fontsize=9)
    for g in np.flatnonzero(np.diff(ts) > 60.0):
        for a in ax: a.axvline(q[g], color="tab:purple", ls=":", lw=0.8)
    fig.tight_layout(); fig.savefig(fn, dpi=110); plt.close(fig)


def main():
    os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
    F = frame()
    rng = np.random.default_rng(SEED)
    picks = []
    sizes = F.groupby(["dataset", "cat", "age"]).size().rename("frame").reset_index()
    for ds in DS:
        picks += list(F.index[(F.dataset == ds) & (F.cat == "deviation")])
        for cat in ("taper", "insufficient", "none"):
            g = F[(F.dataset == ds) & (F.cat == cat)]
            y, a = g.index[g.age == "young"].to_numpy(), g.index[g.age == "aged"].to_numpy()
            ny = min(PER // 2, y.size); na = min(PER - ny, a.size); ny = min(PER - na, y.size)
            picks += list(rng.choice(y, ny, replace=False)) + list(rng.choice(a, na, replace=False))
    S = F.loc[picks].sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    S["ID"] = [f"H{k:03d}" for k in range(len(S))]
    pol = []
    for r in S.itertuples():
        if r.dataset == "HUST":
            pol.append(f"5C to {r.end_fast:g}% then 1C (one fast step)")
        else:
            L = r.policy.split("-")
            pol.append(" / ".join(f"{L[k]}C {20 * k}-{20 * (k + 1)}%" for k in range(4)) + " then 1C")
    S["policy_decl"] = pol
    S[["ID", "dataset", "cell", "cell_id", "policy_decl", "levels", "switches", "end_fast", "cycle"]].to_csv(
        os.path.join(OUT, "SAMPLE.csv"), index=False)
    S[["ID", "dataset", "cell", "cell_id", "cycle", "age", "cat", "cause"]].to_csv(
        os.path.join(OUT, "KEY_do_not_open_before_rating.csv"), index=False)
    sizes.to_csv(os.path.join(OUT, "frame_sizes.csv"), index=False)
    for r in S.itertuples():
        plot(r, os.path.join(OUT, "plots", f"{r.ID}.png"))
    print(len(S), "charges"); print(S.groupby(["dataset", "cat", "age"]).size()); print(sizes.to_string())


if __name__ == "__main__":
    main()
