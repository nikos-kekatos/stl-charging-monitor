"""HUST summary (2026-11-16): category shares by cycle band for Q_SRC=int and qc, from the per-cell caches of
experiments/attia_monitor.py (ATTIA_NAME=HUST; experiments/hust_env.sh), and the charges with a deviation.

Per band: charges, voltage-limited (vlim), deviation, insufficient evidence, protective taper (category "taper":
a voltage-limited fast step and no verdict) and clean (no category), in per cent of charges; and the same split
for the charges whose 5C step ends at the limit before the declared switch.
Output: results/HUST_SUMMARY.md
usage: .venv/bin/python experiments/hust_summary.py
"""
import collections
import glob
import os
import pickle

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BANDS = [(1, 100), (101, 500), (501, 1000), (1001, 1500), (1501, 2000), (2001, 10 ** 6)]


def latest(tag):
    """Newest cache file per cell (the cache key changes with code and flags; take the last written)."""
    by = {}
    for f in glob.glob(os.path.join(ROOT, f"experiments/out/hust_categories{tag}", "cell*.pkl")):
        c = os.path.basename(f).split("_")[0]
        if c not in by or os.path.getmtime(f) > os.path.getmtime(by[c]):
            by[c] = f
    return [pickle.load(open(f, "rb")) for f in by.values()]


def main():
    L = ["# HUST summary (experiments/hust_summary.py)", "",
         "Share of charges (%) by category. taper = voltage-limited fast step with no verdict (protective); "
         "clean = no category. Caches: experiments/out/hust_categories{,_qc}/.", ""]
    for tag, name in (("", "int (integrated current)"), ("_qc", "qc (cycler counter)")):
        out = latest(tag)
        rows, devs = [], []
        for lo, hi in BANDS:
            cnt, n = collections.Counter(), 0
            for x in out:
                for c in x["cycles"]:
                    if lo <= c <= hi and c >= 1:
                        n += 1
                        v = x["cat"].get(c)
                        cnt[v[0] if v else "clean"] += 1
                        cnt["vlim"] += bool(v and v[2])
            if n:
                rows.append({"cycles": f"{lo}-{hi if hi < 10 ** 6 else 'end'}", "charges": n,
                             **{k: round(100 * cnt[k] / n, 2) for k in ("vlim", "deviation", "insufficient", "taper", "clean")}})
        tot = collections.Counter()
        for x in out:
            for c in x["cycles"]:
                if c >= 1:
                    v = x["cat"].get(c)
                    tot["charges"] += 1
                    tot[v[0] if v else "clean"] += 1
                    tot["vlim"] += bool(v and v[2])
                    if v and v[0] == "deviation":
                        devs.append({"cell": x["cell"], "cycle": c, "cause": v[1]})
        L += [f"## {name}: {len(out)} cells, {tot['charges']} charges; deviation {tot['deviation']}, insufficient "
              f"{tot['insufficient']}, taper {tot['taper']}, voltage-limited {tot['vlim']}", "",
              pd.DataFrame(rows).to_markdown(index=False), "", "Charges with a deviation:", "",
              pd.DataFrame(devs).to_markdown(index=False) if devs else "(none)", ""]
    open(os.path.join(ROOT, "results/HUST_SUMMARY.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
