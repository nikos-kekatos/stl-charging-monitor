"""Phase 3 pilot (after the freeze, exploratory): knee labels from the full discharge-capacity trajectory.

The knee is the breakpoint of a continuous two-segment linear fit (broken stick, the gamma -> 0 limit of the
Bacon-Watts model used for knee identification) to the summary discharge capacity from cycle 10 to the end of
life, chosen by least squares over every candidate cycle. The label uses the whole trajectory, so it is
retrospective; no online monitor sees it. Also reported: the slope ratio after/before the knee.

Output: data/processed/knee_labels.csv
usage: .venv/bin/python experiments/knee_labels.py
"""
import os

import h5py
import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data", "raw")


def broken_stick(n, Q):
    best = None
    for k in range(5, len(n) - 5):
        x0 = n[k]
        X = np.column_stack([np.ones_like(n), n - x0, np.clip(n - x0, 0, None)])
        coef, res, *_ = np.linalg.lstsq(X, Q, rcond=None)
        sse = float(np.sum((X @ coef - Q) ** 2))
        if best is None or sse < best[0]:
            best = (sse, x0, coef)
    sse, x0, coef = best
    return float(x0), float(coef[1]), float(coef[1] + coef[2]), sse


def main():
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    fs, rows = {}, []
    for r in d.itertuples():
        f = fs.setdefault(r.batch, h5py.File(os.path.join(RAW, f"{r.batch}_batchdata_updated_struct_errorcorrect.mat"), "r"))
        s = f[f["batch"]["summary"][int(r.cell), 0]]
        Q = np.asarray(s["QDischarge"]).ravel()
        n = np.arange(Q.size, dtype=float)            # record index, as everywhere in this paper
        life = int(r.cycle_life)
        m = (n >= 10) & (n <= min(life, Q.size - 1)) & (Q > 0.5) & (Q < 1.2)
        nn, QQ = n[m], Q[m]
        # 9-point running median against single-cycle outliers
        QQ = pd.Series(QQ).rolling(9, center=True, min_periods=1).median().to_numpy()
        knee, s1, s2, sse = broken_stick(nn, QQ)
        rows.append({"batch": r.batch, "cell": int(r.cell), "policy": r.policy, "life": life, "knee": knee,
                     "knee_frac": knee / life, "slope_before": s1, "slope_after": s2, "slope_ratio": s2 / s1 if s1 else np.nan,
                     "n_points": int(m.sum())})
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(ROOT, "data/processed/knee_labels.csv"), index=False)
    print(out[["knee", "knee_frac", "slope_ratio"]].describe().round(3))


if __name__ == "__main__":
    main()
