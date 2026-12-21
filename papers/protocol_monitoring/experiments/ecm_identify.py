"""E1 stage 1a (after the freeze, exploratory): identify a one-RC equivalent-circuit model per cell and cycle
without using the voltage trajectory of the fast steps.

  V = U(q) + I R0 + vp,   dvp/dt = (I Rp - vp) / tau,   dq/dt = 100 I / 3600   (I in C-rate, q in % of 1.1 Ah)

R0: instantaneous voltage drop at the one-sample pause the cycler inserts at each step switch (|I| < 0.05C),
    divided by the current before the pause (V per C).
Rp, tau: single-exponential fit of the voltage relaxation during the rest at 80 % (56 s, 296 s and 10 s in
    the three batches): V(t) = c + a exp(-t / tau), Rp = a / I. tau is identifiable only from the 296 s rests of
    the second batch; for the 56 s and 10 s rests tau is fixed to their median and only a and c are fitted.
    The last sample of each rest (about 70 mV below its neighbour) is dropped.
Also saved: the fast-step samples (q, V, I, t) of cycles 2 to 5 for the voltage-curve band (ecm_band.py), and
every charge sample up to 80.5 % of cycles 1 to 100 (charge_c1-100.npz) for validation and online prediction.

Output: data/processed/ecm/params.csv, data/processed/ecm/samples_c2-5.npz
usage: .venv/bin/python experiments/ecm_identify.py
"""
import os

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
OUT = os.path.join(ROOT, "data/processed/ecm")
I_REST = 0.05
N = 100


def charge_q(ts, I):
    return np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0)])


def charge_part(t, V, I):
    """Samples from the first charging sample to the first discharging sample."""
    on = np.flatnonzero(I > I_REST)
    if on.size == 0:
        return None
    a = on[0]
    neg = np.flatnonzero(I[a:] < -I_REST)
    e = a + (neg[0] if neg.size else len(I) - a)
    return 60.0 * t[a:e], V[a:e], I[a:e]


def pauses(ts, V, I, q):
    """Pauses inside the fast part (q < 79 %): one-sample drops to rest between two charging samples."""
    out = []
    for i in range(1, len(I) - 1):
        if abs(I[i]) < I_REST and I[i - 1] > 1.0 and q[i] < 79.0:
            out.append((q[i], I[i - 1], (V[i - 1] - V[i]) / I[i - 1]))
    return out


def rest80(ts, V, I, q):
    idx = np.flatnonzero((q > 79.0) & (np.abs(I) < I_REST))
    if idx.size == 0:
        return None
    i0, run = idx[0], [idx[0]]
    while run[-1] + 1 < len(I) and abs(I[run[-1] + 1]) < I_REST:
        run.append(run[-1] + 1)
    return i0, np.array(run)


def fit_rest(tt, vv, I, tau_fixed=None):
    if tau_fixed is None:
        g = lambda t, a, tau, c: c + a * np.exp(-t / tau)
        p, _ = curve_fit(g, tt, vv, p0=[0.05, 30.0, vv[-1]], bounds=([0, 1, 2.5], [1, 600, 4]), maxfev=20000)
        a, tau, c = p
    else:
        g = lambda t, a, c: c + a * np.exp(-t / tau_fixed)
        p, _ = curve_fit(g, tt, vv, p0=[0.05, vv[-1]], maxfev=20000)
        (a, c), tau = p, tau_fixed
    rms = float(np.sqrt(np.mean((c + a * np.exp(-tt / tau) - vv) ** 2)))
    return a / I, tau, c, rms


def main():
    os.makedirs(OUT, exist_ok=True)
    d = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv"))
    rows, samp = [], {k: [] for k in ("batch", "cell", "cycle", "q", "V", "I", "t")}
    allc = {k: [] for k in ("batch", "cell", "cycle", "q", "V", "I", "t")}
    pending = []                                         # third-batch rests, fitted after tau is known
    for r in d.itertuples():
        z = np.load(os.path.join(ROOT, "data/processed", r.batch, f"cell{r.cell:03d}.npz"))
        o, nos = z["offsets"], z["cycle_no"]
        for j, n in enumerate(nos):
            if n < 1:
                continue
            if n > N:
                break
            cp = charge_part(*(z[k][o[j]:o[j + 1]] for k in "tVI"))
            if cp is None:
                continue
            ts, V, I = cp
            q = charge_q(ts, I)
            rec = {"batch": r.batch, "cell": int(r.cell), "cycle": int(n)}
            ps = pauses(ts, V, I, q)
            if ps:
                rec.update(R0_switch=float(np.median([p[2] for p in ps])), q_switch=float(ps[0][0]))
            rr = rest80(ts, V, I, q)
            if rr is not None:
                i0, run = rr
                Ib = I[i0 - 1]
                rec.update(I_rest=float(Ib), R0_rest=float((V[i0 - 1] - V[i0]) / Ib), rest_s=float(ts[run[-1]] - ts[i0]),
                           V_before_rest=float(V[i0 - 1]), q_rest=float(q[i0]))
                if len(run) < 4:
                    rows.append(rec)
                    continue
                run = run[:-1]                                   # the last rest sample is an outlier (about -70 mV)
                tt, vv = ts[run[1:]] - ts[run[1]], V[run[1:]]
                if rec["rest_s"] > 200 and len(tt) >= 5:
                    Rp, tau, c, rms = fit_rest(tt, vv, Ib)
                    rec.update(Rp=Rp, tau=tau, U80=c, rest_fit_rms_mV=1e3 * rms)
                elif len(tt) >= 3:
                    pending.append((len(rows), tt, vv, Ib))
            rows.append(rec)
            part = q <= 80.5                                  # every charge sample up to the end of the fast steps
            for k, arr in (("q", q), ("V", V), ("I", I), ("t", ts)):
                allc[k].append(arr[part].astype(np.float32))
            for k, val in (("batch", r.batch), ("cell", int(r.cell)), ("cycle", int(n))):
                allc[k].append(np.full(int(part.sum()), val))
            if 2 <= n <= 5:
                fast = (I > 1.05) & (V < 3.59)
                for k, arr in (("q", q), ("V", V), ("I", I), ("t", ts)):
                    samp[k].append(arr[fast])
                for k, val in (("batch", r.batch), ("cell", int(r.cell)), ("cycle", int(n))):
                    samp[k].append(np.full(int(fast.sum()), val))
        print(r.batch, r.cell, flush=True)
    p = pd.DataFrame(rows)
    tau_med = float(p.tau.median())
    for i, tt, vv, Ib in pending:
        Rp, tau, c, rms = fit_rest(tt, vv, Ib, tau_fixed=tau_med)
        p.loc[i, ["Rp", "tau", "U80", "rest_fit_rms_mV", "tau_fixed"]] = [Rp, tau, c, 1e3 * rms, True]
    p.to_csv(os.path.join(OUT, "params.csv"), index=False)
    np.savez_compressed(os.path.join(OUT, "samples_c2-5.npz"), **{k: np.concatenate(v) for k, v in samp.items()})
    np.savez_compressed(os.path.join(OUT, "charge_c1-100.npz"), **{k: np.concatenate(v) for k, v in allc.items()})
    print(p.groupby("batch")[["R0_switch", "R0_rest", "Rp", "tau", "U80", "rest_fit_rms_mV"]].median().round(4))


if __name__ == "__main__":
    main()
