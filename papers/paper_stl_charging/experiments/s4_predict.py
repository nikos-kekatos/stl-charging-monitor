"""S4 (RQ3): predict at the start of each charge where the fast steps first reach the voltage limit.

Outcome of cycle n: q_lim(n), the throughput of the first sample with V >= VL_S during the fast steps (q < 78 %), or
'none' (censored at 78 %). Predictors, using only cycles before n of the same cell:
  REACH   one-RC model V = U(q) + I R0 + vp, dvp/dt = (I Rp - vp)/tau, driven by the declared current profile
          (C1 to Q1, C2 to 80 %) from vp(0) in [vp0]. R0, Rp, tau, vp0 intervals of the cell from the companion's
          identification on cycles 2-5 (specs_D.json; R0 = hull of the switch and rest intervals). The voltage curve
          band [U_lo, U_hi](q) is re-identified on the previous W cycles: U_obs = V - I R0_mid - vp_mid on their
          fast-step samples below VL_P, min and max per 1 % bin, widened by U_MARGIN. vp is linear with positive
          coefficients in (vp0, Rp) for a fixed tau. r1 (2026-11-15): the bounds come from an interval recursion that
          is sound for every tau, vp0 and Rp in their intervals (vp_bounds, ENCL=sound); the draft-v1 41-point tau grid is
          kept as q_lo_g41 and checked against 401 points (q_lo_g401). q_lo = first q with V_hi >= VL_S, q_hi = first q with V_lo >= VL_S (inf if none before 78 %).
  POINT   the same model at the band and parameter midpoints (a point prediction).
  PERSIST q_lim(n - 1).
Cycles 1..W have no prediction. Output: results/s4_predictions.csv.gz (one row per cycle), used by s5_calibrate.py.
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s4_predict.py
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")
W = int(os.environ.get("W", "10"))
U_MARGIN = float(os.environ.get("U_MARGIN", "0.002"))   # V
QCAP = 78.0
QB = np.arange(0, 81)
QG = np.arange(0.0, QCAP + 1e-9, 0.1)
TAUS = 41
ENCL = os.environ.get("ENCL", "sound")   # sound (interval recursion, r1 2026-11-15) | grid (draft v1: 41 tau values)
_VP = {}


def vp_bounds(C1, Q1, C2, spec, mode, ntau=TAUS):
    """Bounds of the polarisation voltage vp on QG for the declared current profile, cached per cell and mode.
    grid:  extremes over ntau values of tau (not a guaranteed bound between grid points).
    sound: interval recursion vp_k = a_k vp_{k-1} + (1 - a_k) Rp I_k with a_k in [exp(-dt/tau_lo), exp(-dt/tau_hi)],
           vp_{k-1} in its interval and Rp in its interval; the map is multilinear in (a, vp, Rp), so its range over the
           box is attained at the 8 vertices. Letting tau and Rp vary from step to step only enlarges the set, so the
           bounds hold for every constant tau and Rp in their intervals.
    vmid (point model) is the recursion at the midpoints of tau, vp0 and Rp."""
    key = (spec.get("batch"), spec.get("cell"), C1, Q1, C2, mode, ntau)
    if key in _VP:
        return _VP[key]
    I = np.where(QG < Q1, C1, C2) if abs(C1 - C2) > 1e-9 else np.full(QG.size, C1)
    dt = np.diff(QG, prepend=0.0) * 36.0 / I                     # s per 0.1 % step at the declared current
    tm = 0.5 * (spec["tau"][0] + spec["tau"][1])
    am = np.exp(-dt / tm)
    vmid, v = np.empty(QG.size), np.mean(spec["vp0"])
    for k in range(QG.size):
        v = am[k] * v + (1 - am[k]) * np.mean(spec["Rp"]) * I[k]
        vmid[k] = v
    if mode == "grid":
        vhi, vlo = np.full(QG.size, -np.inf), np.full(QG.size, np.inf)
        for tau in np.linspace(spec["tau"][0], spec["tau"][1], ntau):
            a = np.exp(-dt / tau)
            c0, c1 = np.empty(QG.size), np.empty(QG.size)
            p0, p1 = 1.0, 0.0
            for k in range(QG.size):
                p0, p1 = a[k] * p0, a[k] * p1 + (1 - a[k]) * I[k]
                c0[k], c1[k] = p0, p1
            vhi = np.maximum(vhi, c0 * spec["vp0"][1] + c1 * spec["Rp"][1])
            vlo = np.minimum(vlo, c0 * spec["vp0"][0] + c1 * spec["Rp"][0])
    else:
        alo, ahi = np.exp(-dt / spec["tau"][0]), np.exp(-dt / spec["tau"][1])
        vl, vh = float(spec["vp0"][0]), float(spec["vp0"][1])
        vlo, vhi = np.empty(QG.size), np.empty(QG.size)
        for k in range(QG.size):
            c = [a * x + (1 - a) * r * I[k] for a in (alo[k], ahi[k]) for x in (vl, vh) for r in spec["Rp"]]
            vl, vh = min(c), max(c)
            vlo[k], vhi[k] = vl, vh
    _VP[key] = (I, vlo, vhi, vmid)
    return _VP[key]


def observe(t, V, I, spec):
    """q_lim and the per-bin min/max of U_obs for one charge (grid signals)."""
    raw = M.charge_raw(t, V, I)
    if raw is None or len(raw[0]) < 10:
        return None
    S = M.grid(*raw)
    q, Vg, Ig = S["q"], S["V"], S["I"]
    hit = np.flatnonzero((Vg >= M.VL_S) & (q < QCAP))
    qlim = float(q[hit[0]]) if hit.size else np.inf
    mid = lambda a: 0.5 * (a[0] + a[1])
    R0 = mid([min(spec["R0s"][0], spec["R0r"][0]), max(spec["R0s"][1], spec["R0r"][1])])
    a = np.exp(-1.0 / mid(spec["tau"]))
    vp = np.zeros_like(Ig)
    for k in range(1, len(Ig)):
        vp[k] = a * vp[k - 1] + (1 - a) * mid(spec["Rp"]) * Ig[k]
    m = (Ig > 1.05) & (Vg < M.VL_P) & (q < 80) & ~S["G"]
    U = Vg[m] - Ig[m] * R0 - vp[m]
    b = np.floor(q[m]).astype(int)
    lo, hi = np.full(81, np.nan), np.full(81, np.nan)
    if b.size:
        for kk in np.unique(b):
            sel = U[b == kk]
            lo[kk], hi[kk] = sel.min(), sel.max()
    return qlim, lo, hi


def enclosure(C1, Q1, C2, Ulo, Uhi, spec, arrays=False, mode=None, ntau=TAUS):
    """V_lo, V_hi on the throughput grid QG for the declared profile; returns q_lo, q_hi, q_point (and, with
    arrays=True, the arrays Vlo, Vhi on QG). mode: ENCL by default (see vp_bounds)."""
    I, vlo, vhi, vmid = vp_bounds(C1, Q1, C2, spec, mode or ENCL, ntau)
    R0lo, R0hi = min(spec["R0s"][0], spec["R0r"][0]), max(spec["R0s"][1], spec["R0r"][1])
    qi = np.clip(np.floor(QG).astype(int), 0, 80)
    Vhi = Uhi[qi] + I * R0hi + vhi
    Vlo = Ulo[qi] + I * R0lo + vlo
    Vmid = 0.5 * (Ulo[qi] + Uhi[qi]) + I * 0.5 * (R0lo + R0hi) + vmid
    first = lambda x: float(QG[np.flatnonzero(x)[0]]) if x.any() else np.inf
    if arrays:
        return first(Vhi >= M.VL_S), first(Vlo >= M.VL_S), first(Vmid >= M.VL_S), Vlo, Vhi
    return first(Vhi >= M.VL_S), first(Vlo >= M.VL_S), first(Vmid >= M.VL_S)


def job(r):
    spec = r["spec"]
    rows, hist = [], []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        ob = observe(t, V, I, spec)
        if ob is None:
            continue
        qlim, lo, hi = ob
        rec = {"batch": r["batch"], "cell": r["cell"], "policy": r["policy"], "cycle": n, "q_lim": qlim}
        if len(hist) >= W:
            L = np.vstack([h[1] for h in hist[-W:]]); H = np.vstack([h[2] for h in hist[-W:]])
            Ulo = pd.Series(np.nanmin(L, axis=0) - U_MARGIN).interpolate(limit_direction="both").to_numpy()
            Uhi = pd.Series(np.nanmax(H, axis=0) + U_MARGIN).interpolate(limit_direction="both").to_numpy()
            if np.isfinite(Ulo).all() and np.isfinite(Uhi).all():
                rec["q_lo"], rec["q_hi"], rec["q_point"] = enclosure(r["C1"], r["Q1"], r["C2"], Ulo, Uhi, spec)
                # r1 check of the draft-v1 grid enclosure (41 and 401 values of tau)
                rec["q_lo_g41"], rec["q_hi_g41"], _ = enclosure(r["C1"], r["Q1"], r["C2"], Ulo, Uhi, spec, mode="grid", ntau=41)
                rec["q_lo_g401"], rec["q_hi_g401"], _ = enclosure(r["C1"], r["Q1"], r["C2"], Ulo, Uhi, spec, mode="grid", ntau=401)
            rec["q_persist"] = hist[-1][0]
        rows.append(rec)
        hist.append((qlim, lo, hi))
        hist = hist[-W:]
    return rows


def main():
    specs = {(s["batch"], s["cell"]): s for s in json.load(open(os.path.join(M.IET, "data/processed/ecm/specs_D.json")))}
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "policy": x.policy, "C1": x.C1, "Q1": x.Q1, "C2": x.C2,
             "spec": specs[(x.batch, int(x.cell))]} for x in d.itertuples()]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    R = pd.DataFrame(out).sort_values(["batch", "cell", "cycle"])
    R.to_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"), index=False)
    print(len(R))


if __name__ == "__main__":
    main()
