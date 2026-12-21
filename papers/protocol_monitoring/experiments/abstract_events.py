"""Event abstraction (method step 4), DRAFT: processed cell .npz -> DejaVu timed trace.

Also writes, per cycle, the envelope quantities the thresholds are computed from
(`quantities.csv`), so the threshold rule (specs/PROPERTIES.md) can be applied without
running the monitor.

Vocabulary and units: see specs/fastcharge.qtl.in. Time unit 1 s on a per-cell clock.

usage: .venv/bin/python experiments/abstract_events.py <batch> <cell> [thresholds.json] [outdir]
"""
import csv
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")

VMAX = 3.5995          # V; cycler clamps at 3.600 V
I_REST = 0.05          # C-rate below which the cell is at rest
REST_LONG_S = 30.0     # a rest at least this long is the planned 80% SOC rest
SLOPE_WIN_S = 60.0     # window of the dT/dt estimate


def parse_policy(p):
    """'5.4C(40%)-3.6C' -> (5.4, 40.0, 3.6). Returns None for unrecognised strings."""
    m = re.match(r"^\s*([\d.]+)C\((\d+)%\)-([\d.]+)C\s*$", p)
    return (float(m.group(1)), float(m.group(2)), float(m.group(3))) if m else None


def heat_slope(ts, T):
    """Moving least-squares slope of T over the previous SLOPE_WIN_S, in degC/min."""
    out = np.full(T.size, np.nan)
    j = 0
    for i in range(T.size):
        while ts[i] - ts[j] > SLOPE_WIN_S:
            j += 1
        if i - j >= 3:
            x = ts[j:i + 1] - ts[j:i + 1].mean()
            out[i] = 60.0 * float(np.dot(x, T[j:i + 1] - T[j:i + 1].mean()) / np.dot(x, x))
    return out


def abstract_cycle(n, t0, t, V, I, T, pol, th):
    """Events and envelope quantities for one cycle. t in min (cycle-relative)."""
    ts = t0 + 60.0 * t.astype(np.float64)
    ev = [(ts[0], "cycle", (n,))]
    q = {"cycle": n}
    dis = np.flatnonzero(I < -I_REST)
    if dis.size == 0:
        return ev, q, ts[-1]
    i_chend = dis[0]
    C1, _, C2 = pol
    slope = heat_slope(ts, T)

    k, cur_c, in_fast, hit_vlim, cv_on = 0, None, True, False, False
    reached_c1 = False
    rest_start = None
    heating = False
    hot = T[0] * 10 > th["T_BAND"]
    q["T_start"] = float(T[0])
    q["heat_slope_max"] = float(np.nanmax(slope[:i_chend])) if i_chend > 4 else np.nan
    for i in range(i_chend):
        c = I[i]
        # ---- thermal events (whole charge)
        s = slope[i]
        if not heating and s > th["HEAT_RATE"] / 10.0:
            heating = True; ev.append((ts[i], "heaton", ()))
        elif heating and s < 0.8 * th["HEAT_RATE"] / 10.0:
            heating = False; ev.append((ts[i], "heatoff", ()))
        if not hot and T[i] * 10 > th["T_BAND"]:
            hot = True; ev.append((ts[i], "thot", ()))
        elif hot and T[i] * 10 < th["T_BAND"] - 5:
            hot = False; ev.append((ts[i], "tcool", ()))
        if T[i] * 10 > th["T_ABS"]:
            ev.append((ts[i], "tover", ()))
        # ---- rest handling
        if abs(c) < I_REST:
            if cv_on:
                continue                      # CV taper, not a rest
            if rest_start is None and k > 0:
                rest_start = i
            continue
        if rest_start is not None:
            dur = ts[i] - ts[rest_start]
            if dur >= REST_LONG_S and in_fast:
                # planned rest at the end of the fast steps
                ev.append((ts[rest_start], "stepend", (k, '"vlim"' if hit_vlim else '"soc"')))
                ev.append((ts[rest_start], "rest", ()))
                dv = int(round(1000 * (V[rest_start - 1] - V[i - 1])))
                ev.append((ts[i - 1], "relax", (dv,)))
                q["dv_relax_mV"] = dv
                in_fast = False
            elif in_fast and k == 1 and C2 < C1 and \
                    abs(I[i:min(i + 10, i_chend)].max() - C2) < 0.05 * C1:
                # cycler step change: one zero-current sample, then a ramp to C2
                ev.append((ts[rest_start], "stepend", (1, '"vlim"' if hit_vlim else '"soc"')))
                ev.append((ts[rest_start], "rest", ()))
                k, cur_c, hit_vlim = 2, C2, False
                ev.append((ts[i], "step", (2, int(round(100 * C2)))))
            else:
                ev.append((ts[rest_start], "rest", ()))   # unplanned pause
            rest_start = None
        # ---- charge steps
        if in_fast:
            if k == 0:
                k, cur_c = 1, C1
                ev.append((ts[i], "step", (1, int(round(100 * C1)))))
            if k == 1 and c >= 0.95 * C1:
                reached_c1 = True
            if k == 1 and reached_c1 and C2 < C1 and not hit_vlim and V[i] < VMAX and abs(c - C2) < 0.05 * C1 \
                    and abs(I[min(i + 1, i_chend - 1)] - C2) < 0.05 * C1:
                ev.append((ts[i], "stepend", (1, '"soc"')))
                k, cur_c = 2, C2
                ev.append((ts[i], "step", (2, int(round(100 * C2)))))
            if V[i] >= VMAX and not hit_vlim:
                hit_vlim = True
                ev.append((ts[i], "vlim", (k,)))
        else:
            if cur_c != 1.0:
                k += 1; cur_c = 1.0
                ev.append((ts[i], "step", (k, 100)))
                hit_vlim = False
            if V[i] >= VMAX and not cv_on:
                cv_on = True; i_cv = i
                ev.append((ts[i], "stepend", (k, '"vlim"')))
                ev.append((ts[i], "cv", ()))
    ev.append((ts[i_chend], "chend", ()))
    if cv_on:
        q["cv_s"] = float(ts[i_chend] - ts[i_cv])
    q["fast_vlim"] = int(any(e[1] == "vlim" for e in ev))
    ev.sort(key=lambda e: e[0])   # stable: rest/stepend pairs are stamped at the rest start
    return ev, q, ts[-1]


def main(batch, cell, thpath, outdir):
    th = json.load(open(thpath))
    import csv as _csv
    pol_s = {(r["batch"], int(r["cell"])): r["policy"]
             for r in _csv.DictReader(open(os.path.join(ROOT, "data", "processed", "cells.csv")))}[(batch, cell)]
    pol = parse_policy(pol_s)
    if pol is None:
        raise SystemExit(f"unrecognised policy {pol_s!r}")
    z = np.load(os.path.join(ROOT, "data", "processed", batch, f"cell{cell:03d}.npz"))
    off, nos = z["offsets"], z["cycle_no"]
    os.makedirs(outdir, exist_ok=True)
    clock = 0.0
    events, quants = [], []
    for j, n in enumerate(nos):
        a, b = off[j], off[j + 1]
        ev, q, tend = abstract_cycle(int(n), clock, z["t"][a:b], z["V"][a:b], z["I"][a:b], z["T"][a:b], pol, th)
        events += ev; quants.append(q)
        clock = tend + 1.0
    stem = f"{batch}_cell{cell:03d}"
    with open(os.path.join(outdir, f"{stem}.timed.csv"), "w") as fh:
        for tsec, name, args in events:
            fh.write(",".join([name] + [str(x) for x in args] + [str(int(tsec))]) + "\n")
    keys = sorted({k for q in quants for k in q})
    with open(os.path.join(outdir, f"{stem}.quantities.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(quants)
    print(f"{stem}: {len(events)} events, {len(quants)} cycles, policy {pol_s}")


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], int(a[1]), a[2] if len(a) > 2 else os.path.join(ROOT, "specs", "thresholds.json"),
         a[3] if len(a) > 3 else os.path.join(ROOT, "experiments", "out", "traces"))
