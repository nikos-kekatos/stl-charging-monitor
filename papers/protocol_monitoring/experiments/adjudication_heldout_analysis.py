"""Held-out adjudication analysis (steelman round 1, 2026-11-16).

Ratings: results/adjudication_heldout/ratings_{A,B}_b{1,2,3}.csv (A = Claude Opus, B = Claude Sonnet, blind to the
key, instructions rater_kit/RATER_INSTRUCTIONS.md); disagreements settled by a third LLM (Claude Opus) in
consensus.csv. Labels: 0 no difference, 1 departure, 2 protective, 3 data, 4 cannot tell.
Per monitor category (frozen rules; key KEY_do_not_open_before_rating.csv): label counts and the departure share with
a Wilson 95 % interval (for deviation: precision; for the other categories: missed departures). Sensitivity: the
close calls named by the adjudicator (H052, H067 -> 0; H021, H027, H039 -> 0) flipped.
Output: results/ADJUDICATION_HELDOUT.md, results/adjudication_heldout/adjudication_heldout.json
usage: .venv/bin/python experiments/adjudication_heldout_analysis.py
"""
import glob, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
from adjudication_analysis import kappa, wilson, LAB
A = os.path.join(ROOT, "results/adjudication_heldout")
CLOSE = {"H052": 0, "H067": 0, "H021": 0, "H027": 0, "H039": 0}


def ratings(r):
    d = pd.concat([pd.read_csv(f, dtype={"ID": str}) for f in sorted(glob.glob(os.path.join(A, f"ratings_{r}_b*.csv")))])
    assert not d.ID.duplicated().any()
    return d.set_index("ID")


def table(D, col):
    rows, out = [], {}
    for c in ("deviation", "taper", "insufficient", "none"):
        g = D[D.cat == c]
        cnt = {k: int((g[col] == k).sum()) for k in LAB}
        lo, hi = wilson(cnt[1], len(g))
        out[c] = {"n": len(g), "counts": cnt, "departure_ci": [lo, hi]}
        rows.append(f"| {c} | {len(g)} | " + " | ".join(str(cnt[k]) for k in LAB) + f" | {cnt[1]}/{len(g)} [{lo:.2f}, {hi:.2f}] |")
    return rows, out


def main():
    K = pd.read_csv(os.path.join(A, "KEY_do_not_open_before_rating.csv"), dtype={"ID": str}).set_index("ID")
    RA, RB = ratings("A"), ratings("B")
    assert set(K.index) == set(RA.index) == set(RB.index)
    D = K.join(RA[["label"]].rename(columns={"label": "A"})).join(RB[["label"]].rename(columns={"label": "B"}))
    C = pd.read_csv(os.path.join(A, "consensus.csv"), dtype={"ID": str}).set_index("ID")
    D["cons"] = np.where(D.A == D.B, D.A, -1)
    for i, r in C.iterrows():
        if D.at[i, "cons"] == -1:
            D.at[i, "cons"] = int(r.label)
    unresolved = int((D.cons == -1).sum()); D.loc[D.cons == -1, "cons"] = 4
    D["sens"] = [CLOSE.get(i, v) for i, v in zip(D.index, D.cons)]
    agree = int((D.A == D.B).sum())
    k5 = kappa(D.A, D.B); kd = kappa((D.A == 1).astype(int), (D.B == 1).astype(int), (0, 1))
    head = "| monitor category | n | " + " | ".join(LAB.values()) + " | departures [95 % CI] |"
    sep = "|" + "---|" * (len(LAB) + 3)
    r1, o1 = table(D, "cons"); r2, o2 = table(D, "sens")
    L = ["# Held-out adjudication (experiments/adjudication_heldout_analysis.py)", "",
         "Attia and HUST charges, rules frozen; raters A (Claude Opus) and B (Claude Sonnet) blind to the key; third LLM "
         "adjudicator on disagreements. Not a human adjudication.", "",
         f"Charges {len(D)}; agreement {agree}/{len(D)} ({agree / len(D):.3f}); kappa (5 labels) {k5:.3f}; kappa departure "
         f"vs not {kd:.3f}; disagreements {len(D) - agree}; unresolved {unresolved}.", "",
         "## Consensus labels by monitor category", "", head, sep, *r1, "",
         "## Sensitivity: close calls flipped to no difference (" + ", ".join(CLOSE) + ")", "", head, sep, *r2, "",
         "## By dataset and age (consensus)", "",
         pd.crosstab([D.dataset, D.cat, D.age], D.cons.map(LAB)).to_markdown(), "",
         "## Departures (consensus)", "", D[D.cons == 1][["dataset", "cell_id", "cycle", "cat", "cause", "A", "B"]].to_markdown(), ""]
    open(os.path.join(ROOT, "results/ADJUDICATION_HELDOUT.md"), "w").write("\n".join(L) + "\n")
    json.dump({"n": len(D), "agree": agree, "kappa": k5, "kappa_departure": kd, "consensus": o1, "sensitivity": o2},
              open(os.path.join(A, "adjudication_heldout.json"), "w"), indent=1, default=float)
    D.to_csv(os.path.join(A, "adjudication_heldout_merged.csv"))
    print("\n".join(L))


if __name__ == "__main__":
    main()
