"""Steelman round 2 (2026-11-16), internal critique A MAJOR 2: category shares of the Severson dataset (120 cells other than
the four 4.36C cells, cycles after 100) under one-at-a-time changes of the thresholds set by inspection.
Inputs: experiments/out/categories_cache_99999_dl_pl.pkl (paper configuration) and the tagged caches written by
experiments/run_threshold_sweep.sh. Output: results/THRESHOLD_SWEEP.md, results/threshold_sweep.json
usage: .venv/bin/python experiments/threshold_sweep_table.py"""
import json, os, pickle
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
VAR = [("", "paper configuration (DV_TRIG 5 mV, two samples, onset 2, CV at 3.5995 V)"),
       ("_dv3", "step-down window 3 mV"), ("_dv8", "step-down window 8 mV"),
       ("_vl1", "limit event after one sample"), ("_vl3", "limit event after three samples"),
       ("_on1", "observed onset with one sample"), ("_on3", "observed onset with three samples"),
       ("_cv5960", "constant voltage from 3.596 V"), ("_cv5980", "constant voltage from 3.598 V")]


def shares(tag):
    fn = os.path.join(ROOT, f"experiments/out/categories_cache_99999_dl_pl{tag}.pkl")
    if not os.path.exists(fn):
        return None
    S = pickle.load(open(fn, "rb"))
    cats = []
    for x in S:
        if (x["batch"], int(x["cell"])) in EXCL:
            continue
        for n in x["cycles"]:
            if int(n) <= 100:
                continue
            c = x["cat"].get(int(n)) or x["cat"].get(n)
            cats.append(c[0] if c else "none")
    s = pd.Series(cats)
    v = s.value_counts()
    return {"charges": len(s), **{k: int(v.get(k, 0)) for k in ("deviation", "insufficient", "taper", "none")}}


def main():
    rows, base = [], shares("")
    for tag, name in VAR:
        r = shares(tag)
        if r is None:
            rows.append({"variant": name, "status": "not run"}); continue
        rows.append({"variant": name, "charges": r["charges"],
                     **{f"{k} %": round(100 * r[k] / r["charges"], 2) for k in ("deviation", "insufficient", "taper", "none")}})
    T = pd.DataFrame(rows)
    L = ["# Threshold sweep, Severson after cycle 100, 120 cells (experiments/threshold_sweep_table.py)", "",
         "One threshold changed at a time from the paper configuration; outputs of experiments/run_threshold_sweep.sh.", "",
         T.to_markdown(index=False), ""]
    open(os.path.join(ROOT, "results/THRESHOLD_SWEEP.md"), "w").write("\n".join(L) + "\n")
    json.dump(rows, open(os.path.join(ROOT, "results/threshold_sweep.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
