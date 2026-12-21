"""External review 7 (2026-11-14), point 5c: learned detectors trained on other policies, with the late switch in
edited throughput (F2B_EXACT=1) and the threshold set on validation charges instead of the test charges.

Same features, detectors and leave-one-policy-out folds as p2_ml_baselines.py (part A, recorded data, PHYS0 and
PHYS1). In each fold, 20 % of the training policies (seeded) are held out as validation. The detectors are fitted
on the other training policies, and the threshold is the 98th percentile of the validation scores (2 % alarms on
unedited validation charges). Detection and the alarm rate on the unedited test charges (cycle 50) use that threshold.
Output: results/ml_validation_f2bx.json, results/ML_VALIDATION_F2BX.md
usage: F2B_EXACT=1 .venv/bin/python experiments/phys/v4_ml_validation.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
import p2_ml_baselines as P2

M = ("IFOREST", "LOF", "AUTOENC")


def evaluate_val(train, test, tag):
    fold = P2.folds_by_policy([p for p, _ in train] + [p for p, _, _ in test])
    rows = []
    for k in range(P2.FOLDS):
        te = [(p, lab, x) for p, lab, x in test if fold[p] == k]
        if not te:
            continue
        pols = sorted({p for p, _ in train if fold[p] != k})
        rng = np.random.default_rng(k)
        val = set(rng.choice(pols, size=max(1, len(pols) // 5), replace=False))
        Xfit = np.array([x for p, x in train if fold[p] != k and p not in val])
        Xval = np.array([x for p, x in train if p in val])
        score, _ = P2.detectors(Xfit)
        Sv = score(Xval)
        thr = {m: float(np.quantile(Sv[m], 0.98)) for m in M}
        S = score(np.array([x for _, _, x in te]))
        for i, (p, lab, _) in enumerate(te):
            rows.append({"policy": p, "label": lab, **{f"{m}_score": float(S[m][i]) for m in M},
                         **{m: bool(S[m][i] > thr[m]) for m in M}})
        print(tag, "fold", k, len(Xfit), len(Xval), len(te), flush=True)
    R = pd.DataFrame(rows)
    U = R[R.label == "unedited"]
    res = {"alarm_rate_unedited": {m: round(float(U[m].mean()), 3) for m in M}, "detection": {}}
    for f in sorted(set(R.label) - {"unedited"}):
        Fd = R[R.label == f]
        d = {"n": int(len(Fd))}
        for m in M:
            d[m] = round(float(Fd[m].mean()), 3)
            d[m + "_auc"] = round(float(roc_auc_score(np.r_[np.ones(len(Fd)), np.zeros(len(U))],
                                                      np.r_[Fd[f"{m}_score"], U[f"{m}_score"]])), 3)
        res["detection"][f] = d
    res["n_train"], res["n_test"] = len(train), len(test)
    return res, rows


def main():
    assert os.environ.get("F2B_EXACT") == "1", "run with F2B_EXACT=1"
    P2.evaluate = evaluate_val
    out = P2.part_a()
    json.dump(out, open(os.path.join(ROOT, "results/ml_validation_f2bx.json"), "w"), indent=1)
    L = ["# Learned detectors, other policies, validation threshold, F2B_EXACT=1 (experiments/phys/v4_ml_validation.py)", ""]
    for tag, r in out.items():
        L += [f"## {tag}", f"n_train {r['n_train']}, n_test {r['n_test']}",
              f"Alarm rate on unedited test charges (cycle 50): {r['alarm_rate_unedited']}", "",
              pd.DataFrame(r["detection"]).T.to_markdown(), ""]
    open(os.path.join(ROOT, "results/ML_VALIDATION_F2BX.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
