"""S2b automaton crediting check (readability review 2026-11-17, item S9). No new simulation.

Reads results/s2b_runs.csv.gz (written by s2b_sim_faults.py) and recomputes the automaton column of Table tab:s2b under
two crediting rules, on the policies whose nominal (fault-free) charge has no automaton obligation (uniform crediting):
  any   a run is detected when it has any obligation absent from the nominal charge (the rule of Table tab:s2b)
  conc  as 'any', but obligations 'startInconclusive' do not count (the rule of Table tab:s2a, proto_conclusive)
Also lists the new obligations behind the U3 detections.
Output: results/S2B_AUT_CREDITING.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2b_aut_crediting.py
"""
import ast
import collections
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "U1", "U2", "U3", "U4", "U6"]


def keys(s):
    return set(map(tuple, ast.literal_eval(s) if isinstance(s, str) else s))


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s2b_runs.csv.gz"))
    if "error" in R:
        R = R[R.error.isna()]
    rows, u3 = [], {}
    for rg in ("cal", "aged"):
        g = R[R.regime == rg]
        N = g[g.fault == "N"]
        nom = {p: keys(k) for p, k in zip(N.policy, N.proto_keys)}
        clean = {p for p, k in nom.items() if not k}
        for f in FAULTS:
            u = g[(g.fault == f) & g.onset.notna() & g.policy.isin(clean)]
            a = c = 0
            cnt = collections.Counter()
            for x in u.itertuples():
                new = keys(x.proto_keys) - nom[x.policy]
                a += bool(new)
                c += any(o != "startInconclusive" for o, _ in new)
                cnt.update(new)
            rows.append({"regime": rg, "fault": f, "AUT_n": len(u), "any_new": a, "conclusive_new": c,
                         "AUT_any": round(a / len(u), 3), "AUT_conc": round(c / len(u), 3)})
            if f == "U3":
                u3[rg] = cnt.most_common()
    T = pd.DataFrame(rows)
    L = ["# S2b automaton crediting: any new obligation vs conclusive new obligations (experiments/s2b_aut_crediting.py)",
         "", "From results/s2b_runs.csv.gz; policies whose fault-free charge has no automaton obligation.", "",
         T.to_markdown(index=False), "",
         f"Columns AUT_any and AUT_conc identical: {bool((T.AUT_any == T.AUT_conc).all())}", "",
         "New obligations (obligation, step) behind the U3 detections, counted over runs:", ""]
    L += [f"- {rg}: {v}" for rg, v in u3.items()]
    open(os.path.join(ROOT, "results/S2B_AUT_CREDITING.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
