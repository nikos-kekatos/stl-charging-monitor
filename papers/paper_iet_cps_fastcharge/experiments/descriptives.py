"""Descriptive numbers quoted in main.tex that are not produced elsewhere -> results/descriptives.json.
usage: .venv/bin/python experiments/descriptives.py"""
import json, os, collections
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
s = pd.read_csv(os.path.join(ROOT, "data/processed/rv_signals.csv")); s = s[s.gaps == 0]
d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
rows = []
for (b, c), g in s.groupby(["batch", "cell"]):
    g = g.set_index("cycle")
    rows.append((b, g.cv_s.loc[96:100].median() - g.cv_s.loc[2:5].median()))
cv = pd.DataFrame(rows, columns=["batch", "dcv"])
size = d.groupby("policy").size()
# step-level changes in the conformance logs: count, and how many are drifts of <= 0.05C
ch = small = 0
for f in os.listdir(os.path.join(ROOT, "experiments/out/conformance_logs_c1-100")):
    last = {}
    for line in open(os.path.join(ROOT, "experiments/out/conformance_logs_c1-100", f)):
        x = line.strip().split(",")
        if x[0] == "steplevel":
            k, v = x[1], int(x[2])
            if k in last and last[k] != v:
                ch += 1; small += abs(last[k] - v) <= 5
            last[k] = v
out = {"cv_longer_at_100_cells": int((cv.dcv > 0).sum()), "cells": int(len(cv)),
       "cv_change_median_s_by_batch": cv.groupby("batch").dcv.median().round(1).to_dict(),
       "cells_in_replicated_policies": int((d.policy.map(size) >= 2).sum()),
       "replicated_policies": int((size >= 2).sum()),
       "steplevel_changes": ch, "steplevel_changes_le_005C": small}
json.dump(out, open(os.path.join(ROOT, "results/descriptives.json"), "w"), indent=1)
print(json.dumps(out, indent=1))
