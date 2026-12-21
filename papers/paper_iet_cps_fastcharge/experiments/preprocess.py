"""Step 2 (pre-processing): Severson batch .mat -> one compact .npz per cell + cells.csv.

Per cell the .npz holds the concatenated per-cycle samples (t [min, cycle-relative],
V [V], I [C-rate], T [degC]) with duplicate timestamps removed, and `offsets` so that
cycle j occupies rows offsets[j]:offsets[j+1]. `cycle_no` gives the cycle number of the
row block (summary.cycle numbering is not used; raw cycle index is kept).

Nothing is filtered on outcome. Cells are excluded only for structural reasons, and
every exclusion is written to cells.csv with its reason.

usage: .venv/bin/python experiments/preprocess.py data/raw/<batch>.mat [more.mat ...]
Output root: data/processed by default; set PREPROC_OUT=<dir> to write elsewhere
(e.g. PREPROC_OUT=data/processed_attia for the Attia et al. 2020 batch, 2026-11-16).
"""
import csv
import os
import sys

import h5py
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("PREPROC_OUT") or os.path.join(HERE, "..", "data", "processed")


def _arr(f, ref):
    return np.asarray(f[ref]).ravel()


def _text(f, ref):
    a = _arr(f, ref)
    return "".join(chr(c) for c in a) if a.dtype.kind in "ui" and a.dtype.itemsize <= 2 else ""


def dedupe(t, *sig):
    """Keep the last sample at each repeated timestamp; enforce non-decreasing t."""
    keep = np.ones(t.size, bool)
    keep[:-1] = np.diff(t) > 0
    return (t[keep],) + tuple(s[keep] for s in sig)


def process(path, writer):
    batch = os.path.basename(path)[:10]
    os.makedirs(os.path.join(OUT, batch), exist_ok=True)
    f = h5py.File(path, "r")
    b = f["batch"]
    ncell = b["summary"].shape[0]
    for cell in range(ncell):
        policy = _text(f, b["policy_readable"][cell, 0])
        cl = _arr(f, b["cycle_life"][cell, 0])
        cycle_life = float(cl[0]) if cl.size and np.isfinite(cl[0]) else float("nan")
        c = f[b["cycles"][cell, 0]]
        ncyc = c["V"].shape[0]
        ts, Vs, Is, Ts, offs, nos = [], [], [], [], [0], []
        dropped = 0
        for j in range(ncyc):
            t, V, I, T = (_arr(f, c[n][j, 0]) for n in ("t", "V", "I", "T"))
            if t.size < 10 or not (t.size == V.size == I.size == T.size):
                dropped += 1
                continue
            n0 = t.size
            t, V, I, T = dedupe(t, V, I, T)
            ts.append(t); Vs.append(V); Is.append(I); Ts.append(T)
            offs.append(offs[-1] + t.size); nos.append(j)
        reason = ""
        if not nos:
            reason = "no usable cycles"
        elif not np.isfinite(cycle_life):
            reason = "no cycle_life label"
        out = os.path.join(OUT, batch, f"cell{cell:03d}.npz")
        if nos:
            np.savez_compressed(out, t=np.concatenate(ts).astype(np.float32),
                                V=np.concatenate(Vs).astype(np.float32),
                                I=np.concatenate(Is).astype(np.float32),
                                T=np.concatenate(Ts).astype(np.float32),
                                offsets=np.asarray(offs, np.int64),
                                cycle_no=np.asarray(nos, np.int32))
        writer.writerow([batch, cell, policy, cycle_life, ncyc, len(nos), dropped,
                         "excluded" if reason else "ok", reason])
        print(f"{batch} cell {cell:3d} {policy:18s} life {cycle_life:6.0f} cycles {len(nos)}/{ncyc} {reason}", flush=True)


def main(paths):
    os.makedirs(OUT, exist_ok=True)
    idx = os.path.join(OUT, "cells.csv")
    new = not os.path.exists(idx)
    with open(idx, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["batch", "cell", "policy", "cycle_life", "n_cycles_raw",
                        "n_cycles_kept", "n_cycles_dropped", "status", "reason"])
        for p in paths:
            process(p, w)


if __name__ == "__main__":
    main(sys.argv[1:])
