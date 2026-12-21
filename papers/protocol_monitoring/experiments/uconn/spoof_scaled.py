"""Experiment 4g (2026-11-01, red team v3 Q4): the fleet, persistent and ramp results of 4d/4e with the
conservative synthesis of 4f (R0 scaled by the simulator median R0(0.2 s) / R0(1 s), read from
results/uconn_spoof_followup2.json), so that every spoofing number in the paper uses one synthesis.

Part F: FLEET detection (4d design: every EVERY-th test charge, thresholds of 4d) with the scaled R0.
Part P: persistent attacks and slow ramps of 4e (rolling and gated reference) with the scaled R0.
Inputs are the cached per-charge curves in experiments/uconn/out_spoof/ (the raw CSVs are no longer on disk).
Output: results/uconn_spoof_scaled.json, results/UCONN_SPOOF_SCALED.md
usage: .venv/bin/python experiments/uconn/spoof_scaled.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spoof as S
import spoof_followup as F

ROOT = os.path.join(HERE, "..", "..")
SCALE = json.load(open(os.path.join(ROOT, "results/uconn_spoof_followup2.json")))["R0_scale"]
_load = F.load_uconn


def load_scaled():
    d = _load()
    d["R0"] = SCALE * d["R0"]
    return d


def part_f(d):
    th = json.load(open(os.path.join(ROOT, "results/uconn_spoof.json")))
    fleet = {}
    for (g, n), x in d.groupby(["group", "file"]):
        for c in x.cell.unique():
            o = x[x.cell != c]
            if len(o):
                fleet[(c, n)] = (np.nanmedian(np.stack(o.v.values), axis=0), float(np.median(o.qlim)))
    rows = []
    for c, x in d[~d.calib].groupby("cell"):
        for idx in range(S.N_REF, len(x), S.EVERY):
            r = x.iloc[idx]
            fr = fleet.get((c, r.file))
            if fr is None:
                continue
            for k in S.K:
                va, qa = S.attack(r.v, r.qlim, r.C, r.R0, k)
                fV, fq = S.feats(va, qa, *fr)
                rows.append({"k": k, "fV": fV, "fq": fq})
    f = pd.DataFrame(rows)
    out = {}
    for fa in ("0.01", "0.001"):
        thV, thq = th[fa]["thresholds"]["fleet"]
        out[fa] = (100 * f.assign(a=(f.fV > thV) | (f.fq < -thq)).groupby("k").a.mean()).round(2).to_dict()
    return out, len(f) // len(S.K)


def main():
    F.load_uconn = load_scaled
    d = load_scaled()
    fl, n = part_f(d)
    print("F", fl, n, flush=True)
    b = F.part_b()
    L = [f"# Experiment 4g: fleet, persistent and ramp results with R0 scaled by {SCALE:.3f}", "",
         "experiments/uconn/spoof_scaled.py (cached curves in experiments/uconn/out_spoof/).", "",
         f"## F. FLEET detection, thresholds of 4d, {n} attacked test charges per gain (per cent)", "",
         pd.DataFrame(fl).rename(columns={"0.01": "at 1 % FA", "0.001": "at 0.1 % FA"}).to_markdown(), ""]
    for mode, r in b.items():
        L += [f"## P. {mode} reference", "",
              f"false alarms {r['false_alarm_pct']:.2f} %, longest run {r['longest_false_alarm_run']}", "",
              "Persistent attack (30 charges):", "", pd.DataFrame(r["persistent"]).T.round(1).to_markdown(), "",
              "Slow ramp to k = 1.08:", "", pd.DataFrame(r["ramp"]).T.round(4).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_SPOOF_SCALED.md"), "w").write("\n".join(L) + "\n")
    json.dump({"R0_scale": SCALE, "fleet": fl, "fleet_n": n, "B": b},
              open(os.path.join(ROOT, "results/uconn_spoof_scaled.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
