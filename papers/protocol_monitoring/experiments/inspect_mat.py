"""Print the structure of one Severson batch .mat (MATLAB v7.3 / HDF5) and the
signal statistics of a few cycles, so the event abstraction is built on what the
files contain rather than on what the paper says.

usage: .venv/bin/python experiments/inspect_mat.py data/raw/<batch>.mat [cell] [cycles...]
"""
import sys
import h5py
import numpy as np


def text(f, ref):
    a = np.asarray(f[ref]).ravel()
    if a.dtype.kind in "ui" and a.size and a.max() < 0x110000 and a.dtype.itemsize <= 2:
        return "".join(chr(c) for c in a)
    return f"<{a.dtype} {a.size} values: {a[:4]}>"


def main(path, cell=0, cycles=(1, 2, 100)):
    f = h5py.File(path, "r")
    b = f["batch"]
    print("batch fields:", list(b.keys()))
    n = b["summary"].shape[0]
    print("cells:", n)
    print("cell", cell, "policy:", text(f, b["policy_readable"][cell, 0]),
          "barcode:", text(f, b["barcode"][cell, 0]))
    print("cycle_life:", np.asarray(f[b["cycle_life"][cell, 0]]).ravel())

    s = f[b["summary"][cell, 0]]
    print("summary fields:", list(s.keys()))
    for k in s.keys():
        a = np.asarray(s[k]).ravel()
        print(f"  summary.{k}: len {a.size}, first {a[:3]}, last {a[-3:]}")

    c = f[b["cycles"][cell, 0]]
    print("cycles fields:", list(c.keys()), "n cycles:", c["V"].shape)
    for k in cycles:
        print(f"--- cycle index {k}")
        sig = {name: np.asarray(f[c[name][k, 0]]).ravel() for name in ("t", "V", "I", "T", "Qc", "Qd")}
        for name, a in sig.items():
            print(f"  {name}: n {a.size}, min {a.min():.4g}, max {a.max():.4g}")
        t = sig["t"]
        dt = np.diff(t)
        print(f"  dt (t units): median {np.median(dt):.4g}, max {dt.max():.4g}")
        # coarse phase picture: sign of current over time
        I = sig["I"]
        edges = np.flatnonzero(np.diff(np.sign(np.round(I, 2))) != 0)
        print("  current sign changes at t =", np.round(t[edges[:12]], 3), "...")
        # current plateaus during charge (I > 0)
        ch = I > 0.05
        print("  charge current percentiles (5,50,95):", np.round(np.percentile(I[ch], [5, 50, 95]), 3) if ch.any() else "none")
        # rests: |I| small
        rest = np.abs(I) < 0.01
        print("  samples at rest:", int(rest.sum()))


if __name__ == "__main__":
    p = sys.argv[1]
    cell = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    cyc = tuple(int(x) for x in sys.argv[3:]) or (1, 2, 100)
    main(p, cell, cyc)
