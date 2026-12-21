"""External review 7 (2026-11-14), point 1: a wrong step-1 current followed by a legitimate voltage-limited taper.

For every cell of the fault study (observable two-step policy, C1 > 1.05C) and cycles 50, 300 and 600 where they
exist, the unedited cycle is kept when the decision table (categories.categorise, POSTLIMIT and DEADLINE_FIX on)
reports a protective taper whose voltage limit or cut plateau lies in step 2 or later. The step-1 current of that
cycle is then scaled by 0.92 and by 1.08 (fault_injection F1a, F1b), and the edited cycle is categorised again.
The earlier deviation must survive: expected category deviation with cause "level outside band".
Output: results/v4_combined_test.json, results/V4_COMBINED_TEST.md
usage: DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/v4_combined_test.py
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import categories as C
import declared_protocol as D
import fault_injection as FI

CYCLES = (50, 300, 600)


def run(n, tr, C1, Q1, C2):
    dsp = D.declared(C1, Q1, C2)
    m = C.CatMonitor(n)
    for x in zip(*tr):
        m.update(*map(float, x))
    if m.signals is None:
        m._finish(60.0 * float(tr[0][-1]))
    lines = D.head_lines(dsp) + m.out
    ref, _ = D.protocol_automaton(lines)
    cat, _ = C.categorise(lines, ref, dsp, {n: m.cuts} if m.cuts else {})
    vsteps = [e[1] for e in m.out if e[0] == "vlim"] + [c["k"] for c in m.cuts]
    return cat.get(n), vsteps


def main():
    assert D.DEADLINE_FIX and C.POSTLIMIT, "run with DEADLINE_FIX=1 POSTLIMIT=1"
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows = []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not D.observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], list(z["cycle_no"])
        for n in CYCLES:
            if n not in nos:
                continue
            j = nos.index(n)
            raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
            raw = [x[FI.charge_window(*raw)] for x in raw]
            cat, vsteps = run(n, raw, r.C1, r.Q1, r.C2)
            if not cat or cat[0] != "taper" or not vsteps or min(vsteps) < 2:
                continue
            for f in ("F1a", "F1b"):
                try:
                    ed, _ = FI.inject(f, r.C1, r.Q1, r.C2, *raw)
                except IndexError:
                    continue
                cat2, _ = run(n, ed, r.C1, r.Q1, r.C2)
                rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "cycle": n, "fault": f,
                             "base": cat[1], "category": cat2[0] if cat2 else None, "cause": cat2[1] if cat2 else None})
        print(r.batch, r.cell, flush=True)
    R = pd.DataFrame(rows)
    R["deviation_kept"] = R.category == "deviation"
    t = R.groupby(["fault", "cycle"]).agg(n=("cell", "size"), kept=("deviation_kept", "mean")).round(3)
    causes = collections.Counter(zip(R.category, R.cause))
    L = ["# Combined test: step-1 level fault in a cycle whose later step tapers (experiments/v4_combined_test.py)", "",
         f"{len(R)} runs on {R[['batch', 'cell', 'cycle']].drop_duplicates().shape[0]} taper cycles", "",
         t.to_markdown(), "", f"categories of the edited cycles: {dict(causes)}"]
    json.dump({"table": t.reset_index().to_dict("records"), "rows": rows},
              open(os.path.join(ROOT, "results/v4_combined_test.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "results/V4_COMBINED_TEST.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
