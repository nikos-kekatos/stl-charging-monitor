"""HUST (Ma et al. 2022, doi:10.1039/D2EE01676A; data doi:10.17632/nsc7hnsg4s, CC BY 4.0) -> npz (2026-11-16).

Input: data/raw/hust/our_data.zip (data/download_hust.sh), 77 pandas pickles {cell: {"rul", "dq", "data": {cycle:
DataFrame(Status, Cycle number, Current (mA), Voltage (V), Capacity (mAh), Time (s))}}}. The pickles are read
from the zip with a restricted unpickler that resolves only the numpy/pandas globals the files reference (checked
with pickletools); anything else raises. No pickle is executed with the stock loader.

Output (layout of data/processed_attia, read by attia_monitor.py / attia_stl.py through ATTIA_DIR):
  data/processed_hust/hust/cellNNN.npz  t [min, cycle-relative], V [V], I [C-rate = mA / 1100, charge > 0],
      T (NaN: the data have no temperature), Qc [Ah; the cycler's charge counter: Capacity of the charge statuses,
      held at the charge-end value through the discharge], offsets, cycle_no
  data/processed_hust/hust_features.csv  one row per cell: cell, cell_id, policy, CC1..CC4, S1..S3, end_fast,
      cycle_life (= number of cycles; the cells stop at dq of about 880 mAh), switch statistics, exclude, flag
  data/processed_hust/hust_switch_points.csv  per cycle: Q [mAh] and V at the last 5C sample, gap to the next sample
Declared policy: 5C to the switch, then 1C CC to 3.6 V and CV (data page: "identical charge protocol"). The switch
point is read from the data: the median Q at the 5C -> 1C step-down over cycles whose last 5C sample is below
3.59 V (the step-down is then not limit-triggered), pooled over cells, in per cent of 1.1 Ah.

usage: .venv/bin/python experiments/hust_npz.py [--cells 1-2,2-5]
"""
import io
import os
import pickle
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preprocess import dedupe  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ZIP = os.path.join(ROOT, "data/raw/hust/our_data.zip")
OUTR = os.path.join(ROOT, "data/processed_hust")
OUT = os.path.join(OUTR, "hust")
NOM_MAH = 1100.0
OK = {("numpy", "dtype"), ("numpy", "ndarray"), ("builtins", "slice"),
      ("numpy.core.multiarray", "_reconstruct"), ("numpy.core.multiarray", "scalar"),
      ("numpy._core.multiarray", "_reconstruct"), ("numpy._core.multiarray", "scalar"),
      ("pandas.core.frame", "DataFrame"), ("pandas.core.indexes.base", "_new_Index"),
      ("pandas.core.indexes.base", "Index"), ("pandas.core.indexes.range", "RangeIndex"),
      ("pandas.core.internals.managers", "BlockManager")}


class Restricted(pickle.Unpickler):
    def find_class(self, m, n):
        if (m, n) not in OK:
            raise pickle.UnpicklingError(f"blocked global {m}.{n}")
        return super().find_class(m, n)


def key(cid):
    a, b = cid.split("-")
    return int(a), int(b)


def main():
    z = zipfile.ZipFile(ZIP)
    names = sorted((n for n in z.namelist() if n.endswith(".pkl")), key=lambda n: key(os.path.basename(n)[:-4]))
    only = set(sys.argv[sys.argv.index("--cells") + 1].split(",")) if "--cells" in sys.argv else None
    os.makedirs(OUT, exist_ok=True)
    feats, sw = [], []
    for ci, n in enumerate(names):
        cid = os.path.basename(n)[:-4]
        if only and cid not in only:
            continue
        d = Restricted(io.BytesIO(z.read(n))).load()
        assert list(d) == [cid], (cid, list(d))
        D = d[cid]["data"]
        cols = {k: [] for k in ("t", "V", "I", "T", "Qc")}
        offs, nos, ndup = [0], [], 0
        for c in sorted(D):
            x = D[c]
            t = x["Time (s)"].to_numpy(float) / 60.0
            I = x["Current (mA)"].to_numpy(float) / NOM_MAH
            V = x["Voltage (V)"].to_numpy(float)
            chg = ~x.Status.str.contains("discharge").to_numpy()
            cap = x["Capacity (mAh)"].to_numpy(float) / 1000.0
            Qc = np.where(chg, cap, np.nan)
            last = np.nanmax(Qc) if chg.any() else 0.0
            Qc = np.where(chg, Qc, last)
            T = np.full(t.size, np.nan)
            n0 = t.size
            t, V, I, T, Qc = dedupe(t, V, I, T, Qc)
            ndup += n0 - t.size
            for k, a in zip(cols, (t, V, I, T, Qc)):
                cols[k].append(a)
            offs.append(offs[-1] + t.size); nos.append(int(c))
            f = np.nonzero(chg & (x["Current (mA)"].to_numpy(float) > 3000))[0]
            if f.size:
                k = f[-1]
                sw.append({"cell": ci, "cell_id": cid, "cycle": int(c), "Q_mAh": float(x["Capacity (mAh)"].iat[k]),
                           "V_last_fast": float(x["Voltage (V)"].iat[k]),
                           "gap_s": float(x["Time (s)"].iat[k + 1] - x["Time (s)"].iat[k]) if k + 1 < len(x) else np.nan})
        arr = {k: np.concatenate(v).astype(np.float32) for k, v in cols.items()}
        tmp = os.path.join(OUT, f".cell{ci:03d}.tmp.npz")
        np.savez_compressed(tmp, offsets=np.asarray(offs, np.int64), cycle_no=np.asarray(nos, np.int32), **arr)
        os.replace(tmp, os.path.join(OUT, f"cell{ci:03d}.npz"))
        S = pd.DataFrame([r for r in sw if r["cell_id"] == cid])
        lim = S.V_last_fast >= 3.5945
        feats.append({"batch": "hust", "cell": ci, "cell_id": cid, "cycle_life": len(D), "n_cycles": len(D),
                      "dup_dropped": ndup, "sw_Q_med_unlim_mAh": S.Q_mAh[~lim].median(),
                      "sw_Q_min_mAh": S.Q_mAh.min(), "frac_limit_switch": lim.mean(),
                      "first_cycle_limit_switch": int(S.cycle[lim].min()) if lim.any() else None,
                      "gap_s_med": S.gap_s.median(), "dq_last": float(d[cid]["dq"][max(D)])})
        print(cid, len(D), f"{feats[-1]['sw_Q_med_unlim_mAh']:.1f}", f"{feats[-1]['frac_limit_switch']:.3f}", flush=True)
    F = pd.DataFrame(feats)
    S = pd.DataFrame(sw)
    q1 = round(100 * S.Q_mAh[S.V_last_fast < 3.59].median() / NOM_MAH, 1)
    F["policy"] = f"5C({q1:g}%)-1C"
    F["CC1"], F["S1"], F["end_fast"] = 5.0, np.nan, q1
    for k in ("CC2", "CC3", "CC4", "S2", "S3"):
        F[k] = np.nan
    F["exclude"], F["flag"] = False, "no_T"
    if not only:
        F.to_csv(os.path.join(OUTR, "hust_features.csv"), index=False)
        S.to_csv(os.path.join(OUTR, "hust_switch_points.csv"), index=False)
    print(f"declared switch {q1} % of 1.1 Ah; cells {len(F)}; cycles {int(F.cycle_life.sum())}")
    print(F.describe().T.to_string())


if __name__ == "__main__":
    main()
