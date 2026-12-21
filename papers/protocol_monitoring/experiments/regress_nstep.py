"""Regression for the N-step declaration (2026-11-16): the Severson (two-step "C1(Q1%)-C2") outputs must stay
byte-identical after declared_protocol.py, categories.py, fault_injection.py and e1_qstatic.py gained the N-step
declaration (declared_n and friends).

Saved and compared (pickle of plain Python objects, compared with ==):
  * declared(C1, Q1, C2), head_lines() and deadlines() for every policy of severson_features.csv;
  * vlim_step(k, q, C1, Q1, C2) on a grid of k and q for every policy;
  * for 7 cells (one-step 5.4C with a cut plateau, 4.65C(69%)-6C, the unobservable 4.9C(27%)-4.75C,
    1C(4%)-6C, the 4.36C cell 2018-04-12/7, 5.3C(54%)-4C, and a 2017-05-12 two-step cell):
      - the protocol log of cell_log() (cycles 1-100), the automaton verdicts, classify_vlim(), diagnose();
      - categories.cell_run() (cycles up to MAXC, default 1000) and categorise() per cycle;
      - at cycles 50 and 300: run_proto / run_static / run_qstatic / run_bms on the unedited charge and on the
        charges edited by fault_injection.inject for F1-F9 (two-step observable cells), plus run_qstatic on the
        fault-size sweep.
usage: .venv/bin/python experiments/regress_nstep.py --save    (before the edit)
       .venv/bin/python experiments/regress_nstep.py           (after: compare, exit 1 on a difference)
"""
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import categories as C
import declared_protocol as D
import e1_qstatic as Q
import fault_injection as FI

OUT = os.path.join(ROOT, "experiments/out/regress_nstep")
CELLS = [("2017-05-12", 20), ("2017-05-12", 1), ("2017-06-30", 0), ("2017-06-30", 23), ("2017-06-30", 27),
         ("2018-04-12", 1), ("2018-04-12", 7)]
MAXC = int(os.environ.get("MAXC", "1000"))


def charge(b, c, n):
    z = np.load(os.path.join(ROOT, "data/processed", b, f"cell{c:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    if n not in nos:
        return None
    j = nos.index(n)
    raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
    w = FI.charge_window(*raw)
    return [x[w] for x in raw]


def collect():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    res = {"declared": {}, "vlim_step": {}}
    for r in d.drop_duplicates(["C1", "Q1", "C2"]).itertuples():
        key = (r.C1, r.Q1, r.C2)
        dsp = D.declared(*key)
        res["declared"][key] = ({k: dsp[k] for k in ("levels", "starts", "tails", "observable")},
                                D.head_lines(dsp), D.deadlines(dsp))
        res["vlim_step"][key] = [D.vlim_step(k, q, *key) for k in (1, 2, 3) for q in np.arange(0, 90, 0.5)]
    C.MAX_CYCLE = MAXC
    for b, c in CELLS:
        r = d[(d.batch == b) & (d.cell == c)].iloc[0]
        key = (r.C1, r.Q1, r.C2)
        lines = D.cell_log(b, c, *key)
        ref, vl = D.protocol_automaton(lines)
        dsp = D.declared(*key)
        cell = {"log": lines, "ref": ref, "vl": vl, "classify": D.classify_vlim(lines, vl, dsp),
                "diagnose": D.diagnose(lines, ref, dsp)}
        lines2, cuts, dsp2 = C.cell_run(b, c, *key)
        ref2, _ = D.protocol_automaton(lines2)
        cat, cyc = C.categorise(lines2, ref2, dsp2, cuts)
        cell.update({"cat_lines": lines2, "cuts": cuts, "cat": cat, "cat_cycles": cyc,
                     "diagnose_all": D.diagnose(lines2, ref2, dsp2)})
        for n in (50, 300):
            raw = charge(b, c, n)
            if raw is None:
                continue
            fr = {"base": (FI.run_proto(*key, *raw), FI.run_static(r.C1, r.C2, *raw), Q.run_qstatic(*key, *raw),
                           FI.run_bms(r.C1, r.C2, *raw))}
            if abs(r.C1 - r.C2) > 1e-9 and D.observable(r.C1, r.C2) and r.C1 > 1.05:
                for f in FI.FAULTS:
                    try:
                        ed, t0 = FI.inject(f, *key, *raw)
                    except IndexError:
                        fr[f] = "IndexError"
                        continue
                    fr[f] = (t0, FI.run_proto(*key, *ed), FI.run_static(r.C1, r.C2, *ed), Q.run_qstatic(*key, *ed),
                             FI.run_bms(r.C1, r.C2, *ed))
                for f, mags in FI.SWEEP.items():
                    for mg in mags:
                        try:
                            ed, t0 = FI.inject(f, *key, *raw, mag=mg)
                        except IndexError:
                            continue
                        fr[(f, mg)] = (t0, Q.run_qstatic(*key, *ed), FI.run_proto(*key, *ed))
            cell[f"faults_{n}"] = fr
        res[(b, c)] = cell
        print(b, c, "log", len(lines), "cat", len(cat), flush=True)
    return res


def diff(a, b, path=""):
    if type(a) is not type(b):
        return [f"{path}: type {type(a)} vs {type(b)}"]
    if isinstance(a, dict):
        out = [f"{path}: keys differ {set(a) ^ set(b)}"] if list(a) != list(b) else []
        for k in a:
            if k in b:
                out += diff(a[k], b[k], f"{path}/{k}")
        return out
    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return [f"{path}: length {len(a)} vs {len(b)}"]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff(x, y, f"{path}[{i}]")
            if len(out) > 20:
                break
        return out
    if isinstance(a, float) and isinstance(b, float) and np.isnan(a) and np.isnan(b):
        return []
    return [] if a == b else [f"{path}: {a!r} vs {b!r}"]


def equivalence():
    """N-step declarations that merge to the two-step one ([C1, C1, C2, C2] with switches [Q1/2, Q1, (Q1+80)/2])
    give the two-step declaration and the same run_proto / run_qstatic results at cycle 50."""
    import declared_protocol as D
    bad = []
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    for r in d.drop_duplicates(["C1", "Q1", "C2"]).itertuples():
        L, S = [r.C1, r.C1, r.C2, r.C2], [r.Q1 / 2, r.Q1, (r.Q1 + 80) / 2]
        if D.declared_n(L, S) != D.declared(r.C1, r.Q1, r.C2):
            bad.append(("declared", r.policy))
    for b, c in CELLS:
        r = d[(d.batch == b) & (d.cell == c)].iloc[0]
        raw = charge(b, c, 50)
        L, S = [r.C1, r.C1, r.C2, r.C2], [r.Q1 / 2, r.Q1, (r.Q1 + 80) / 2]
        if FI.run_proto_n(L, S, *raw) != FI.run_proto(r.C1, r.Q1, r.C2, *raw):
            bad.append(("run_proto", b, c))
        if Q.run_qstatic_n(L, S, *raw) != Q.run_qstatic(r.C1, r.Q1, r.C2, *raw):
            bad.append(("run_qstatic", b, c))
    return bad


def main():
    os.makedirs(OUT, exist_ok=True)
    base = os.path.join(OUT, f"baseline_maxc{MAXC}.pkl")
    res = collect()
    if "--save" in sys.argv:
        pickle.dump(res, open(base, "wb"))
        print("saved", base)
        return
    ref = pickle.load(open(base, "rb"))
    pickle.dump(res, open(os.path.join(OUT, f"after_maxc{MAXC}.pkl"), "wb"))
    for g in ref:
        if pickle.dumps(ref[g]) != pickle.dumps(res.get(g)):
            print("  pickle bytes differ in group", g, "(values compared below)")
    same_bytes = pickle.dumps(res) == pickle.dumps(ref)
    d = diff(ref, res)
    n_items = sum(len(v) if isinstance(v, dict) else 1 for v in ref.values())
    print(f"regression: {'PASS' if not d else 'FAIL'} ({len(ref)} groups, {n_items} items; pickle bytes identical: {same_bytes})")
    for x in d[:40]:
        print("  ", x)
    eq = equivalence()
    print(f"N-step equivalence ([C1, C1, C2, C2] merges to C1(Q1%)-C2): {'PASS' if not eq else 'FAIL ' + str(eq[:10])}")
    sys.exit(1 if d or eq else 0)


if __name__ == "__main__":
    main()
