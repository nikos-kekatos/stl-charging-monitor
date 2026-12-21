"""Re-score the STL side of the two-rater adjudication under v6 (RAMP_RAW=1) (2026-11-16).
The 199 charges of ../paper_iet_cps_fastcharge/results/adjudication/KEY_ptrig.csv; consensus from
adjudication_merged.csv (1 departure, 2 protective, other codes as given in cons_name). The adv verdict is recomputed
with RAMP_RAW=0 (v5 = the verdict in the key, checked) and RAMP_RAW=1 (v6).
Output: results/ADJUDICATION_STL_rampraw.md, results/adjudication_stl_rampraw.csv
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_stl_rampraw.py
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
ADJ = os.path.join(M.IET, "results/adjudication")


def main():
    K = pd.read_csv(os.path.join(ADJ, "KEY_ptrig.csv"))
    C = pd.read_csv(os.path.join(ADJ, "adjudication_merged.csv"))[["ID", "consensus", "cons_name"]]
    K = K.merge(C, on="ID", how="left")
    pol = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv")).set_index(["batch", "cell"])
    M.VARIANT = "adv"
    out = []
    for (b, c), g in K.groupby(["batch", "cell"]):
        p = pol.loc[(b, c)]
        want = dict(zip(g.cycle, g.ID))
        for n, (t, V, I, T) in M.cell_cycles(b, c):
            if n not in want:
                continue
            raw = M.charge_raw(t, V, I)
            rec = {"ID": want[n]}
            for flag in (False, True):
                M.RAMP_RAW = flag
                res = M.verdict(M.grid(*raw), p.C1, p.Q1, p.C2)
                k = "v6" if flag else "v5"
                rec[f"{k}_verdict"], rec[f"{k}_clause"] = res["verdict"], res["first"][0] if res["first"] else None
            out.append(rec)
    M.RAMP_RAW = True
    R = K.merge(pd.DataFrame(out), on="ID")
    R.to_csv(os.path.join(ROOT, "results/adjudication_stl_rampraw.csv"), index=False)
    chk = int((R.v5_verdict != R.adv_verdict).sum())
    R["cons"] = R.cons_name.fillna("no consensus")
    L = ["# Adjudication, STL side re-scored under v6 (RAMP_RAW=1) (experiments/adjudication_stl_rampraw.py)", "",
         f"{len(R)} charges of KEY_ptrig.csv. v5 (RAMP_RAW=0) reproduces the adv verdict of the key on "
         f"{len(R) - chk} of {len(R)} charges.", "",
         "## v5 adv verdict vs consensus", "", pd.crosstab(R.v5_verdict, R.cons, margins=True).to_markdown(), "",
         "## v6 adv verdict vs consensus", "", pd.crosstab(R.v6_verdict, R.cons, margins=True).to_markdown(), "",
         "## v5 -> v6 transitions by consensus", "",
         R[R.v5_verdict != R.v6_verdict].groupby(["cons", "v5_verdict", "v6_verdict"]).size().to_frame("charges").to_markdown()
         if (R.v5_verdict != R.v6_verdict).any() else "none", "",
         "## Changed charges", "",
         R[R.v5_verdict != R.v6_verdict][["ID", "batch", "cell", "policy", "cycle", "cons", "v5_verdict", "v5_clause",
                                          "v6_verdict", "v6_clause"]].to_markdown(index=False)]
    open(os.path.join(ROOT, "results/ADJUDICATION_STL_rampraw.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
