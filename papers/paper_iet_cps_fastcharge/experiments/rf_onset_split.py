"""Fresh red team v4 #3 (T7, 2026-11-15): category split with the observed-onset rule at 1, 2 (default) and 3 samples.
One monitor pass per cell (categories.cell_run), then categories.categorise with ONSET_MIN = 1, 2, 3.
Reports cycles 1-100 (cells/cycles by category and cause) and the whole life (excluding the four 4.36C cells).
Output: results/onset_split.json, results/ONSET_SPLIT.md
usage: DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/rf_onset_split.py [--workers 4]"""
import collections, json, os, pickle, sys
from multiprocessing import Pool
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import categories as C
import declared_protocol as D
NS = (1, 2, 3)
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
CACHE = os.path.join(ROOT, "experiments/out/onset_split_cache.pkl")


def job(r):
    lines, cuts, dsp = C.cell_run(r["batch"], int(r["cell"]), r["C1"], r["Q1"], r["C2"])
    ref, _ = D.protocol_automaton(lines)
    res = {}
    for n in NS:
        C.ONSET_MIN = n
        cat, cycles = C.categorise(lines, ref, dsp, cuts)
        res[n] = {int(c): list(v) for c, v in cat.items()}
    return {**r, "cycles": cycles, "cat": res}


def main():
    assert D.DEADLINE_FIX and C.POSTLIMIT
    w = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    if os.path.exists(CACHE) and "--fresh" not in sys.argv:
        out = pickle.load(open(CACHE, "rb"))
    else:
        d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
        rows = d[["batch", "cell", "policy", "C1", "Q1", "C2"]].to_dict("records")
        out = []
        with Pool(w) as p:
            for k, x in enumerate(p.imap_unordered(job, rows)):
                out.append(x); print(f"{k + 1}/{len(rows)}", flush=True)
        pickle.dump(out, open(CACHE, "wb"))
    L = ["# Observed-onset rule at 1, 2, 3 samples (experiments/rf_onset_split.py; DEADLINE_FIX=1 POSTLIMIT=1)", ""]
    res = {}
    for n in NS:
        cc = collections.defaultdict(lambda: [set(), 0])
        for x in out:
            for c, v in x["cat"][n].items():
                if c <= 100:
                    cc[(v[0], v[1])][0].add((x["batch"], x["cell"])); cc[(v[0], v[1])][1] += 1
        T = pd.DataFrame([{"category": k[0], "cause": k[1], "cells": len(v[0]), "cycles": v[1]} for k, v in sorted(cc.items())])
        tot = collections.Counter(); totn = 0
        for x in out:
            if (x["batch"], x["cell"]) in EXCL: continue
            for c in x["cycles"]:
                if c > 100:
                    totn += 1
                    v = x["cat"][n].get(c)
                    if v: tot[v[0]] += 1
        res[n] = {"cycles_1_100": T.to_dict("records"), "after_100": {"charges": totn, **tot}}
        L += [f"## ONSET_MIN = {n}", "", "Cycles 1-100:", "", T.to_markdown(index=False), "",
              f"After cycle 100 (cells other than the 4.36C cells): {totn} charges; " +
              ", ".join(f"{k} {v} ({100 * v / totn:.2f} %)" for k, v in sorted(tot.items())), ""]
    json.dump(res, open(os.path.join(ROOT, "results/onset_split.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "results/ONSET_SPLIT.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
