"""Analysis of the round-3 disagreement and missed-departure sample (results/adjudication_r3/), 2026-11-16.
Labels: 0 no difference, 1 departure, 2 protective, 3 data, 4 cannot tell. Consensus: agreements stand, disagreements
take the label of results/adjudication_r3/consensus.csv. Per stratum: departure count with a Wilson 95 % interval and,
where a cell contributes more than one charge, a cell-cluster bootstrap interval (10,000 draws, seed 1). Missed
departures among insufficient-evidence charges after cycle 100: d1 and d2 weighted by their frame sizes
(frame_sizes.csv), with the upper Wilson bound of each stratum as a conservative bound.
Output: results/ADJUDICATION_R3.md, results/adjudication_r3/adjudication_r3_merged.csv
"""
import glob, os
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
A = os.path.join(ROOT, "results/adjudication_r3")
NAMES = {"a": "automaton deviation, checker not", "b": "checker deviation, automaton not",
         "c": "automaton insufficient, checker taper", "d1": "insufficient, deviation under rule R2",
         "d2": "insufficient, insufficient under R2", "ctrl_taper": "control taper", "ctrl_none": "control no finding"}


def wilson(k, n, z=1.96):
    if n == 0: return (np.nan, np.nan)
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def kappa(a, b, cats=range(5)):
    a, b = np.asarray(a), np.asarray(b); po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def ratings(r):
    d = pd.concat([pd.read_csv(f, dtype={"ID": str}) for f in sorted(glob.glob(os.path.join(A, f"ratings_{r}_b*.csv")))])
    assert not d.ID.duplicated().any(); return d.set_index("ID")


K = pd.read_csv(os.path.join(A, "KEY_do_not_open_before_rating.csv"), dtype={"ID": str}).set_index("ID")
RA, RB = ratings("A"), ratings("B")
assert set(K.index) == set(RA.index) == set(RB.index)
D = K.join(RA.label.rename("A")).join(RB.label.rename("B"))
D["cons"] = np.where(D.A == D.B, D.A, -1)
cf = os.path.join(A, "consensus.csv")
if os.path.exists(cf):
    C = pd.read_csv(cf, dtype={"ID": str}).set_index("ID")
    for i in C.index:
        if D.at[i, "cons"] == -1: D.at[i, "cons"] = int(C.at[i, "label"])
D.loc[D.cons == -1, "cons"] = 4
D["dep"] = (D.cons == 1).astype(int)
F = pd.read_csv(os.path.join(A, "frame_sizes.csv")).set_index("stratum")
L = ["# Round-3 adjudication: automaton/checker disagreements and missed departures (experiments/r3_analysis.py)", "",
     "Raters: Claude Opus (A) and Claude Sonnet (B), blind, default settings; disagreements to a third Claude Opus.", "",
     f"Charges {len(D)}; agreement {int((D.A == D.B).sum())}/{len(D)}; kappa {kappa(D.A, D.B):.3f}; "
     f"kappa departure {kappa((D.A == 1).astype(int), (D.B == 1).astype(int), (0, 1)):.3f}", "",
     "| stratum | description | frame | n | cells | departure | protective | no difference | data | cannot tell | Wilson | cell bootstrap |",
     "|---|---|---|---|---|---|---|---|---|---|---|---|"]
rng = np.random.default_rng(1); out = {}
for s in NAMES:
    g = D[D.stratum == s]
    if g.empty: continue
    k, n = int(g.dep.sum()), len(g); lo, hi = wilson(k, n)
    pc = g.groupby("cell_id").dep.agg(["sum", "size"])
    if (pc["size"] > 1).any() and len(pc) > 1:
        cells = pc.index.to_numpy(); est = []
        for _ in range(10000):
            ss = rng.choice(cells, cells.size, replace=True); est.append(pc.loc[ss, "sum"].sum() / pc.loc[ss, "size"].sum())
        cb = "{:.2f}-{:.2f}".format(*np.percentile(est, [2.5, 97.5]))
    else:
        cb = "n/a (one charge per cell)"
    cnt = {c: int((g.cons == c).sum()) for c in range(5)}
    out[s] = (k, n, lo, hi)
    L.append(f"| {s} | {NAMES[s]} | {int(F.at[s, 'frame']):,} | {n} | {len(pc)} | {k} | {cnt[2]} | {cnt[0]} | {cnt[3]} | {cnt[4]} | "
             f"{lo:.2f}-{hi:.2f} | {cb} |")
fd1, fd2 = int(F.at["d1", "frame"]), int(F.at["d2", "frame"])
if "d1" in out and "d2" in out:
    p1, p2 = out["d1"][0] / out["d1"][1], out["d2"][0] / out["d2"][1]
    est = (fd1 * p1 + fd2 * p2) / (fd1 + fd2); ub = (fd1 * out["d1"][3] + fd2 * out["d2"][3]) / (fd1 + fd2)
    L += ["", f"Missed departures among insufficient-evidence charges after cycle 100 (d1 + d2 frames, {fd1 + fd2:,} charges): "
          f"point estimate {est:.3f}, conservative upper bound {ub:.3f} (frame-weighted upper Wilson bounds), "
          f"i.e. at most about {ub * (fd1 + fd2):.0f} charges"]
L += ["", "## Labels by stratum and rater", "", pd.crosstab([D.stratum, D.A], D.B).to_markdown(), ""]
open(os.path.join(ROOT, "results/ADJUDICATION_R3.md"), "w").write("\n".join(L) + "\n")
D.to_csv(os.path.join(A, "adjudication_r3_merged.csv")); print("\n".join(L))
