"""Relational monitoring, revised evaluation (deep review 2026-10-25, M5; exploratory).

Same traces, groups, properties, injected drifts and floors as experiments/relational.py, with three changes:
  1. equal persistence: every monitor, PAIR included, alarms only after PERSIST consecutive violating cycles
     (relational.py let PAIR alarm on one cycle);
  2. a fine threshold grid per monitor instead of the six coupled points that ended at f = 6 / theta = 12;
  3. held-out false alarms: the threshold of each group is chosen on the other groups (leave-one-group-out) as the
     smallest grid value without an alarm on their recorded traces; false alarms and detection are then counted
     on the held-out group. The in-sample choice (one threshold for all groups) is reported alongside.

Every monitor reduces to a normalised statistic whose alarm condition is "statistic > threshold":
  PAIR     s_ab(j) = (|z_a(j) - z_b(j)| - FLOOR) / M_G,  M_G = max pairwise |z_a - z_b| over cycles 6..25
           (eps_G = f M_G + FLOOR, so |z_a - z_b| > eps_G iff s_ab > f); a cell is named by any violated pair
  DEVIANT  min over b != a of s_ab(j)                                     (groups with >= 3 cells)
  SINGLE   (|z_a(j) - median(z_a, 6..25)| - FLOOR) / M_a,  M_a = max calibration deviation
  PEER_Z   |z_a(j) - median_peers(j)| / (1.4826 MAD_peers(j) + FLOOR_Z)   (groups with >= 3 cells)
With persistence P, the alarm statistic at cycle j is the minimum over cycles j-P+1..j, so for every threshold
the first alarm, false alarms and detection follow from two maxima per run (before and after the drift onset).

Output: results/relational_v2{TAG}.json, results/RELATIONAL_V2{TAG}.md
usage: SIGNAL=cv_s|hv_mV|dT_dC FLOOR=.. FLOOR_Z=.. SLOPES=.. PERSIST=3 .venv/bin/python experiments/relational_v2.py
"""
import itertools
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import relational as R0

ROOT = R0.ROOT
CAL, MON, J0S, CYC = R0.CAL, R0.MON, R0.J0S, R0.CYC
FLOOR, FLOOR_Z, SLOPES, SIGNAL = R0.FLOOR, R0.FLOOR_Z, R0.SLOPES, R0.SIGNAL
PERSIST = int(os.environ.get("PERSIST", "3"))
TAG = R0.TAG + ("" if PERSIST == 3 else f"_p{PERSIST}")
GRIDS = {"PAIR": np.round(np.arange(-5.0, 20.0001, 0.05), 2), "DEVIANT": np.round(np.arange(-5.0, 20.0001, 0.05), 2),
         "SINGLE": np.round(np.arange(-5.0, 20.0001, 0.05), 2), "PEER_Z": np.round(np.arange(0.0, 40.0001, 0.1), 2)}
MONS = ("PAIR", "DEVIANT", "SINGLE", "PEER_Z")
LO = MON[0] - 1


def roll_min(x):
    """alarm statistic with persistence: minimum over the last PERSIST cycles (-inf before PERSIST cycles)"""
    out = np.full_like(x, -np.inf)
    for j in range(PERSIST - 1, len(x)):
        out[j] = np.min(x[j - PERSIST + 1:j + 1])
    return out


def stats(Zg):
    """{monitor: {cell: alarm statistic per cycle (len 100), monitoring window only, -inf elsewhere}}"""
    cells = list(Zg)
    cal = R0.idx(CAL)
    M = max(np.nanmax(np.abs(Zg[a][cal] - Zg[b][cal])) for a, b in itertools.combinations(cells, 2))
    M = max(M, 1e-9)
    s = {(a, b): (np.nan_to_num(np.abs(Zg[a] - Zg[b]), nan=0.0) - FLOOR) / M for a, b in itertools.permutations(cells, 2)}
    mask = np.zeros(len(CYC), bool); mask[LO:] = True
    out = {m: {} for m in MONS}
    for a in cells:
        pairs = [roll_min(np.where(mask, s[(a, b)], -np.inf)) for b in cells if b != a]
        out["PAIR"][a] = np.max(pairs, axis=0)
        base = np.nanmedian(Zg[a][cal])
        Ma = max(np.nanmax(np.abs(Zg[a][cal] - base)), 1e-9)
        out["SINGLE"][a] = roll_min(np.where(mask, (np.nan_to_num(np.abs(Zg[a] - base), nan=0.0) - FLOOR) / Ma, -np.inf))
        if len(cells) >= 3:
            out["DEVIANT"][a] = roll_min(np.where(mask, np.min([s[(a, b)] for b in cells if b != a], axis=0), -np.inf))
            peers = np.array([Zg[b] for b in cells if b != a])
            med = np.nanmedian(peers, axis=0)
            mad = np.nanmedian(np.abs(peers - med), axis=0)
            zz = np.nan_to_num(np.abs(Zg[a] - med) / (1.4826 * mad + FLOOR_Z), nan=0.0)
            out["PEER_Z"][a] = roll_min(np.where(mask, zz, -np.inf))
    return out


def main():
    Z, groups = R0.traces()
    keys = sorted(groups)
    rec = {m: {} for m in MONS}        # recorded traces: group -> [max statistic per cell]
    inj = {m: [] for m in MONS}        # injected runs: (group, size, slope, before, after)
    for k in keys:
        cells = groups[k]
        st = stats({c: Z[c] for c in cells})
        for m in MONS:
            if st[m]:
                rec[m]["|".join(k)] = [float(np.max(v)) for v in st[m].values()]
        for target in cells:
            for sl in SLOPES:
                for sign in (1, -1):
                    for j0 in J0S:
                        Zg = {c: Z[c].copy() for c in cells}
                        Zg[target] = Zg[target] + sign * sl * np.clip(CYC - j0, 0, None)
                        st = stats(Zg)
                        for m in MONS:
                            if target not in st[m]:
                                continue
                            v = st[m][target]
                            inj[m].append(("|".join(k), len(cells), sl, float(np.max(v[:j0 - 1])), float(np.max(v[j0 - 1:]))))
    out = {"signal": SIGNAL, "persist": PERSIST, "floor": FLOOR, "floor_z": FLOOR_Z, "slopes": SLOPES,
           "groups": len(keys), "groups_ge3": sum(len(groups[k]) >= 3 for k in keys),
           "cells": sum(len(groups[k]) for k in keys), "monitors": {}}
    for m in MONS:
        grid = GRIDS[m]
        G = sorted(rec[m])
        I = pd.DataFrame(inj[m], columns=["group", "size", "slope", "before", "after"])
        # no zero-alarm threshold inside the grid: the monitor is switched off (threshold +inf), recorded as such
        smallest_zero_fa = lambda groups_: next((g for g in grid if all(x <= g for gg in groups_ for x in rec[m][gg])), np.inf)
        # in-sample: one threshold, no alarm on any recorded trace
        th_in = smallest_zero_fa(G)
        det_in = (I.before <= th_in) & (I.after > th_in)
        # leave-one-group-out
        th_g = {g: smallest_zero_fa([x for x in G if x != g]) for g in G}
        fa_cells = sum(sum(x > th_g[g] for x in rec[m][g]) for g in G)
        n_cells = sum(len(rec[m][g]) for g in G)
        thr = I.group.map(th_g)
        det_lo = (I.before <= thr) & (I.after > thr)
        I = I.assign(det_in=det_in, det_logo=det_lo)
        by = lambda col, sub: {str(sl): float(g[col].mean()) for sl, g in sub.groupby("slope")}
        boot = {}
        rng = np.random.default_rng(20261025)
        for sl, g in I.groupby("slope"):
            ids = g.group.unique(); ix = {x: np.flatnonzero(g.group.to_numpy() == x) for x in ids}
            v = g.det_logo.to_numpy(float)
            est = [v[np.concatenate([ix[x] for x in rng.choice(ids, ids.size)])].mean() for _ in range(2000)]
            boot[str(sl)] = [float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))]
        ths = [t for t in th_g.values() if np.isfinite(t)]
        out["monitors"][m] = {
            "grid": [float(grid[0]), float(grid[-1]), float(grid[1] - grid[0])],
            "in_sample_threshold": float(th_in) if np.isfinite(th_in) else None,
            "logo_groups_without_threshold": int(sum(not np.isfinite(t) for t in th_g.values())),
            "in_sample_detection": by("det_in", I), "in_sample_detection_ge3": by("det_in", I[I["size"] >= 3]),
            "logo_threshold_median": float(np.median(ths)) if ths else None,
            "logo_threshold_range": [float(min(ths)), float(max(ths))] if ths else None,
            "logo_threshold_at_grid_end": float(np.mean([t in (grid[0], grid[-1]) for t in ths])) if ths else None,
            "logo_false_alarm_cells": int(fa_cells), "logo_cells": int(n_cells),
            "logo_false_alarm_rate": fa_cells / n_cells if n_cells else None,
            "logo_detection": by("det_logo", I), "logo_detection_ge3": by("det_logo", I[I["size"] >= 3]),
            "logo_detection_size2": by("det_logo", I[I["size"] == 2]),
            "logo_detection_group_bootstrap": boot,
            "runs": len(I)}
    json.dump(out, open(os.path.join(ROOT, f"results/relational_v2{TAG}.json"), "w"), indent=1)
    L = [f"# Relational monitoring, revised evaluation (deep review M5), experiments/relational_v2.py", "",
         f"signal {SIGNAL}; persistence {PERSIST} for every monitor; floor {FLOOR}, floor_z {FLOOR_Z}; "
         f"{out['groups']} groups ({out['groups_ge3']} with >= 3 cells), {out['cells']} cells", "",
         "| Monitor | in-sample thr | in-sample det | LOGO thr median [range] | at grid end | LOGO FA cells | LOGO det | LOGO det >=3 | LOGO det size 2 |",
         "|---|---|---|---|---|---|---|---|---|"]
    f = lambda d: ", ".join(f"{k}: {v:.2f}" for k, v in d.items())
    for m, x in out["monitors"].items():
        L.append(f"| {m} | {x['in_sample_threshold']} | {f(x['in_sample_detection'])} | {x['logo_threshold_median']} "
                 f"{x['logo_threshold_range']} | {x['logo_threshold_at_grid_end']} | {x['logo_false_alarm_cells']} / {x['logo_cells']} | "
                 f"{f(x['logo_detection'])} | {f(x['logo_detection_ge3'])} | {f(x['logo_detection_size2'])} |")
    L += ["", "Group-bootstrap 95 % intervals of the LOGO detection:", ""]
    L += [f"- {m}: {x['logo_detection_group_bootstrap']}" for m, x in out["monitors"].items()]
    open(os.path.join(ROOT, f"results/RELATIONAL_V2{TAG}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
