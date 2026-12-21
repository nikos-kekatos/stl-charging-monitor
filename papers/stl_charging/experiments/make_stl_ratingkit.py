"""Blind rating kit for advance-satisfied charges after a limit contact (steelman review r1, MAJOR 1, 2026-11-16).

Population (frozen monitor v6, adv, integrated throughput, frozen constants): charges after cycle 100 whose adv verdict
is satisfied and in which a fast step reaches L- (fast_vlim), i.e. the charges that the advance reading admits after a
limit contact. Severson (4.36C cells excluded), Attia batch9, HUST.
Stratified random sample, seed 20261116: Severson 10 per band (101-400, 401-700, 701-end), Attia 7 (101-700) + 8
(701-end), HUST 7 (101-1500) + 8 (1501-end); 60 charges, IDs S001..S060 in random order, three batches of 20.
Files (results/adjudication_stl_r1/):
  SAMPLE.csv                      ID, dataset, batch, cell, cycle, declared policy (no verdict)
  KEY_do_not_open_before_rating.csv  ID with stratum, frame size and the monitor outputs
  plots/<ID>.png                  current vs throughput with declared bands, voltage vs throughput
  rater_kit/RATER_INSTRUCTIONS.md the companion study's instructions, adapted to the three datasets
Trace helper: experiments/adjudication_trace_stl.py <ID> [--steps | q_from q_to | --cycle n]
usage: ../protocol_monitoring/.venv/bin/python experiments/make_stl_ratingkit.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
OUT = os.path.join(ROOT, "results/adjudication_stl_r1")
EX = {("2018-04-12", c) for c in (7, 10, 16, 45)}
SEED = 20261116


def load_charge(dataset, batch, cell, cycle):
    if dataset == "severson":
        p = os.path.join(M.COMP, "data/processed", batch, f"cell{int(cell):03d}.npz")
    elif dataset == "attia":
        p = os.path.join(M.COMP, "data/processed_attia/2019-01-24", f"cell{int(cell):03d}.npz")
    else:
        p = os.path.join(M.COMP, "data/processed_hust/hust", f"cell{int(cell):03d}.npz")
    z = np.load(p)
    o, nos = z["offsets"], list(z["cycle_no"])
    j = nos.index(int(cycle))
    t, V, I = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVI")
    return M.charge_raw(t, V, I)


def declaration(dataset, row):
    """(levels, switches, end, text)"""
    if dataset == "severson":
        C1, Q1, C2 = row.C1, row.Q1, row.C2
        return [C1, C2], [Q1], 80.0, f"{C1:g}C({Q1:g}%)-{C2:g}C, then 1C to 3.6 V and constant voltage"
    if dataset == "attia":
        L = [row.CC1, row.CC2, row.CC3, row.CC4]
        return L, [20.0, 40.0, 60.0], 80.0, ("four steps " + "-".join(f"{x:g}C" for x in L)
                                               + " over 0-20/20-40/40-60/60-80 %, then 1C to 3.6 V and constant voltage")
    return [5.0], [], 78.0, "5C up to 78 %, then 1C to 3.6 V and constant voltage"


def frames():
    s = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"), low_memory=False)
    s = s[~s[["batch", "cell"]].apply(tuple, axis=1).isin(EX)].assign(dataset="severson")
    a = pd.read_csv(os.path.join(ROOT, "results/attia_s1_cycles.csv.gz"), low_memory=False).assign(dataset="attia", batch="2019-01-24")
    h = pd.read_csv(os.path.join(ROOT, "results/hust_s1_cycles.csv.gz"), low_memory=False).assign(dataset="hust", batch="hust")
    out = []
    for d, bands in ((s, [(101, 400), (401, 700), (701, 99999)]), (a, [(101, 700), (701, 99999)]),
                     (h, [(101, 1500), (1501, 99999)])):
        f = d[(d.cycle > 100) & (d.adv_verdict == "sat") & (d.fast_vlim == True)].copy()  # noqa: E712
        f["stratum"] = None
        for lo, hi in bands:
            f.loc[(f.cycle >= lo) & (f.cycle <= hi), "stratum"] = f"{f.dataset.iloc[0]} {lo}-{hi if hi < 99999 else 'end'}"
        out.append(f)
    return pd.concat(out, ignore_index=True)


def plot(ID, raw, levels, switches, end, text, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ts, V, I, q = raw
    fig, ax = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
    starts = [0.0] + list(switches)
    ends = list(switches) + [end]
    for L, a, b in zip(levels, starts, ends):
        tol = max(0.03 * L, 0.05)
        ax[0].fill_between([a, b], L - tol, L + tol, color="tab:blue", alpha=0.2, lw=0)
    ax[0].fill_between([end, max(q.max(), end + 1)], 1 - 0.05, 1 + 0.05, color="tab:blue", alpha=0.2, lw=0)
    for s in list(switches) + [end]:
        ax[0].axvspan(s - 2, s + 2, color="tab:orange", alpha=0.15, lw=0)
    ax[0].plot(q, I, ".-", ms=2, lw=0.6, color="k")
    ax[0].set_ylabel("current (C-rate)")
    ax[0].set_title(f"{ID}: declared {text}", fontsize=9)
    ax[1].plot(q, V, ".-", ms=2, lw=0.6, color="k")
    ax[1].axhline(3.6, color="r", lw=0.8)
    ax[1].set_ylim(max(3.2, V.min() - 0.02), 3.62)
    ax[1].set_ylabel("voltage (V)")
    ax[1].set_xlabel("throughput (% of 1.1 Ah)")
    gaps = np.flatnonzero(np.diff(ts) > 60)
    for g in gaps:
        for a_ in ax:
            a_.axvline(q[g], color="purple", ls=":", lw=0.8)
    for a_ in ax:
        a_.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def main():
    rng = np.random.default_rng(SEED)
    F = frames()
    n_per = {"severson 101-400": 10, "severson 401-700": 10, "severson 701-end": 10, "attia 101-700": 7,
             "attia 701-end": 8, "hust 101-1500": 7, "hust 1501-end": 8}
    picks = []
    for st, k in n_per.items():
        g = F[F.stratum == st]
        idx = rng.choice(g.index.to_numpy(), size=k, replace=False)
        P = F.loc[idx].copy()
        P["frame"] = len(g)
        picks.append(P)
    P = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)
    P["ID"] = [f"S{i + 1:03d}" for i in range(len(P))]
    P["rating_batch"] = [1 + i // 20 for i in range(len(P))]
    sev = pd.read_csv(os.path.join(M.COMP, "data/processed/severson_features.csv"))
    att = pd.read_csv(os.path.join(M.COMP, "data/processed_attia/attia_features.csv"))
    os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
    os.makedirs(os.path.join(OUT, "rater_kit"), exist_ok=True)
    rows = []
    for r in P.itertuples():
        if r.dataset == "severson":
            pr = sev[(sev.batch == r.batch) & (sev.cell == r.cell)].iloc[0]
        elif r.dataset == "attia":
            pr = att[att.cell == r.cell].iloc[0]
        else:
            pr = None
        levels, switches, end, text = declaration(r.dataset, pr)
        raw = load_charge(r.dataset, r.batch, r.cell, r.cycle)
        plot(r.ID, raw, levels, switches, end, text, os.path.join(OUT, "plots", f"{r.ID}.png"))
        cid = r.cell_id if r.dataset == "hust" else ""
        rows.append({"ID": r.ID, "rating_batch": r.rating_batch, "dataset": r.dataset, "batch": r.batch,
                     "cell": int(r.cell), "cell_id": cid, "cycle": int(r.cycle), "declared": text,
                     "levels": "|".join(f"{x:g}" for x in levels), "switches": "|".join(f"{x:g}" for x in switches),
                     "end_fast": end})
    pd.DataFrame(rows).to_csv(os.path.join(OUT, "SAMPLE.csv"), index=False)
    keep = ["ID", "rating_batch", "dataset", "stratum", "frame", "batch", "cell", "cycle", "adv_verdict", "hold_verdict",
            "none_verdict", "q_vlim", "q_end"] + [c for c in ("advanced", "comp_cat", "comp_cause") if c in P]
    P[keep].to_csv(os.path.join(OUT, "KEY_do_not_open_before_rating.csv"), index=False)
    print(P.groupby("stratum").agg(n=("ID", "size"), frame=("frame", "first")))


if __name__ == "__main__":
    main()
