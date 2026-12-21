"""Experiment E2 (red team v3 A-M2, 2026-11-01, exploratory): learned detectors trained on the cell's own history.

Same features as p2_ml_baselines.py (I(q), V(q), I(q) - I_decl(q), T(q), largest sampling interval) and the same
three detectors (isolation forest, local outlier factor in novelty mode, autoencoder), but trained per test cell
instead of leave-one-policy-out:
  CELL    the unedited charges of cycles 2-49 of the same cell (causal: only the cell's past before cycle 50);
  POLICY  the unedited charges of cycles 2-49 of every cell of the same policy (replicates included).
With about 48 training charges and 261 features, the standardisation floors each feature's spread at
0.01 |mean| + 1e-3, LOF uses 10 neighbours and the autoencoder is MLP 32-8-32.
Test set: the 105 cells of fault_injection.py, cycle 50 edited by the eleven faults (recorded voltage, PHYS=0).
False alarms are counted on the unedited cycles 50 to 60 of the same cells (out of sample).
Each cell's scores are divided by its own threshold (99th percentile of its training scores), so that
  default   alarm when the normalised score > 1 (1 % false alarms on training data);
  at_fa2    one pooled threshold set on the normalised scores of the unedited cycles 50-60 so that 2 % of them
            alarm (an oracle that favours the detectors, as in P2).
Output: results/e2_ml_percell.json, results/E2_ML_PERCELL.md
usage: .venv/bin/python experiments/phys/e2_ml_percell.py
"""
import json
import os
import sys
import warnings

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.neural_network import MLPRegressor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
from p2_ml_baselines import featurize

warnings.filterwarnings("ignore", category=ConvergenceWarning)
TRAIN = range(2, 50)
FA_CYCLES = range(50, 61)
METHODS = ("IFOREST", "LOF", "AUTOENC")


def detectors(Xtr):
    mu = Xtr.mean(axis=0)
    sd = np.maximum(Xtr.std(axis=0), 0.01 * np.abs(mu) + 1e-3)
    tr = lambda X: np.nan_to_num((X - mu) / sd)
    Z = tr(Xtr)
    iso = IsolationForest(n_estimators=300, random_state=0).fit(Z)
    lof = LocalOutlierFactor(n_neighbors=min(10, len(Z) - 1), novelty=True).fit(Z)
    ae = MLPRegressor(hidden_layer_sizes=(32, 8, 32), max_iter=2000, random_state=0).fit(Z, Z)
    score = {"IFOREST": lambda X: -iso.score_samples(X), "LOF": lambda X: -lof.score_samples(X),
             "AUTOENC": lambda X: ((ae.predict(X) - X) ** 2).mean(axis=1)}
    thr = {k: np.percentile(f(Z), 99) for k, f in score.items()}
    return lambda X: {k: score[k](tr(X)) / thr[k] for k in score}


def charges(z, cycles, C1, Q1, C2):
    o, nos = z["offsets"], list(z["cycle_no"])
    out = {}
    for c in cycles:
        if c in nos:
            j = nos.index(c)
            x = featurize(*[z[k][o[j]:o[j + 1]] for k in "tVIT"], C1, Q1, C2)
            if x is not None:
                out[c] = x
    return out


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
        test = [("unedited", c, x) for c, x in charges(z, FA_CYCLES, r.C1, r.Q1, r.C2).items()]
        for f in FI.FAULTS:
            try:
                ed, _ = FI.inject(f, r.C1, r.Q1, r.C2, *raw)
            except IndexError:
                continue
            x = featurize(*ed, r.C1, r.Q1, r.C2)
            if x is not None:
                test.append((f, 50, x))
        same = [k for k in hist if d[(d.batch == k[0]) & (d.cell == k[1])].policy.iloc[0] == r.policy]
        sets = {"CELL": list(hist[(r.batch, r.cell)].values()),
                "POLICY": [x for k in same for x in hist[k].values()]}
        for mode, Xtr in sets.items():
            if len(Xtr) < 20:
                continue
            S = detectors(np.array(Xtr))(np.array([x for _, _, x in test]))
            for i, (lab, c, _) in enumerate(test):
                rows.append({"mode": mode, "batch": r.batch, "cell": int(r.cell), "policy": r.policy, "label": lab,
                             "cycle": c, "n_train": len(Xtr), **{m: float(S[m][i]) for m in METHODS}})
        print(r.batch, r.cell, len(sets["CELL"]), len(sets["POLICY"]), flush=True)
    R = pd.DataFrame(rows)
    out, L = {}, ["# E2: learned detectors trained on the cell's own history (experiments/phys/e2_ml_percell.py)", ""]
    for mode in ("CELL", "POLICY"):
        M = R[R["mode"] == mode]
        U = M[M.label == "unedited"]
        U50 = U[U.cycle == 50]
        res = {"cells": int(M.drop_duplicates(["batch", "cell"]).shape[0]), "n_train_median": float(M.n_train.median()),
               "unedited_charges": len(U)}
        res["false_alarm_default"] = {m: round(float((U[m] > 1).mean()), 3) for m in METHODS}
        res["false_alarm_default_cycle50"] = {m: round(float((U50[m] > 1).mean()), 3) for m in METHODS}
        thr = {m: float(np.quantile(U[m], 1 - 0.02)) for m in METHODS}
        det = {}
        for f in [x for x in FI.FAULTS]:
            Fd = M[M.label == f]
            if Fd.empty:
                continue
            det[f] = {"n": int(len(Fd))}
            for m in METHODS:
                y = np.r_[np.ones(len(Fd)), np.zeros(len(U))]
                det[f][m] = round(float((Fd[m] > 1).mean()), 3)
                det[f][m + "_auc"] = round(float(roc_auc_score(y, np.r_[Fd[m], U[m]])), 3)
                det[f][m + "_at_fa2"] = round(float((Fd[m] > thr[m]).mean()), 3)
        res["detection"] = det
        out[mode] = res
        L += [f"## {mode}", f"cells {res['cells']}, training charges per cell (median) {res['n_train_median']:g}, "
              f"unedited test charges (cycles 50-60) {len(U)}",
              f"False alarms at the default threshold: {res['false_alarm_default']} (cycle 50 only: "
              f"{res['false_alarm_default_cycle50']})", "", pd.DataFrame(det).T.to_markdown(), ""]
    json.dump(out, open(os.path.join(ROOT, "results/e2_ml_percell.json"), "w"), indent=1)
    open(os.path.join(ROOT, "results/E2_ML_PERCELL.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
