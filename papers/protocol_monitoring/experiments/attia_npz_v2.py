"""Attia npz v2 (2026-11-16): same layout as preprocess.py output plus a per-sample Qc [Ah], with the
negative-time glitch samples removed. Order per cycle: drop samples whose t is below the running maximum
of t (the glitches), then dedupe() as in preprocess.py. (v1 ran dedupe on the raw order, which also
dropped the normal sample just before each glitch.) v1 files are kept in 2019-01-24_v1/.
Files are written to a temporary name and renamed, so readers never see a partial file.

usage: .venv/bin/python experiments/attia_npz_v2.py
"""
import os
import sys

import h5py
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocess import dedupe  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data/raw/2019-01-24_batchdata_updated_struct_errorcorrect.mat")
OUT = os.path.join(ROOT, "data/processed_attia/2019-01-24")


def main():
    f = h5py.File(RAW, "r"); b = f["batch"]
    tot_glitch = tot_cyc_glitch = tot_v1 = tot_v2 = 0
    for c in range(b["summary"].shape[0]):
        cr = f[b["cycles"][c, 0]]
        v1 = np.load(os.path.join(OUT + "_v1", f"cell{c:03d}.npz"))
        cols = {k: [] for k in ("t", "V", "I", "T", "Qc")}
        offs, nos, g_cell = [0], [], 0
        for j in v1["cycle_no"]:
            t, V, I, T, Q = (np.asarray(f[cr[n][j, 0]]).ravel() for n in ("t", "V", "I", "T", "Qc"))
            keep = t >= np.maximum.accumulate(t)
            g = int((~keep).sum()); g_cell += g; tot_cyc_glitch += g > 0
            t, V, I, T, Q = dedupe(*(x[keep] for x in (t, V, I, T, Q)))
            for k, x in zip(cols, (t, V, I, T, Q)):
                cols[k].append(x)
            offs.append(offs[-1] + t.size); nos.append(j)
        arr = {k: np.concatenate(v).astype(np.float32) for k, v in cols.items()}
        assert np.all(np.diff(arr["t"][: offs[1]]) > 0)
        tmp = os.path.join(OUT, f".cell{c:03d}.tmp.npz")
        np.savez_compressed(tmp, **arr, offsets=np.asarray(offs, np.int64), cycle_no=np.asarray(nos, np.int32))
        os.replace(tmp, os.path.join(OUT, f"cell{c:03d}.npz"))
        n1, n2 = int(v1["offsets"][-1]), offs[-1]
        tot_glitch += g_cell; tot_v1 += n1; tot_v2 += n2
        print(f"cell {c:2d}: glitch samples dropped {g_cell:4d}; samples v1 {n1} v2 {n2} ({n2 - n1:+d})", flush=True)
    print(f"TOTAL glitch samples dropped {tot_glitch} in {tot_cyc_glitch} cycles; samples v1 {tot_v1} v2 {tot_v2} ({tot_v2 - tot_v1:+d})")


if __name__ == "__main__":
    main()
