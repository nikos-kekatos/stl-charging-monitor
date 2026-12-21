"""Figure: one aged recorded charge with the declared levels, the guards L+ and L-, the advance flags A1 and s2 and
the verdicts of the variants none, hold and adv (steelman review r1, rubric item 8, 2026-11-16).
Charge: 2017-05-12 cell 15, 5.4C(60%)-3C, cycle 626 (results/s1_cycles.csv.gz: adv sat, hold viol lev, none viol lev,
advanced, q_vlim 55.7 %).
Output: figures/trace_aged.pdf, results/FIG_TRACE.md (the plotted verdicts, for the caption's src)
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/fig_trace.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
BATCH, CELL, CYCLE, C1, Q1, C2 = "2017-05-12", 15, 626, 5.4, 60.0, 3.0


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for n, (t, V, I, T) in M.cell_cycles(BATCH, CELL):
        if n == CYCLE:
            break
    verd = {}
    for var in ("none", "hold", "adv"):
        M.VARIANT = var
        res, S = M.monitor_charge(t, V, I, C1, Q1, C2)
        verd[var] = (res["verdict"], res["first"])
    M.VARIANT = "adv"
    res, S = M.monitor_charge(t, V, I, C1, Q1, C2)
    P = M._two(C1, Q1, C2)
    _, _, Lp, Ap, sp = M.reading_n(S, P, "viol")
    _, _, Ls, As, ss = M.reading_n(S, P, "sat")
    q, Vg, Ig = S["q"], S["V"], S["I"]
    sel = q <= 84
    fig, ax = plt.subplots(3, 1, figsize=(7.2, 5.2), sharex=True, gridspec_kw={"height_ratios": [2.2, 1.6, 1.0]})
    for L, a, b in ((C1, 0, Q1), (C2, Q1, 80)):
        tol = max(0.03 * L, 0.05)
        ax[0].fill_between([a, b], L - tol, L + tol, color="tab:blue", alpha=0.18, lw=0)
    ax[0].fill_between([80, 84], 0.95, 1.05, color="tab:blue", alpha=0.18, lw=0)
    for s_ in (Q1, 80):
        for a_ in ax[:2]:
            a_.axvspan(s_ - M.EPS, s_ + M.EPS, color="tab:orange", alpha=0.12, lw=0)
    ax[0].plot(q[sel], Ig[sel], "-", lw=0.9, color="k")
    ax[0].set_ylabel("current (C)")
    ax[1].plot(q[sel], Vg[sel], "-", lw=0.9, color="k")
    ax[1].axhline(M.VL_S, color="tab:red", lw=0.7)
    ax[1].axhline(M.VL_P, color="tab:red", lw=0.7, ls="--")
    ax[1].text(1, M.VL_S + 0.002, r"$V_S$", color="tab:red", fontsize=8)
    ax[1].text(1, M.VL_P - 0.012, r"$V_P$", color="tab:red", fontsize=8)
    ax[1].set_ylim(3.42, 3.615)
    ax[1].set_ylabel("voltage (V)")
    rows = [(r"$L^+$", Lp), (r"$L^-$", Ls), (r"$A_1$ (perm.)", Ap[0]), (r"$s_2$ (perm.)", sp[1])]
    for k, (lab, x) in enumerate(rows):
        y = len(rows) - 1 - k
        ax[2].fill_between(q[sel], y + 0.1, y + 0.1 + 0.8 * x[sel].astype(float), step="post", color="0.3", lw=0)
        ax[2].text(-1, y + 0.4, lab, ha="right", va="center", fontsize=8)
    ax[2].set_yticks([])
    ax[2].set_ylim(0, len(rows))
    ax[2].set_xlabel("throughput (% of 1.1 Ah)")
    hq = verd["hold"][1][2] if verd["hold"][1] else None
    if hq is not None:
        for a_ in ax:
            a_.axvline(hq, color="tab:purple", lw=0.8, ls=":")
        ax[0].text(hq + 0.8, C1 - 2.0, "first violation\nof hold and none", color="tab:purple", fontsize=8)
    ax[0].set_title(f"{BATCH} cell {CELL}, {C1:g}C({Q1:g}%)-{C2:g}C, cycle {CYCLE}: none {verd['none'][0]}, "
                    f"hold {verd['hold'][0]}, adv {verd['adv'][0]}", fontsize=9)
    ax[2].set_xlim(-0.5, 84)
    fig.tight_layout()
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    fig.savefig(os.path.join(ROOT, "figures/trace_aged.pdf"))
    first_L = float(q[np.flatnonzero(Lp)[0]]) if Lp.any() else None
    first_Ls = float(q[np.flatnonzero(Ls)[0]]) if Ls.any() else None
    L = ["# Figure trace_aged (experiments/fig_trace.py)", "",
         f"charge {BATCH} cell {CELL} {C1:g}C({Q1:g}%)-{C2:g}C cycle {CYCLE}",
         f"verdicts: {verd}", f"first L+ at q = {first_L}, first L- at q = {first_Ls}",
         f"A1 (permissive) first at q = {float(q[np.flatnonzero(Ap[0])[0]]) if Ap[0].any() else None}"]
    open(os.path.join(ROOT, "results/FIG_TRACE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
