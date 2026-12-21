"""Three-panel trace figure for the main paper (steelman round 1, 2026-11-16): (a) a 4.36C cell against a 4.8C cell
with the same label, (b) a protective taper, (c) a charge with insufficient evidence. Recorded data, cycle and cell
named in the panel titles; categories from experiments/out/categories_cache_99999_dl_pl.pkl (paper configuration).
Output: figures/fig_traces.pdf
usage: .venv/bin/python experiments/fig_traces.py
"""
import os, pickle, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import fault_injection as FI

CAT = {(c["batch"], int(c["cell"])): c for c in pickle.load(open(os.path.join(ROOT, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))}


def trace(b, c, n):
    z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"]); j = nos.index(n)
    t, V, I, T = (z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT")
    w = FI.charge_window(t, V, I, T); t, V, I = t[w], V[w], I[w]
    ts = 60.0 * t
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    k = q <= 85
    return q[k], I[k], V[k]


def cat(b, c, n):
    v = CAT[(b, c)]["cat"].get(n)
    return v[0] if v else "no finding"


def main():
    plt.rcParams.update({"font.size": 8})
    fig, ax = plt.subplots(1, 3, figsize=(7.2, 2.4), sharey=False)
    # (a)
    for (b, c, n, ls, lab) in (("2018-04-12", 7, 50, "-", "2018-04-12/7"), ("2017-05-12", 7, 50, "--", "2017-05-12/7")):
        q, I, V = trace(b, c, n)
        ax[0].plot(q, I, ls, lw=0.9, color="k", label=f"{lab}: {cat(b, c, n)}")
    ax[0].axhspan(4.8 * 0.97, 4.8 * 1.03, color="tab:blue", alpha=0.2, lw=0)
    ax[0].set_title("(a) both labelled 4.8C(80%)-4.8C, cycle 50")
    ax[0].set_ylabel("current (C-rate)"); ax[0].legend(loc="lower left", fontsize=6, frameon=False)
    # (b), (c)
    for a, (b, c, n, title) in zip(ax[1:], (("2017-06-30", 0, 50, "(b) 1C(4%)-6C, 2017-06-30/0, cycle 50"),
                                            ("2017-06-30", 17, 2, "(c) 4.4C(24%)-5C, 2017-06-30/17, cycle 2"))):
        q, I, V = trace(b, c, n)
        a.plot(q, I, "-", lw=0.9, color="k")
        a2 = a.twinx(); a2.plot(q, V, "-", lw=0.8, color="tab:red"); a2.axhline(3.6, color="tab:red", lw=0.5, ls=":")
        a2.set_ylim(3.0, 3.65)
        if a is ax[2]:
            a2.set_ylabel("voltage (V)", color="tab:red")
        a.set_title(f"{title}\nmonitor: {cat(b, c, n)}", fontsize=7)
        if a is ax[2]:   # steelman r2: the 5C -> 4.55C step-down at about 78 % is too small to see at full scale
            ins = a.inset_axes([0.08, 0.08, 0.42, 0.42])
            m = (q >= 74) & (q <= 82)
            ins.plot(q[m], I[m], ".-", ms=2, lw=0.8, color="k")
            j = int(np.flatnonzero((I[:-1] > 4.8) & (I[1:] < 4.7))[0])
            ins.annotate(f"{V[j]:.4f} V", (q[j], I[j]), xytext=(q[j] - 3.5, 4.45), fontsize=5, color="tab:red",
                         arrowprops={"arrowstyle": "-", "lw": 0.4, "color": "tab:red"})
            ins.set_ylim(4.3, 5.2); ins.set_xlim(74, 82)
            ins.tick_params(labelsize=5, length=2)
            ins.set_title("zoom 74-82 %", fontsize=5, pad=1)
    ax[0].set_title(ax[0].get_title() + f"\nmonitor: {cat('2018-04-12', 7, 50)} / {cat('2017-05-12', 7, 50)}", fontsize=7)
    for a in ax:
        a.set_xlabel("throughput (% of 1.1 Ah)"); a.set_xlim(0, 85); a.set_ylim(0, 6.5)
    fig.tight_layout()
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    fig.savefig(os.path.join(ROOT, "figures/fig_traces.pdf")); fig.savefig(os.path.join(ROOT, "figures/fig_traces.png"), dpi=150)
    print({k: cat(*k) for k in [("2018-04-12", 7, 50), ("2017-05-12", 7, 50), ("2017-06-30", 0, 50), ("2017-06-30", 17, 2)]})


if __name__ == "__main__":
    main()
