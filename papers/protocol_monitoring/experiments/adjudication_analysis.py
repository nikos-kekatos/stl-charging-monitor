"""Adjudication analysis (2026-11-16; protocol reviews/ADJUDICATION_PROTOCOL.md, step 5).

Raters: two independent LLM raters, blind to the key (rater A = Claude Opus subagents, rater B = Claude Sonnet
subagents, three batches each, same written instructions results/adjudication/rater_kit/RATER_INSTRUCTIONS.md).
Consensus: agreements stand; each disagreement goes to a third LLM adjudicator that sees both ratings and the trace
(results/adjudication/consensus.csv); unresolved charges are "cannot tell" (4).
Labels: 0 no difference, 1 departure, 2 protective, 3 data, 4 cannot tell.

Output: results/ADJUDICATION.md, results/adjudication/adjudication.json
usage: .venv/bin/python experiments/adjudication_analysis.py [--key PATH] [--tag _ptrig]   (default: results/adjudication/KEY_do_not_open_before_rating.csv)
"""
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
A = os.path.join(ROOT, "results/adjudication")
LAB = {0: "no difference", 1: "departure", 2: "protective", 3: "data", 4: "cannot tell"}
FRAME = {"AUT-A": 1682, "AUT-B": 11165, "STL-C": 1036, "STL-D": 1312, "STL-E": 2157, "STL-F": 2158}


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def kappa(a, b, cats=range(5)):
    a, b = np.asarray(a), np.asarray(b)
    n = len(a)
    if n == 0:
        return np.nan
    po = (a == b).mean()
    pe = sum((a == c).mean() * (b == c).mean() for c in cats)
    return np.nan if pe == 1 else (po - pe) / (1 - pe)


def ratings(r):
    fs = sorted(glob.glob(os.path.join(A, f"ratings_{r}_b*.csv")))
    d = pd.concat([pd.read_csv(f, dtype={"ID": str}) for f in fs], ignore_index=True)
    d["label"] = d.label.astype(int)
    assert not d.ID.duplicated().any(), f"duplicate IDs for rater {r}"
    return d.set_index("ID")


def main():
    key = sys.argv[sys.argv.index("--key") + 1] if "--key" in sys.argv else os.path.join(A, "KEY_do_not_open_before_rating.csv")
    K = pd.read_csv(key, dtype={"ID": str}).set_index("ID")
    RA, RB = ratings("A"), ratings("B")
    ids = K.index
    missing = {r: sorted(set(ids) - set(R.index)) for r, R in (("A", RA), ("B", RB))}
    assert not any(missing.values()), missing
    D = K.join(RA[["label", "confidence", "cause"]].add_prefix("A_")).join(RB[["label", "confidence", "cause"]].add_prefix("B_"))
    C = pd.read_csv(os.path.join(A, "consensus.csv"), dtype={"ID": str}).set_index("ID") if os.path.exists(os.path.join(A, "consensus.csv")) else None
    D["consensus"] = np.where(D.A_label == D.B_label, D.A_label, -1)
    if C is not None:
        for i, row in C.iterrows():
            if D.at[i, "consensus"] == -1:
                D.at[i, "consensus"] = int(row.label)
    unresolved = int((D.consensus == -1).sum())
    D.loc[D.consensus == -1, "consensus"] = 4
    D["cons_name"] = D.consensus.map(LAB)
    L = ["# Adjudication of charges after cycle 100 (experiments/adjudication_analysis.py)", "",
         "Raters: two independent LLM raters blind to the key (A: Claude Opus, B: Claude Sonnet; same written "
         "instructions); disagreements settled by a third LLM adjudicator. Not a human adjudication.", "",
         f"Charges: {len(D)}; agreement {int((D.A_label == D.B_label).sum())} of {len(D)} "
         f"({(D.A_label == D.B_label).mean():.3f}); Cohen's kappa (5 labels) {kappa(D.A_label, D.B_label):.3f}; "
         f"kappa on departure vs not {kappa((D.A_label == 1).astype(int), (D.B_label == 1).astype(int), (0, 1)):.3f}; "
         f"disagreements sent to the adjudicator {int((D.A_label != D.B_label).sum())}, unresolved {unresolved}.", ""]
    out = {"n": len(D), "agree": int((D.A_label == D.B_label).sum()), "kappa": kappa(D.A_label, D.B_label),
           "kappa_departure": kappa((D.A_label == 1).astype(int), (D.B_label == 1).astype(int), (0, 1)), "strata": {}}
    L += ["| stratum | frame | n | kappa | " + " | ".join(LAB.values()) + " | departure 95 % CI |", "|" + "---|" * 10]
    rows = []
    for s in FRAME:
        g = D[D.strata.str.split(";").apply(lambda x: s in x)]
        cnt = {k: int((g.consensus == k).sum()) for k in LAB}
        lo, hi = wilson(cnt[1], len(g))
        L.append(f"| {s} | {FRAME[s]:,} | {len(g)} | {kappa(g.A_label, g.B_label):.2f} | "
                 + " | ".join(f"{cnt[k]}" for k in LAB) + f" | {lo:.2f}-{hi:.2f} |")
        out["strata"][s] = {"n": len(g), "kappa": kappa(g.A_label, g.B_label), "counts": cnt, "dep_ci": [lo, hi]}
        rows.append((s, g))
    # frame-weighted share of real departures among the automaton's post-100 findings (AUT-A + AUT-B)
    w = {s: FRAME[s] for s in ("AUT-A", "AUT-B")}
    est = sum(w[s] * out["strata"][s]["counts"][1] / out["strata"][s]["n"] for s in w) / sum(w.values())
    out["aut_weighted_departure"] = est
    L += ["", f"Frame-weighted share of departures among the automaton's findings after cycle 100 (AUT-A deviation "
          f"1,682 and AUT-B insufficient 11,165): {est:.3f}", ""]
    # monitor verdict vs consensus
    L += ["## Monitor verdict vs consensus label (all 199 charges)", ""]
    L += ["Automaton category:", "", pd.crosstab(D.comp_cat, D.cons_name, margins=True).to_markdown(), "",
          "STL adv verdict:", "", pd.crosstab(D.adv_verdict, D.cons_name, margins=True).to_markdown(), ""]
    for s, g in rows:
        L += [f"### {s}", "", pd.crosstab(g.comp_cat + " / " + g.adv_verdict, g.cons_name).to_markdown(), ""]
    L += ["## Disagreements (A vs B)", "", D[D.A_label != D.B_label][["strata", "A_label", "B_label", "consensus",
                                                                      "A_cause", "B_cause"]].to_markdown(), ""]
    tag = sys.argv[sys.argv.index("--tag") + 1] if "--tag" in sys.argv else ""
    open(os.path.join(ROOT, f"results/ADJUDICATION{tag}.md"), "w").write("\n".join(L) + "\n")
    D.to_csv(os.path.join(A, f"adjudication_merged{tag}.csv"))
    json.dump(out, open(os.path.join(A, f"adjudication{tag}.json"), "w"), indent=1, default=float)
    print("\n".join(L))


if __name__ == "__main__":
    main()
