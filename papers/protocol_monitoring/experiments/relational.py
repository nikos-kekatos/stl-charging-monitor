"""Relational monitoring over replicate cells (after the freeze, exploratory; Track A).

Comparable cells: same declared policy and same batch (27 groups with >= 2 cells, 8 with >= 3).
Signal: z_a(j) = x_a(j) - median(x_a, cycles 2..5) for x = cv_s (constant-voltage duration, default) or, with
SIGNAL=hv_mV / dT_dC, the fast-step voltage headroom or temperature rise; cycles without a sampling gap. Calibration window W_CAL = cycles 6..25 (causal: before
monitoring), monitoring window cycles 26..100.

Properties (quantification over the traces of a group G):
  PAIR      for all a, b in G:  H_{j >= 26} |z_a(j) - z_b(j)| <= eps_G                     (2-trace, symmetric)
  DEVIANT   exists a in G, for all b in G \\ {a}: |z_a(j) - z_b(j)| > eps_G, for PERSIST consecutive cycles
            (groups with >= 3 cells; names the deviating cell)
eps_G = FACTOR * max pairwise |z_a - z_b| over the calibration window + FLOOR.
Baselines on the same traces:
  SINGLE    |z_a(j) - median(z_a, calibration)| > eps_a, eps_a = FACTOR * max deviation in calibration + FLOOR
            for PERSIST consecutive cycles (single-trace envelope)
  PEER_Z    |z_a(j) - median_peers(j)| / (1.4826 MAD_peers(j) + FLOOR_Z) > 3 for PERSIST cycles (>= 3 cells)

Evaluation: false alarms on the recorded traces; injected drifts z_a(j) += s (j - j0) for j >= j0 into one cell
(s in SLOPES s per cycle, both signs; j0 in {35, 50, 65}); detection = first alarm naming the injected cell (for
PAIR: a violated pair containing it) at j >= j0; delay in cycles. The perturbation acts on the derived signal,
so it is a trace perturbation, not a simulated battery fault.
The PAIR property is cross-checked against RTAMT in experiments/relational_rtamt.py.

Output: results/relational.json, results/RELATIONAL.md
usage: .venv/bin/python experiments/relational.py
"""
import itertools
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CAL, MON = (6, 25), (26, 100)
FACTOR, PERSIST = 1.5, 3
FLOOR = float(os.environ.get("FLOOR", "5.0"))       # in signal units (s for cv; mV for hv; degC for dT)
FLOOR_Z = float(os.environ.get("FLOOR_Z", "2.0"))
SIGNAL = os.environ.get("SIGNAL", "cv_s")                 # cv_s (default), hv_mV or dT_dC
TAG = "" if SIGNAL == "cv_s" else "_" + SIGNAL
SLOPES = [float(x) for x in os.environ.get("SLOPES", "0.5,1.0,2.0,4.0").split(",")]
J0S = [35, 50, 65]
CYC = np.arange(1, 101)


def traces():
    s = pd.read_csv(os.path.join(ROOT, "data/processed/rv_signals.csv"))
    s = s[(s.cycle >= 1) & (s.cycle <= 100)]
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    s = s.merge(d[["batch", "cell", "policy"]], on=["batch", "cell"])
    s.loc[s.gaps > 0, SIGNAL] = np.nan
    Z = {}
    for (b, c), g in s.groupby(["batch", "cell"]):
        x = g.set_index("cycle")[SIGNAL].reindex(CYC).to_numpy(float)
        Z[(b, c)] = x - np.nanmedian(x[1:5])
    groups = {k: [tuple(x) for x in g[["batch", "cell"]].drop_duplicates().to_numpy()]
              for k, g in s.groupby(["policy", "batch"])}
    groups = {k: [(b, int(c)) for b, c in v] for k, v in groups.items() if len(v) >= 2}
    return Z, groups


def idx(w):
    return slice(w[0] - 1, w[1])


def persist(mask):
    """first index (0-based cycle - 1) where mask holds for PERSIST consecutive cycles, else None"""
    run = 0
    for i, m in enumerate(mask):
        run = run + 1 if m else 0
        if run >= PERSIST:
            return i
    return None


def monitors(Zg, factor=FACTOR, zthr=3.0):
    """Zg: {cell: z array}. Returns first alarm cycle per monitor and cell: {monitor: {cell: cycle or None}}."""
    cells = list(Zg)
    out = {"PAIR": {c: None for c in cells}, "DEVIANT": {c: None for c in cells},
           "SINGLE": {c: None for c in cells}, "PEER_Z": {c: None for c in cells}}
    lo = MON[0] - 1
    pd_cal = [np.nanmax(np.abs(Zg[a][idx(CAL)] - Zg[b][idx(CAL)])) for a, b in itertools.combinations(cells, 2)]
    eps = factor * np.nanmax(pd_cal) + FLOOR
    D = {(a, b): np.abs(Zg[a] - Zg[b]) for a, b in itertools.permutations(cells, 2)}
    for a, b in itertools.combinations(cells, 2):
        v = np.flatnonzero(np.nan_to_num(D[(a, b)][lo:], nan=0.0) > eps)
        if v.size:
            j = int(CYC[lo + v[0]])
            for c in (a, b):
                out["PAIR"][c] = j if out["PAIR"][c] is None else min(out["PAIR"][c], j)
    if len(cells) >= 3:
        for a in cells:
            m = np.all([np.nan_to_num(D[(a, b)][lo:], nan=0.0) > eps for b in cells if b != a], axis=0)
            i = persist(m)
            out["DEVIANT"][a] = None if i is None else int(CYC[lo + i])
            peers = np.array([Zg[b] for b in cells if b != a])
            med = np.nanmedian(peers, axis=0)
            mad = np.nanmedian(np.abs(peers - med), axis=0)
            zz = np.abs(Zg[a] - med) / (1.4826 * mad + FLOOR_Z)
            i = persist(np.nan_to_num(zz[lo:], nan=0.0) > zthr)
            out["PEER_Z"][a] = None if i is None else int(CYC[lo + i])
    for a in cells:
        base = np.nanmedian(Zg[a][idx(CAL)])
        ea = factor * np.nanmax(np.abs(Zg[a][idx(CAL)] - base)) + FLOOR
        i = persist(np.nan_to_num(np.abs(Zg[a][lo:] - base), nan=0.0) > ea)
        out["SINGLE"][a] = None if i is None else int(CYC[lo + i])
    return out, float(eps)


def main():
    Z, groups = traces()
    # recorded traces: false alarms
    fa, eps_g = {m: [0, 0] for m in ("PAIR", "DEVIANT", "SINGLE", "PEER_Z")}, {}
    for k, cells in groups.items():
        out, eps = monitors({c: Z[c] for c in cells})
        eps_g["|".join(k)] = eps
        for m, v in out.items():
            if m in ("DEVIANT", "PEER_Z") and len(cells) < 3:
                continue
            fa[m][0] += sum(x is not None for x in v.values()); fa[m][1] += len(v)
    # injected drifts
    rows = []
    for k, cells in groups.items():
        for target in cells:
            for s in SLOPES:
                for sign in (1, -1):
                    for j0 in J0S:
                        Zg = {c: Z[c].copy() for c in cells}
                        Zg[target] = Zg[target] + sign * s * np.clip(CYC - j0, 0, None)
                        out, _ = monitors(Zg)
                        for m, v in out.items():
                            if m in ("DEVIANT", "PEER_Z") and len(cells) < 3:
                                continue
                            j = v[target]
                            false_before = j is not None and j < j0
                            det = j is not None and j >= j0
                            rows.append({"group": "|".join(k), "size": len(cells), "monitor": m, "slope": s, "sign": sign,
                                         "j0": j0, "detected": det, "delay": (j - j0) if det else None,
                                         "alarm_before_onset": false_before})
    R = pd.DataFrame(rows)
    summ = R.groupby(["monitor", "slope"]).agg(detected=("detected", "mean"), delay_median=("delay", "median"),
                                               alarm_before_onset=("alarm_before_onset", "mean"), n=("detected", "size")).round(3)
    summ3 = R[R["size"] >= 3].groupby(["monitor", "slope"]).agg(detected=("detected", "mean"), delay_median=("delay", "median"),
                                                                alarm_before_onset=("alarm_before_onset", "mean"), n=("detected", "size")).round(3)
    out = {"groups": len(groups), "groups_ge3": sum(len(v) >= 3 for v in groups.values()),
           "cells": sum(len(v) for v in groups.values()),
           "settings": {"CAL": CAL, "MON": MON, "FACTOR": FACTOR, "FLOOR": FLOOR, "PERSIST": PERSIST, "SLOPES": SLOPES, "J0S": J0S},
           "eps_by_group": eps_g,
           "false_alarm_cells_recorded": {m: {"cells_with_alarm": v[0], "cells": v[1]} for m, v in fa.items()},
           "injected_all_groups": summ.reset_index().to_dict("records"),
           "injected_groups_ge3": summ3.reset_index().to_dict("records")}
    # threshold sweep: false-alarm rate on the recorded traces against detection of injected drift
    sweep = []
    for factor, zthr in zip([1.0, 1.5, 2.0, 3.0, 4.0, 6.0], [2.0, 3.0, 4.0, 6.0, 8.0, 12.0]):
        fa_s = {m: [0, 0] for m in ("PAIR", "DEVIANT", "SINGLE", "PEER_Z")}
        det = {(m, sl): [0, 0] for m in fa_s for sl in SLOPES}
        runs = []
        for k, cells in groups.items():
            big = len(cells) >= 3
            o, _ = monitors({c: Z[c] for c in cells}, factor, zthr)
            for m, v in o.items():
                if m in ("DEVIANT", "PEER_Z") and not big:
                    continue
                fa_s[m][0] += sum(x is not None for x in v.values()); fa_s[m][1] += len(v)
            for target in cells:
                for sl in SLOPES:
                    for sign in (1, -1):
                        for j0 in J0S:
                            Zg = {c: Z[c].copy() for c in cells}
                            Zg[target] = Zg[target] + sign * sl * np.clip(CYC - j0, 0, None)
                            o, _ = monitors(Zg, factor, zthr)
                            for m, v in o.items():
                                if m in ("DEVIANT", "PEER_Z") and not big:
                                    continue
                                hit = v[target] is not None and v[target] >= j0
                                det[(m, sl)][0] += hit
                                det[(m, sl)][1] += 1
                                runs.append((m, sl, "|".join(k), bool(hit)))
        for m in fa_s:
            sweep.append({"monitor": m, "factor": factor, "z_threshold": zthr,
                          "false_alarm_cells": fa_s[m][0] / fa_s[m][1],
                          **{f"det_s{sl}": det[(m, sl)][0] / det[(m, sl)][1] for sl in SLOPES},
                          "runs": [r for r in runs if r[0] == m]})
    out["sweep"] = sweep
    out["signal"] = SIGNAL
    json.dump(out, open(os.path.join(ROOT, f"results/relational{TAG}.json"), "w"), indent=1, default=str)
    L = ["# Relational monitoring over replicate cells (exploratory), experiments/relational.py", "",
         f"groups {out['groups']} ({out['groups_ge3']} with >= 3 cells), cells {out['cells']}", "",
         "## Alarms on the recorded traces (cycles 26-100): cells with an alarm / cells", ""]
    L += [f"- {m}: {v['cells_with_alarm']} / {v['cells']}" for m, v in out["false_alarm_cells_recorded"].items()]
    L += ["", "## Injected drift (all groups; DEVIANT and PEER_Z only in groups >= 3)", "", summ.to_markdown(), "",
          "## Injected drift, groups with >= 3 cells only", "", summ3.to_markdown(), "",
          "## Threshold sweep (false-alarm rate = cells with an alarm on the recorded traces)", "",
          pd.DataFrame([{k: v for k, v in x.items() if k != "runs"} for x in out["sweep"]]).round(3).to_markdown(index=False)]
    open(os.path.join(ROOT, f"results/RELATIONAL{TAG}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
