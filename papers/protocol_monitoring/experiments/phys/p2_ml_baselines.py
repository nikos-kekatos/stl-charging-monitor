"""Experiment P2 (2026-10-29, exploratory): learned anomaly detectors as baselines for the protocol monitor.

Each charge becomes a fixed-length vector over the charge throughput q (0 to 80 % in 1 % steps): the current
I(q) and voltage V(q), the residual current I(q) - I_decl(q) against the declared protocol (so the detectors see
the same declaration as the monitor), the temperature T(q) every 5 %, and the largest sampling interval.
Detectors, trained only on unedited charges: isolation forest, local outlier factor (novelty mode) and an
autoencoder (MLP 64-16-64, reconstruction error). Thresholds: the 99th percentile of the scores on the training
charges (1 % false alarms on training data). Detection and false alarms are counted on held-out data, and the
area under the ROC curve (fault vs unedited, threshold-free) is reported for each fault.

  A  recorded data: train on cycles 2-100 except 50 of the cells of the other policies (leave-one-policy-out,
     10 folds by policy); test on the 11 edited-sample faults of fault_injection.py on cycle 50 (PHYS=0 and 1)
     and on the unedited cycle 50 (false alarms).
  B  simulated data (P1 traces): train on the nominal charges of the other policies (leave-one-policy-out,
     10 folds); test on the seven command-level faults and the nominal charges of the held-out policies.
Output: results/ml_baselines.json, results/ML_BASELINES.md.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import roc_auc_score
from sklearn.neighbors import LocalOutlierFactor
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, ".."))
QG = np.arange(0.0, 80.01, 1.0)
TG = np.arange(0.0, 80.01, 5.0)
FOLDS = 10


def featurize(t, V, I, T, C1, Q1, C2):
    ts = 60.0 * np.asarray(t, float)
    I = np.asarray(I, float)
    on = np.flatnonzero(I > 0.05)
    if on.size == 0:
        return None
    neg = np.flatnonzero(I[on[0]:] < -0.05)
    e = on[0] + (neg[0] if neg.size else len(I) - on[0])
    ts, V, I, T = ts[:e], np.asarray(V, float)[:e], I[:e], np.asarray(T, float)[:e]
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
    if q[-1] < 80.0:
        return None
    qu, iu = np.unique(q, return_index=True)
    Iq = np.interp(QG, qu, I[iu]); Vq = np.interp(QG, qu, V[iu]); Tq = np.interp(TG, qu, T[iu]) - T[iu][0]
    decl = np.where(QG < Q1, C1, C2)
    dt = np.diff(ts)
    return np.concatenate([Iq, Vq, Iq - decl, Tq, [dt.max() if dt.size else 0.0]])


def detectors(Xtr):
    sc = StandardScaler().fit(Xtr)
    Z = sc.transform(Xtr)
    Z = np.nan_to_num(Z)
    iso = IsolationForest(n_estimators=300, random_state=0).fit(Z)
    lof = LocalOutlierFactor(n_neighbors=20, novelty=True).fit(Z)
    sub = Z if len(Z) <= 4000 else Z[np.random.default_rng(0).choice(len(Z), 4000, replace=False)]
    ae = MLPRegressor(hidden_layer_sizes=(64, 16, 64), max_iter=400, random_state=0, early_stopping=True).fit(sub, sub)
    score = {"IFOREST": lambda X: -iso.score_samples(X), "LOF": lambda X: -lof.score_samples(X),
             "AUTOENC": lambda X: ((ae.predict(X) - X) ** 2).mean(axis=1)}
    thr = {k: np.percentile(f(Z), 99) for k, f in score.items()}
    return lambda X: {k: f(np.nan_to_num(sc.transform(X))) for k, f in score.items()}, thr


def folds_by_policy(pols):
    u = sorted(set(pols))
    rng = np.random.default_rng(0); rng.shuffle(u)
    return {p: i % FOLDS for i, p in enumerate(u)}


def evaluate(train, test, tag):
    """train: list of (policy, x); test: list of (policy, label, x) with label 'unedited' or a fault."""
    fold = folds_by_policy([p for p, _ in train] + [p for p, _, _ in test])
    rows = []
    for k in range(FOLDS):
        Xtr = np.array([x for p, x in train if fold[p] != k])
        te = [(p, lab, x) for p, lab, x in test if fold[p] == k]
        if not te:
            continue
        score, thr = detectors(Xtr)
        S = score(np.array([x for _, _, x in te]))
        for i, (p, lab, _) in enumerate(te):
            rows.append({"policy": p, "label": lab, **{f"{m}_score": float(S[m][i]) for m in S},
                         **{m: bool(S[m][i] > thr[m]) for m in S}})
        print(tag, "fold", k, len(Xtr), len(te), flush=True)
    R = pd.DataFrame(rows)
    res = {}
    U = R[R.label == "unedited"]
    res["false_alarm"] = {m: float(U[m].mean()) for m in ("IFOREST", "LOF", "AUTOENC")}
    det = {}
    for f in sorted(set(R.label) - {"unedited"}):
        Fd = R[R.label == f]
        det[f] = {"n": int(len(Fd))}
        for m in ("IFOREST", "LOF", "AUTOENC"):
            y = np.r_[np.ones(len(Fd)), np.zeros(len(U))]
            s = np.r_[Fd[f"{m}_score"], U[f"{m}_score"]]
            det[f][m] = round(float(Fd[m].mean()), 3)
            det[f][m + "_auc"] = round(float(roc_auc_score(y, s)), 3)
            # oracle operating point: threshold set on the held-out unedited scores so that false alarms equal
            # the protocol monitor's 2 of 105 (1.9 %); this favours the detectors
            thr_o = np.quantile(U[f"{m}_score"], 1 - 0.019)
            det[f][m + "_at_fa2"] = round(float((Fd[f"{m}_score"] > thr_o).mean()), 3)
    res["detection"] = det
    res["n_train"] = len(train); res["n_test"] = len(test)
    return res, rows


def part_a():
    import fault_injection as FI
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    FI.SPECS = {(x["batch"], x["cell"]): x for x in json.load(open(os.path.join(ROOT, "data/processed/ecm/specs_C.json")))}
    from declared_protocol import observable
    train, tests = [], {"PHYS0": [], "PHYS1": []}
    for r in d.itertuples():
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], list(z["cycle_no"])
        for c in range(2, 101):
            if c == 50 or c not in nos:
                continue
            j = nos.index(c)
            x = featurize(*[z[k][o[j]:o[j + 1]] for k in "tVIT"], r.C1, r.Q1, r.C2)
            if x is not None:
                train.append((r.policy, x))
        if abs(r.C1 - r.C2) < 1e-9 or not observable(r.C1, r.C2) or r.C1 <= 1.05 or 50 not in nos:
            continue
        j = nos.index(50)
        raw = [z[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        raw = [x[FI.charge_window(*raw)] for x in raw]
        x0 = featurize(*raw, r.C1, r.Q1, r.C2)
        if x0 is None:
            continue
        for tag, phys in (("PHYS0", False), ("PHYS1", True)):
            FI.PHYS = phys
            tests[tag].append((r.policy, "unedited", x0))
            for f in FI.FAULTS:
                try:
                    ed, _ = FI.inject(f, r.C1, r.Q1, r.C2, *raw, spec=FI.SPECS.get((r.batch, int(r.cell))))
                except IndexError:
                    continue
                x = featurize(*ed, r.C1, r.Q1, r.C2)
                if x is not None:
                    tests[tag].append((r.policy, f, x))
        print("A", r.batch, r.cell, flush=True)
    return {tag: evaluate(train, te, "A-" + tag)[0] for tag, te in tests.items()}


def part_b():
    z = np.load(os.path.join(HERE, "out", "traces.npz"))
    P = json.load(open(os.path.join(ROOT, "results/phys_faults.json")))
    decl = {r["policy"]: (r["C1"], r["Q1"], r["C2"]) for r in P["runs_detail"]}
    keys = sorted({k.rsplit("|", 1)[0] for k in z.files})
    train, test = [], []
    for key in keys:
        pol, var, lab = key.split("|")
        x = featurize(*[z[f"{key}|{c}"] for c in "tVIT"], *decl[pol])
        if x is None:
            continue
        if lab == "nominal":
            train.append((pol, x)); test.append((pol, "unedited", x))
        else:
            test.append((pol, lab, x))
    return evaluate(train, test, "B")[0]


def main():
    path = os.path.join(ROOT, "results/ml_baselines.json")
    out = json.load(open(path)) if os.path.exists(path) else {}
    if "--b-only" not in sys.argv:
        out["A_recorded"] = part_a()
    if "--a-only" not in sys.argv:
        out["B_simulated"] = part_b()
    json.dump(out, open(path, "w"), indent=1)
    L = ["# P2: learned anomaly detectors (experiments/phys/p2_ml_baselines.py)", ""]
    for part, v in out.items():
        for tag, r in (v.items() if part == "A_recorded" else [("", v)]):
            L += [f"## {part} {tag}", f"n_train {r['n_train']}, n_test {r['n_test']}",
                  f"False alarms on unedited charges: {r['false_alarm']}", "",
                  pd.DataFrame(r["detection"]).T.to_markdown(), ""]
    open(os.path.join(ROOT, "results/ML_BASELINES.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
