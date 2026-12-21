"""Severson check: does the throughput integrated from the logged current (as the monitors compute it)
run ahead of the cycler's Qc counter in aged cycles?

q_int = 100 * cumsum(clip(I[1:], 0) * diff(t_s)) / 3600   [% of 1.1 Ah; same as fault_injection.model_v
        and rf_adjudication_sample.plot], over the charge window, on de-duplicated samples (as in the npz).
q_Qc  = 100 * Qc / 1.1 Ah  (cycler counter, raw file).

At the C1->C2 change (first current jump |dI| > 0.3C after t > 0.05 min, last sample before it) and at the
80 % switch (first sample with Qc >= 0.88 Ah), for 12 cohort cells at raw cycles 50, 300, 600 and
cycle_life - 1 (where they exist). Writes results/qint_vs_qc.csv and prints a summary.

usage: .venv/bin/python experiments/qint_vs_qc.py
"""
import csv
import os
import re
import sys

import h5py
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocess import dedupe  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = {b: os.path.join(ROOT, f"data/raw/{b}_batchdata_updated_struct_errorcorrect.mat")
       for b in ("2017-05-12", "2017-06-30", "2018-04-12")}
CELLS = {"2017-05-12": (9, 23, 34, 40), "2017-06-30": (6, 22, 33, 47), "2018-04-12": (0, 3, 6, 22)}
POL = re.compile(r"^([\d.]+)C\((\d+)%\)-([\d.]+)C?")


def charge_window(t, V, I, T):        # copy of experiments/fault_injection.py:charge_window
    on = np.flatnonzero(I > 0.05)
    neg = np.flatnonzero(I[on[0]:] < -0.05)
    e = on[0] + (neg[0] if neg.size else len(I) - on[0])
    return slice(0, e)


def main():
    coh = {(r["batch"], int(r["cell"])): r for r in csv.DictReader(open(os.path.join(ROOT, "data/processed/cohort124.csv")))}
    rows = []
    for batch, cells in CELLS.items():
        f = h5py.File(RAW[batch], "r"); b = f["batch"]
        for c in cells:
            r = coh[(batch, c)]
            C1, Q1, C2 = (float(x) for x in POL.match(r["policy"]).groups())
            L = int(float(r["cycle_life"]))
            cr = f[b["cycles"][c, 0]]
            nrec = cr["t"].shape[0]
            for tag, j in (("50", 50), ("300", 300), ("600", 600), ("L-1", min(L - 1, nrec - 1))):
                if j >= min(L, nrec):
                    continue
                t, V, I, T, Q = (np.asarray(f[cr[n][j, 0]]).ravel() for n in ("t", "V", "I", "T", "Qc"))
                t, V, I, T, Q = dedupe(t, V, I, T, Q)
                w = charge_window(t, V, I, T)
                t, V, I, Q = t[w], V[w], I[w], Q[w]
                ts = 60.0 * t
                q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])
                qc = 100.0 * Q / 1.1
                jump = np.flatnonzero((np.abs(np.diff(I)) > 0.3) & (t[1:] > 0.05)) + 1
                k1 = jump[0] - 1 if jump.size and C1 != C2 else -1
                k8 = np.flatnonzero(Q >= 0.88)
                k8 = k8[0] if k8.size else -1
                row = dict(batch=batch, cell=c, policy=r["policy"], cycle_life=L, tag=tag, cycle=j,
                           Q1_declared=Q1,
                           qc_at_change=round(qc[k1], 2) if k1 >= 0 else "",
                           qint_at_change=round(q[k1], 2) if k1 >= 0 else "",
                           diff_change=round(q[k1] - qc[k1], 2) if k1 >= 0 else "",
                           qint_at_qc80=round(q[k8], 2) if k8 >= 0 else "",
                           diff_80=round(q[k8] - qc[k8], 2) if k8 >= 0 else "",
                           t_backwards=int((np.diff(t) < 0).sum()),
                           clamp_samples=int((V >= 3.599).sum()))
                rows.append(row)
                print(row, flush=True)
    os.makedirs(os.path.join(ROOT, "results"), exist_ok=True)
    with open(os.path.join(ROOT, "results/qint_vs_qc.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)


if __name__ == "__main__":
    main()
