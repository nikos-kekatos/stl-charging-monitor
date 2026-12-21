"""Example Attia charge plots: current and voltage vs charge throughput (cycler Qc, % of 1.1 Ah),
one young (cycle 11) and one aged (cycle = cycle_life) charge for two cells.
usage: .venv/bin/python experiments/attia_plots.py"""
import csv, os, sys
import h5py, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocess import dedupe
from attia_features import drop_t_glitches, RAW, OUT, QNOM

feats = {int(r["cell"]): r for r in csv.DictReader(open(os.path.join(OUT, "attia_features.csv")))}
os.makedirs(os.path.join(OUT, "plots"), exist_ok=True)
f = h5py.File(RAW, "r"); b = f["batch"]
INK, MUTED, LINE = "#1f2328", "#6e7781", "#2f6db5"
for cell in (0, 9):
    r = feats[cell]; cc = [float(r[k]) for k in ("CC1", "CC2", "CC3", "CC4")]
    for cyc in (11, int(r["cycle_life"])):
        cr = f[b["cycles"][cell, 0]]
        t, V, I, Q = (np.asarray(f[cr[n][cyc - 1, 0]]).ravel() for n in ("t", "V", "I", "Qc"))
        t, V, I, Q = drop_t_glitches(*dedupe(t, V, I, Q))
        neg = np.where(I < -0.1)[0]; ce = neg[0] if neg.size else I.size
        x = Q[:ce] / QNOM * 100
        fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(7, 5.2), dpi=150)
        for a in (a1, a2):
            for s in (20, 40, 60, 80):
                a.axvline(s, color=MUTED, lw=0.6, ls=":")
            a.spines[["top", "right"]].set_visible(False); a.grid(axis="y", color="#d0d7de", lw=0.5)
        for k, lvl in enumerate(cc):
            a1.hlines(lvl, 20 * k, 20 * (k + 1), color=MUTED, lw=1.2, ls="--")
        a1.hlines(1.0, 80, 100, color=MUTED, lw=1.2, ls="--")
        a1.plot(x, I[:ce], color=LINE, lw=1.4)
        a1.set_ylabel("current (C-rate)", color=INK)
        a2.axhline(3.6, color=MUTED, lw=1.0, ls="--"); a2.text(1, 3.605, "3.6 V limit", color=MUTED, fontsize=8, va="bottom")
        a2.plot(x, V[:ce], color=LINE, lw=1.4)
        a2.set_ylabel("voltage (V)", color=INK); a2.set_xlabel("charge throughput Qc (% of 1.1 Ah)", color=INK)
        a2.set_ylim(3.2, 3.65); a1.set_xlim(0, 100)
        a1.set_title(f"cell {cell} (channel {r['channel_id']}), policy {r['policy']}, cycle {cyc} "
                     f"of life {r['cycle_life']}; dashed = declared", fontsize=9, color=INK)
        fig.tight_layout()
        p = os.path.join(OUT, "plots", f"cell{cell:03d}_cycle{cyc:04d}.png"); fig.savefig(p); plt.close(fig); print(p)
