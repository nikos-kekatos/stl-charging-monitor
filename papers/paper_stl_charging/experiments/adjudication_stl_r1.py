"""Analysis of the round-1 STL rating sample (steelman review r1, MAJOR 1, 2026-11-16).
Sample: results/adjudication_stl_r1 (experiments/make_stl_ratingkit.py): 60 adv-satisfied charges after cycle 100
with a fast step at L- (Severson 30, Attia 15, HUST 15). Raters: A = Claude Opus, B = Claude Sonnet, blind, same
instructions; disagreements settled by a third LLM (Claude Opus) in consensus.csv. Not a human adjudication.
Output: results/ADJUDICATION_STL_R1.md, results/adjudication_stl_r1/merged.csv
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_stl_r1.py"""
import glob
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
D = os.path.join(ROOT, "results/adjudication_stl_r1")
LAB = {0: "no difference", 1: "departure", 2: "protective", 3: "data", 4: "cannot tell"}


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def kappa(a, b, cats):
    a, b = np.asarray(a), np.asarray(b)
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def ratings(r):
    d = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(D, f"ratings_{r}_b*.csv")))])
    assert not d.ID.duplicated().any()
    return d.set_index("ID")


def main():
    K = pd.read_csv(os.path.join(D, "KEY_do_not_open_before_rating.csv")).set_index("ID")
    A, B = ratings("A"), ratings("B")
    assert set(A.index) == set(B.index) == set(K.index)
    M = K.join(A[["label", "confidence", "cause"]].add_prefix("A_")).join(B[["label", "confidence", "cause"]].add_prefix("B_"))
    C = pd.read_csv(os.path.join(D, "consensus.csv")).set_index("ID")
    M["consensus"] = np.where(M.A_label == M.B_label, M.A_label, -1)
    for i, r in C.iterrows():
        if M.at[i, "consensus"] == -1:
            M.at[i, "consensus"] = int(r.label)
    assert (M.consensus >= 0).all()
    M["cons_name"] = M.consensus.map(LAB)
    M.to_csv(os.path.join(D, "merged.csv"))
    n = len(M)
    agree = int((M.A_label == M.B_label).sum())
    k5 = kappa(M.A_label, M.B_label, range(5))
    kd = kappa((M.A_label == 1).astype(int), (M.B_label == 1).astype(int), (0, 1))
    dep = int((M.consensus == 1).sum())
    anydep = int(((M.A_label == 1) | (M.B_label == 1)).sum())
    lo, hi = wilson(dep, n)
    L = ["# Round-1 STL adjudication: adv-satisfied charges after a limit contact (experiments/adjudication_stl_r1.py)", "",
         "Raters: A Claude Opus, B Claude Sonnet (blind, same instructions); disagreements settled by a third LLM. "
         "Not a human adjudication.", "",
         f"Charges {n}; agreement {agree} of {n}; Cohen's kappa (5 labels) {k5:.3f}; kappa departure vs not {kd}; "
         f"departures by consensus {dep} (95 % Wilson {lo:.3f}-{hi:.3f}); charges that any rater called a departure {anydep}.", ""]
    T = pd.crosstab(M.stratum, M.cons_name, margins=True)
    L += ["## Consensus label by stratum", "", T.to_markdown(), ""]
    for ds in ("severson", "attia", "hust"):
        g = M[M.dataset == ds]
        a, b = wilson(int((g.consensus == 1).sum()), len(g))
        L.append(f"- {ds}: n {len(g)}, departures {int((g.consensus == 1).sum())}, Wilson {a:.3f}-{b:.3f}, frame "
                 f"{int(g.drop_duplicates('stratum').frame.sum())}")
    L += ["", "## Rater labels (A x B)", "", pd.crosstab(M.A_label, M.B_label).to_markdown(), "",
          "## Disagreements and low-confidence ratings", "",
          M[(M.A_label != M.B_label) | (M.A_confidence == "low") | (M.B_confidence == "low")][
              ["stratum", "A_label", "A_confidence", "A_cause", "B_label", "B_confidence", "B_cause", "consensus"]].to_markdown()]
    open(os.path.join(ROOT, "results/ADJUDICATION_STL_R1.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
