"""Fresh red team v4 #13 (R10, 2026-11-15): E2b scores saved, thresholds matched to low alarm rates.
Copy of e2b_ml_heldout.py (unchanged features/detectors); thresholds at the 98th, 99th, 99.5th and 99.7th percentile of
cycles 40-49, plus per-fault AUC against unedited cycles 50-60. Output: results/e2b_matched_f2bx.json, E2B_MATCHED_f2bx.md,
experiments/out/e2b_rows_f2bx.pkl (scores; resume with --from-cache).

Original docstring: Experiment E2b (2026-11-06): E2 with a held-out threshold and false alarms as the cell ages.

As e2_ml_percell.py (features, detectors, CELL and POLICY training sets), but trained on cycles 2-39, with one
pooled threshold per detector set on the unedited cycles 40-49 (calibration, 2 % false alarms there), and false
alarms counted on the unedited cycles 50-60, 90-100 and 190-200. Faults as in E2 (cycle 50, eleven faults).
Output: results/e2b_ml_heldout.json, results/E2B_ML_HELDOUT.md
usage: .venv/bin/python experiments/phys/e2b_ml_heldout.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
from e2_ml_percell import detectors, charges, METHODS
from p2_ml_baselines import featurize

TRAIN, CAL = range(2, 40), range(40, 50)
WINDOWS = {"50-60": range(50, 61), "90-100": range(90, 101), "190-200": range(190, 201)}


def main():
    import fault_injection as FI
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    hist = {}
    for r in d.itertuples():
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        hist[(r.batch, r.cell)] = charges(z, TRAIN, r.C1, r.Q1, r.C2)
    rows = []
    for r in d.itertuples():
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05:
            continue
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], list(z["cycle_no"])
        if 50 not in nos:
            continue
        j = nos.index(50)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        raw = [x[FI.charge_window(*raw)] for x in raw]
        test = [("cal", c, x) for c, x in charges(z, CAL, r.C1, r.Q1, r.C2).items()]
        for w, cyc in WINDOWS.items():
            test += [(w, c, x) for c, x in charges(z, cyc, r.C1, r.Q1, r.C2).items()]
        for f in FI.FAULTS:
            try:
                ed, _ = FI.inject(f, r.C1, r.Q1, r.C2, *raw)
            except IndexError:
                continue
            x = featurize(*ed, r.C1, r.Q1, r.C2)
            if x is not None:
                test.append((f, 50, x))
        same = [k for k in hist if d[(d.batch == k[0]) & (d.cell == k[1])].policy.iloc[0] == r.policy]
        sets = {"CELL": list(hist[(r.batch, r.cell)].values()), "POLICY": [x for k in same for x in hist[k].values()]}
        for mode, Xtr in sets.items():
            if len(Xtr) < 20:
                continue
            S = detectors(np.array(Xtr))(np.array([x for _, _, x in test]))
            for i, (lab, c, _) in enumerate(test):
                rows.append({"mode": mode, "batch": r.batch, "cell": int(r.cell), "label": lab, "cycle": c,
                             **{m: float(S[m][i]) for m in METHODS}})
        print(r.batch, r.cell, flush=True)
    R = pd.DataFrame(rows)
    R.to_pickle(CACHE)
    report(R)


CACHE = os.path.join(ROOT, "experiments/out/e2b_rows_f2bx.pkl")
QS = (0.98, 0.99, 0.995, 0.997)


def report(R):
    from sklearn.metrics import roc_auc_score
    out, L = {}, ["# E2b with matched thresholds (experiments/phys/rf_e2b_matched.py, F2B_EXACT=1)",
                  "train cycles 2-39; pooled threshold at quantile q of normalised scores on cycles 40-49; n = runs with a feature vector", ""]
    for mode in ("CELL", "POLICY"):
        M = R[R["mode"] == mode]
        out[mode] = {}
        for qq in QS:
            thr = {m: float(np.quantile(M[M.label == "cal"][m], qq)) for m in METHODS}
            fa = {w: {m: round(float((M[M.label == w][m] > thr[m]).mean()), 4) for m in METHODS} | {"n": int((M.label == w).sum())}
                  for w in WINDOWS}
            det = {f: {m: int((M[M.label == f][m] > thr[m]).sum()) for m in METHODS} | {"n": int((M.label == f).sum())}
                   for f in FI_FAULTS if (M.label == f).any()}
            out[mode][str(qq)] = {"false_alarm": fa, "detected_k": det}
            L += [f"## {mode}, threshold quantile {qq} on cycles 40-49", "", "Alarm rate on unedited charges:", "",
                  pd.DataFrame(fa).T.to_markdown(), "", "Detected runs k (of n; F3/F4 n < 105 = no feature vector):", "",
                  pd.DataFrame(det).T.to_markdown(), ""]
        neg = M[M.label == "50-60"]
        auc = {f: {m: round(float(roc_auc_score(np.r_[np.zeros(len(neg)), np.ones((M.label == f).sum())],
                                                  np.r_[neg[m].values, M[M.label == f][m].values])), 3) for m in METHODS}
               for f in FI_FAULTS if (M.label == f).any()}
        out[mode]["auc_vs_unedited_50_60"] = auc
        L += [f"## {mode}: AUC of each fault (cycle 50) against unedited cycles 50-60", "", pd.DataFrame(auc).T.to_markdown(), ""]
    json.dump(out, open(os.path.join(ROOT, "results/e2b_matched_f2bx.json"), "w"), indent=1)
    open(os.path.join(ROOT, "results/E2B_MATCHED_f2bx.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


FI_FAULTS = ["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F5", "F6", "F7", "F8", "F9"]

if __name__ == "__main__":
    report(pd.read_pickle(CACHE)) if "--from-cache" in sys.argv else main()
