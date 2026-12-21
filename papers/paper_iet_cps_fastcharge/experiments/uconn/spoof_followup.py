"""Experiment 4e (2026-10-30, exploratory): the four caveats of experiment 4d (spoof.py).

Part A, synthesis check on the physics simulator (caveats: synthesised voltage, R0 includes polarisation, P3 not
re-run). The P3 traces (experiments/phys/out/p3_jobs) hold, per simulated cell (61 policies x 3 variants), the
nominal charge and the charge under gain spoofing A3 (k = 1.03, 1.05, 1.08) simulated with PyBaMM. On the reported-
throughput grid, the true attack signature dV_true(q) = V_A3(q) - V_nom(q) is compared with the synthesised one of
4d, dV_syn(q) = V_nom(k q) + R0 I(q) (k - 1) - V_nom(q), with R0 from the voltage step 1 s after the start of the
charge (as on the 1 Hz UConn data) and, for reference, 0.2 s after it. Window: q in [5, 75] %, excluding +-3 % around
the step switch Q1 and samples at or above 3.59 V. The SELF voltage feature of 4d on the simulator is
fV = mean dV_true over the window (reference: the cell's nominal charge), compared with the 4d thresholds.

Part B, persistent and slow attacks on the UConn charges of 4d (caveat: onset only). Reference modes:
  rolling  median of the previous N_REF charges (as in 4d)
  gated    median of the previous N_REF charges that raised no alarm (attacked charges that alarm never enter it)
Thresholds for each mode from the calibration cells at 1 % false alarms (as in 4d). On the test cells:
  false alarms and the longest run of consecutive false alarms (lock-out) on unattacked charges;
  (attack runs start WARM = 60 charges before the onset; the reference needs only the last N_REF accepted charges)
  persistent attack: from an onset every 100 charges, PERSIST charges at gain k (k in K);
  slow ramp: k rises linearly from 1 to 1.08 over RAMP charges; reported: k at the first alarm.

Output: results/uconn_spoof_followup.json, results/UCONN_SPOOF_FOLLOWUP.md
usage: .venv/bin/python experiments/uconn/spoof_followup.py
"""
import glob
import json
import os
import pickle
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spoof as S

ROOT = os.path.join(HERE, "..", "..")
QW = np.arange(5.0, 75.01, 0.25)
K = [1.02, 1.03, 1.05, 1.08]
PERSIST = 30
RAMPS = [50, 200]
FA = 0.01
WARM = 60                 # charges of warm-up before an attack onset


# ---------- Part A ----------
def vq(t, V, I):
    ts, I, V = 60.0 * np.asarray(t, float), np.asarray(I, float), np.asarray(V, float)
    on = np.flatnonzero(I > 0.05)
    neg = np.flatnonzero(I[on[0]:] < -0.05)
    e = on[0] + (neg[0] if neg.size else len(I) - on[0])
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:e], 0, None) * np.diff(ts[:e]) / 3600.0)])
    qu, iu = np.unique(q, return_index=True)
    return qu, V[:e][iu], I[:e][iu], ts, V, I, on[0]


def r0(ts, V, I, i0, after):
    j = i0 + int(np.argmin(np.abs(ts[i0:i0 + 40] - (ts[i0] + after))))
    return (V[j] - V[i0 - 1]) / I[j] if i0 > 0 else np.nan


def part_a():
    rows = []
    for f in sorted(glob.glob(os.path.join(ROOT, "experiments/phys/out/p3_jobs/*.pkl"))):
        meta, tr = pickle.load(open(f, "rb"))
        m = meta[0]
        q0, v0, i0q, ts, V, I, on = vq(*tr["nominal"][:3])
        R = {a: r0(ts, V, I, on, a) for a in (0.2, 1.0)}
        Vn = np.interp(QW, q0, v0)
        In = np.interp(QW, q0, i0q)
        for k in (1.03, 1.05, 1.08):
            qa, va, *_ = vq(*tr[f"A3_{k}"][:3])
            Va = np.interp(QW, qa, va)
            mask = (Vn < S.O.VLIM) & (Va < S.O.VLIM) & (np.abs(QW - m["Q1"]) > 3.0) & (np.abs(k * QW - m["Q1"]) > 3.0)
            mask &= k * QW <= q0.max()
            if mask.sum() < 20:
                continue
            Vk = np.interp(k * QW, q0, v0)
            true = Va - Vn
            out = {"policy": m["policy"], "variant": m["variant"], "C1": m["C1"], "Q1": m["Q1"], "C2": m["C2"], "k": k,
                   "R0_0.2s": R[0.2], "R0_1s": R[1.0], "n": int(mask.sum()), "dV_true_mV": 1e3 * float(np.mean(true[mask]))}
            for a in (0.2, 1.0):
                syn = Vk + R[a] * In * (k - 1) - Vn
                out[f"dV_syn_{a}s_mV"] = 1e3 * float(np.mean(syn[mask]))
            out["dV_syn_noR0_mV"] = 1e3 * float(np.mean((Vk - Vn)[mask]))
            rows.append(out)
    return pd.DataFrame(rows)


# ---------- Part B ----------
def load_uconn():
    rows = [x for f in glob.glob(os.path.join(HERE, "out_spoof", "*.pkl")) for x in pickle.load(open(f, "rb"))]
    d = pd.DataFrame(rows)
    d = d[d.R0.notna() & d.group.isin(S.GROUPS)].sort_values(["cell", "start"]).reset_index(drop=True)
    calib = {g: sorted(d[d.group == g].cell.unique(), key=lambda c: int(c.split("C")[-1]))[0] for g in S.GROUPS}
    d["calib"] = [calib[g] == c for g, c in zip(d.group, d.cell)]
    return d


def run_cell(x, mode, th, gains):
    """Sequential SELF monitor over one cell's charges; gains[i] = attack gain of charge i (1.0 = none).
    Returns per-charge (fV, fq, alarm)."""
    V, Q = np.stack(x.v.values), x.qlim.values
    C, R0 = x.C.values, x.R0.values
    acc = []                                     # indices whose (possibly attacked) curve enters the reference
    cur_v, cur_q = [], []
    out = []
    for i in range(len(x)):
        k = gains[i]
        v, ql = (V[i], Q[i]) if k == 1.0 else S.attack(V[i], Q[i], C[i], R0[i], k)
        cur_v.append(v); cur_q.append(ql)
        ref = acc[-S.N_REF:] if mode == "gated" else list(range(max(0, i - S.N_REF), i))
        if len(ref) < S.N_REF:
            out.append((np.nan, np.nan, False))
            acc.append(i)
            continue
        vref = np.nanmedian(np.stack([cur_v[j] for j in ref]), axis=0)
        qref = float(np.median([cur_q[j] for j in ref]))
        fV, fq = S.feats(v, ql, vref, qref)
        alarm = th is not None and ((fV > th[0]) or (fq < -th[1]))
        out.append((fV, fq, alarm))
        if not alarm:
            acc.append(i)
    return out


def thresholds(d, mode):
    f = []
    for c, x in d[d.calib].groupby("cell"):
        f += [r for r in run_cell(x, mode, None, np.ones(len(x)))]
    f = np.array([r[:2] for r in f], float)
    return float(np.nanquantile(f[:, 0], 1 - FA / 2)), float(-np.nanquantile(f[:, 1], FA / 2))


def longest_run(a):
    best = cur = 0
    for x in a:
        cur = cur + 1 if x else 0
        best = max(best, cur)
    return best


def part_b():
    d = load_uconn()
    test = d[~d.calib]
    res = {}
    for mode in ("rolling", "gated"):
        th = thresholds(d, mode)
        r = {"thV_mV": 1e3 * th[0], "thq_pct": 100 * th[1]}
        fa, runs = [], []
        for c, x in test.groupby("cell"):
            o = run_cell(x, mode, th, np.ones(len(x)))
            al = [a for fV, fq, a in o if np.isfinite(fV) or np.isfinite(fq)]
            fa += al
            runs.append(longest_run([a for _, _, a in o]))
        r["false_alarm_pct"] = 100 * float(np.mean(fa))
        r["longest_false_alarm_run"] = int(max(runs))
        per = {}
        for k in K:
            first, during, after = [], [], []
            for c, x in test.groupby("cell"):
                n = len(x)
                for on0 in range(S.N_REF + 20, n - PERSIST - 20, 100):
                    w0 = max(0, on0 - WARM)                  # the reference depends only on the last N_REF accepted charges
                    xs, on = x.iloc[w0:on0 + PERSIST + 20], on0 - w0
                    g = np.ones(len(xs))
                    g[on:on + PERSIST] = k
                    o = run_cell(xs, mode, th, g)
                    seg = [a for fV, fq, a in o[on:on + PERSIST] if np.isfinite(fV) or np.isfinite(fq)]
                    if not seg:
                        continue
                    first.append(o[on][2])
                    during.append(float(np.mean(seg)))
                    after.append(float(np.mean([a for _, _, a in o[on + PERSIST:on + PERSIST + 20]])))
            per[str(k)] = {"onsets": len(first), "first_charge_pct": 100 * float(np.mean(first)),
                           "during_pct": 100 * float(np.mean(during)), "min_during_pct": 100 * float(np.min(during)),
                           "after_end_pct": 100 * float(np.mean(after))}
        r["persistent"] = per
        ramp = {}
        for R in RAMPS:
            ks, missed = [], 0
            for c, x in test.groupby("cell"):
                n = len(x)
                for on0 in range(S.N_REF + 20, n - R - 1, 300):
                    w0 = max(0, on0 - WARM)
                    xs, on = x.iloc[w0:on0 + R + 31], on0 - w0
                    n2 = len(xs)
                    g = np.ones(n2)
                    g[on:on + R] = 1.0 + 0.08 * np.arange(1, R + 1) / R
                    g[on + R:] = 1.08
                    g[on + R + 30:] = 1.0
                    o = run_cell(xs, mode, th, g)
                    hit = [i for i in range(on, min(n2, on + R + 30)) if o[i][2]]
                    if hit:
                        ks.append(g[hit[0]])
                    else:
                        missed += 1
            ramp[str(R)] = {"ramps": len(ks) + missed, "missed": missed,
                            "k_first_alarm_median": float(np.median(ks)) if ks else None,
                            "k_first_alarm_p90": float(np.quantile(ks, 0.9)) if ks else None}
        r["ramp"] = ramp
        res[mode] = r
        print(mode, json.dumps(r), flush=True)
    return res


def main():
    a = part_a()
    b = part_b()
    th1 = json.load(open(os.path.join(ROOT, "results/uconn_spoof.json")))
    thV1, thV01 = 1e3 * th1["0.01"]["thresholds"]["self"][0], 1e3 * th1["0.001"]["thresholds"]["self"][0]
    L = ["# Experiment 4e: the caveats of the spoofing study (4d)", "", "experiments/uconn/spoof_followup.py", "",
         "## A. Synthesised against simulated attack voltage (P3 simulator, PyBaMM)", "",
         f"Simulated cells with a usable window: {a[['policy', 'variant']].drop_duplicates().shape[0]}; "
         f"R0 at 0.2 s median {a['R0_0.2s'].median():.4f}, at 1 s {a['R0_1s'].median():.4f} (ohm-equivalent per C-rate unit).", ""]
    g = a.groupby("k").agg(true=("dV_true_mV", "median"), syn_1s=("dV_syn_1.0s_mV", "median"),
                           syn_02s=("dV_syn_0.2s_mV", "median"), syn_noR0=("dV_syn_noR0_mV", "median"))
    for col in ("dV_syn_1.0s_mV", "dV_syn_0.2s_mV", "dV_syn_noR0_mV"):
        a["ratio_" + col] = a[col] / a.dV_true_mV
    g2 = a.groupby("k")[["ratio_dV_syn_1.0s_mV", "ratio_dV_syn_0.2s_mV", "ratio_dV_syn_noR0_mV"]].quantile([0.1, 0.5, 0.9]).unstack()
    L += ["Mean voltage shift over the window, median over cells (mV):", "", g.round(2).to_markdown(), "",
          "Synthesised / simulated shift per cell (10 %, 50 %, 90 % quantiles):", "", g2.round(3).to_markdown(), "",
          f"SELF voltage feature on the simulator (true shift) above the 4d thresholds ({thV1:.2f} mV at 1 %, {thV01:.2f} mV at 0.1 %):", ""]
    det = a.groupby("k").dV_true_mV.agg(at_1pct=lambda s: 100 * np.mean(s > thV1), at_01pct=lambda s: 100 * np.mean(s > thV01), n="size")
    L += [det.round(1).to_markdown(), ""]
    L += ["## B. Persistent and slow attacks on the UConn charges", ""]
    for mode, r in b.items():
        L += [f"### Reference: {mode}", "",
              f"Thresholds (calibration cells, 1 %): thV {r['thV_mV']:.2f} mV, thq {r['thq_pct']:.2f} %. "
              f"Test cells: false alarms {r['false_alarm_pct']:.2f} %, longest run of consecutive false alarms {r['longest_false_alarm_run']}.", "",
              f"Persistent attack ({PERSIST} charges; per cent of onsets / attacked charges):", "",
              pd.DataFrame(r["persistent"]).T.round(1).to_markdown(), "",
              "Slow ramp to k = 1.08 (k at the first alarm):", "", pd.DataFrame(r["ramp"]).T.round(4).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_SPOOF_FOLLOWUP.md"), "w").write("\n".join(L) + "\n")
    json.dump({"A": a.to_dict("records"), "B": b}, open(os.path.join(ROOT, "results/uconn_spoof_followup.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
