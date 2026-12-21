"""Deviation adjudication sample (steelman round 2, 2026-11-16; internal critique A MAJOR 1, internal critique B MAJOR 2).

Goal: precision of the deviation category under the frozen rules (paper configuration, PAUSE_TRIG=1) on charges that
no earlier rating saw. Frames, from the cached runs of the paper (Q_SRC=int):
  * Severson deviations after cycle 100 (experiments/out/categories_cache_99999_dl_pl.pkl), minus every charge of the
    earlier samples (results/adjudication/KEY_do_not_open_before_rating.csv); 40 drawn without replacement
    (seed 20261117), or all if fewer remain;
  * every held-out deviation (Attia: none; HUST: one, already rated in results/adjudication_heldout as H074; included
    again under a new ID so the raters see it in this context);
  * controls, so that the raters cannot infer the category from the sample: 20 Severson charges after cycle 100 not in
    any earlier sample, 7 protective taper, 7 insufficient evidence, 6 no finding.
Output (blind): results/adjudication_dev_r2/SAMPLE.csv, plots/<ID>.png; key: KEY_do_not_open_before_rating.csv;
frame sizes: frame_sizes.csv. Rater instructions: rater_kit/RATER_INSTRUCTIONS.md (written separately).
usage: .venv/bin/python experiments/dev_r2_sample.py
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import heldout_sample as HS  # noqa: E402  (plot and series helpers)

SEED = 20261117
OUT = os.path.join(ROOT, "results/adjudication_dev_r2")
N_DEV, N_CTRL = 40, {"taper": 7, "insufficient": 7, "none": 6}
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
DIRS = {"Severson": "data/processed", "HUST": "data/processed_hust/hust", "Attia": "data/processed_attia/2019-01-24"}


def severson_frame():
    S = pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
    rows = []
    for x in S:
        if (x["batch"], int(x["cell"])) in EXCL:
            continue
        for n in x["cycles"]:
            if int(n) <= 100:
                continue
            c = x["cat"].get(int(n)) or x["cat"].get(n)
            rows.append({"dataset": "Severson", "batch": x["batch"], "cell": int(x["cell"]),
                         "cell_id": f"{x['batch']}/{int(x['cell'])}", "policy": x["policy"],
                         "levels": f"{x['C1']:g}-{x['C2']:g}", "switches": f"{x['Q1']:g}", "end_fast": 80.0,
                         "cycle": int(n), "cat": c[0] if c else "none", "cause": c[1] if c else ""})
    return pd.DataFrame(rows)


def series(r):
    z = np.load(os.path.join(ROOT, DIRS[r.dataset], *( [r.batch] if r.dataset == "Severson" else [] ),
                             f"cell{int(r.cell):03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(int(r.cycle))
    t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
    w = HS.FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
    ts = 60.0 * t; ts = ts - ts[0]
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    return ts, q, I, V


def main():
    os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
    F = severson_frame()
    old = pd.read_csv(os.path.join(ROOT, "results/adjudication/KEY_do_not_open_before_rating.csv"))
    seen = set(zip(old.batch, old.cell.astype(int), old.cycle.astype(int)))
    F["seen"] = [(b, c, n) in seen for b, c, n in zip(F.batch, F.cell, F.cycle)]
    sizes = F.groupby(["cat", "seen"]).size().rename("frame").reset_index()
    rng = np.random.default_rng(SEED)
    A = F[~F.seen]
    dev = A.index[A.cat == "deviation"].to_numpy()
    picks = list(rng.choice(dev, min(N_DEV, dev.size), replace=False))
    for cat, k in N_CTRL.items():
        g = A.index[A.cat == cat].to_numpy()
        picks += list(rng.choice(g, min(k, g.size), replace=False))
    S = F.loc[picks].copy()
    # held-out deviations (HUST: one; Attia: none), from the held-out key
    H = pd.read_csv(os.path.join(ROOT, "results/adjudication_heldout/KEY_do_not_open_before_rating.csv"))
    HS_ = pd.read_csv(os.path.join(ROOT, "results/adjudication_heldout/SAMPLE.csv")).set_index("ID")
    for r in H[H.cat == "deviation"].itertuples():
        s = HS_.loc[r.ID]
        S = pd.concat([S, pd.DataFrame([{"dataset": r.dataset, "batch": "", "cell": int(r.cell), "cell_id": r.cell_id,
                                          "policy": s.policy_decl, "levels": s.levels, "switches": s.switches,
                                          "end_fast": s.end_fast, "cycle": int(r.cycle), "cat": r.cat, "cause": r.cause,
                                          "seen": True, "heldout_id": r.ID}])], ignore_index=True)
    S = S.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    S["ID"] = [f"D{k:03d}" for k in range(len(S))]
    S["policy_decl"] = [p if d != "Severson" else
                        (lambda L, Q: f"{L[0]}C to {Q}% then {L[1]}C to 80% then 1C")(
                            r.levels.split("-"), r.switches) for p, d, r in zip(S.policy, S.dataset, S.itertuples())]
    S[["ID", "dataset", "cell", "cell_id", "policy_decl", "levels", "switches", "end_fast", "cycle"]].to_csv(
        os.path.join(OUT, "SAMPLE.csv"), index=False)
    S[["ID", "dataset", "batch", "cell", "cell_id", "cycle", "cat", "cause"] +
      (["heldout_id"] if "heldout_id" in S else [])].to_csv(os.path.join(OUT, "KEY_do_not_open_before_rating.csv"),
                                                              index=False)
    sizes.to_csv(os.path.join(OUT, "frame_sizes.csv"), index=False)
    HS.series = series                     # plot() reads the charge through series()
    for r in S.itertuples():
        HS.plot(r, os.path.join(OUT, "plots", f"{r.ID}.png"))
    print(len(S), "charges"); print(S.groupby(["dataset", "cat"]).size()); print(sizes.to_string())


if __name__ == "__main__":
    main()
