"""Experiment 4f (2026-10-30, exploratory): two fixes suggested by 4e (spoof_followup.py).

Part C, conservative synthesis. 4e showed on the simulator that R0 from the 1 s voltage step overstates the attack
shift (synthesised / simulated 1.35-1.47) and R0 from the 0.2 s step understates it (0.59-0.70). The 1 Hz UConn
data have no 0.2 s sample, so R0 is scaled by the simulator's median ratio R0(0.2 s) / R0(1 s) (R0_SCALE, read from
results/uconn_spoof_followup.json). The 4d detection (SELF, thresholds of 4d) is recomputed with this R0: a lower bound.

Part D, two time scales against slow ramps. SHORT: the previous N_REF charges (as 4d). LONG: the N_REF charges
ending LAG charges earlier. Alarm if either exceeds its threshold; each feature of each scale at a quarter of the
1 % target (calibration cells). Evaluated on the test cells: false alarms, persistent attacks (as 4e) and slow
ramps to k = 1.08 over 50 and 200 charges (k at the first alarm, attack runs start WARM charges before the onset).

Output: results/uconn_spoof_followup2.json, results/UCONN_SPOOF_FOLLOWUP2.md
usage: .venv/bin/python experiments/uconn/spoof_followup2.py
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
LAG = 200
WARM = LAG + S.N_REF + 20
FA = 0.01


def ref(V, Q, idx):
    return np.nanmedian(np.stack([V[j] for j in idx]), axis=0), float(np.median([Q[j] for j in idx]))


def run_two(x, th, gains):
    """Per charge: (short fV, short fq, long fV, long fq, alarm). th = (sV, sq, lV, lq) or None."""
    V0, Q0, C, R0 = np.stack(x.v.values), x.qlim.values, x.C.values, x.R0.values
    V, Q, out = [], [], []
    for i in range(len(x)):
        k = gains[i]
        v, ql = (V0[i], Q0[i]) if k == 1.0 else S.attack(V0[i], Q0[i], C[i], R0[i], k)
        V.append(v); Q.append(ql)
        if i < LAG + S.N_REF:
            out.append((np.nan,) * 4 + (False,))
            continue
        sV, sq = S.feats(v, ql, *ref(V, Q, range(i - S.N_REF, i)))
        lV, lq = S.feats(v, ql, *ref(V, Q, range(i - LAG - S.N_REF, i - LAG)))
        alarm = th is not None and (sV > th[0] or sq < -th[1] or lV > th[2] or lq < -th[3])
        out.append((sV, sq, lV, lq, alarm))
    return out


def part_c(scale):
    d = F.load_uconn()
    th = json.load(open(os.path.join(ROOT, "results/uconn_spoof.json")))
    rows = []
    for c, x in d[~d.calib].groupby("cell"):
        V, Q = np.stack(x.v.values), x.qlim.values
        for idx in range(S.N_REF, len(x), S.EVERY):
            r = x.iloc[idx]
            vref, qref = np.nanmedian(V[idx - S.N_REF:idx], axis=0), float(np.median(Q[idx - S.N_REF:idx]))
            for k in S.K:
                va, qa = S.attack(r.v, r.qlim, r.C, scale * r.R0, k)
                fV, fq = S.feats(va, qa, vref, qref)
                rows.append({"k": k, "fV": fV, "fq": fq})
    f = pd.DataFrame(rows)
    out = {}
    for fa in ("0.01", "0.001"):
        thV, thq = th[fa]["thresholds"]["self"]
        out[fa] = (100 * f.assign(a=(f.fV > thV) | (f.fq < -thq)).groupby("k").a.mean()).round(2).to_dict()
    return out, len(f) // len(S.K)


def part_d():
    d = F.load_uconn()
    cal = []
    for c, x in d[d.calib].groupby("cell"):
        cal += run_two(x, None, np.ones(len(x)))
    a = np.array([r[:4] for r in cal], float)
    q = FA / 4
    th = (float(np.nanquantile(a[:, 0], 1 - q)), float(-np.nanquantile(a[:, 1], q)),
          float(np.nanquantile(a[:, 2], 1 - q)), float(-np.nanquantile(a[:, 3], q)))
    test = d[~d.calib]
    fa, runs = [], []
    for c, x in test.groupby("cell"):
        o = run_two(x, th, np.ones(len(x)))
        fa += [r[4] for r in o if np.isfinite(r[0])]
        runs.append(F.longest_run([r[4] for r in o]))
    res = {"thresholds": {"short_V_mV": 1e3 * th[0], "short_q_pct": 100 * th[1], "long_V_mV": 1e3 * th[2], "long_q_pct": 100 * th[3]},
           "false_alarm_pct": 100 * float(np.mean(fa)), "longest_false_alarm_run": int(max(runs))}
    per = {}
    for k in S.K:
        first, during = [], []
        for c, x in test.groupby("cell"):
            n = len(x)
            for on0 in range(WARM, n - F.PERSIST - 20, 100):
                xs, on = x.iloc[on0 - WARM:on0 + F.PERSIST + 20], WARM
                g = np.ones(len(xs)); g[on:on + F.PERSIST] = k
                o = run_two(xs, th, g)
                seg = [r[4] for r in o[on:on + F.PERSIST] if np.isfinite(r[0])]
                if seg:
                    first.append(o[on][4]); during.append(float(np.mean(seg)))
        per[str(k)] = {"onsets": len(first), "first_charge_pct": 100 * float(np.mean(first)),
                       "during_pct": 100 * float(np.mean(during))}
    res["persistent"] = per
    ramp = {}
    for R in F.RAMPS:
        ks, missed = [], 0
        for c, x in test.groupby("cell"):
            n = len(x)
            for on0 in range(WARM, n - R - 31, 300):
                xs, on = x.iloc[on0 - WARM:on0 + R + 31], WARM
                g = np.ones(len(xs))
                g[on:on + R] = 1.0 + 0.08 * np.arange(1, R + 1) / R
                g[on + R:] = 1.08
                o = run_two(xs, th, g)
                hit = [i for i in range(on, len(xs)) if o[i][4]]
                if hit:
                    ks.append(g[hit[0]])
                else:
                    missed += 1
        ramp[str(R)] = {"ramps": len(ks) + missed, "missed": missed,
                        "k_first_alarm_median": float(np.median(ks)) if ks else None,
                        "k_first_alarm_p90": float(np.quantile(ks, 0.9)) if ks else None}
    res["ramp"] = ramp
    return res


def main():
    a = pd.DataFrame(json.load(open(os.path.join(ROOT, "results/uconn_spoof_followup.json")))["A"])
    scale = float((a["R0_0.2s"] / a["R0_1s"]).median())
    c, n = part_c(scale)
    print("C", scale, c, flush=True)
    dres = part_d()
    print("D", json.dumps(dres), flush=True)
    L = ["# Experiment 4f: conservative synthesis and two time scales", "", "experiments/uconn/spoof_followup2.py", "",
         f"## C. 4d detection with R0 scaled by {scale:.3f} (simulator median R0(0.2 s) / R0(1 s); lower bound)", "",
         f"Attacked test charges per gain: {n}. Thresholds of 4d (SELF).", "",
         pd.DataFrame(c).rename(columns={"0.01": "at 1 % FA", "0.001": "at 0.1 % FA"}).to_markdown(), "",
         f"## D. Two time scales (short: previous {S.N_REF}; long: {S.N_REF} charges ending {LAG} earlier)", "",
         "Thresholds: " + ", ".join(f"{k} {v:.2f}" for k, v in dres["thresholds"].items()) + ".",
         f"Test cells: false alarms {dres['false_alarm_pct']:.2f} %, longest run of consecutive false alarms {dres['longest_false_alarm_run']}.", "",
         "Persistent attack (30 charges):", "", pd.DataFrame(dres["persistent"]).T.round(1).to_markdown(), "",
         "Slow ramp to k = 1.08:", "", pd.DataFrame(dres["ramp"]).T.round(4).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_SPOOF_FOLLOWUP2.md"), "w").write("\n".join(L) + "\n")
    json.dump({"R0_scale": scale, "C": c, "D": dres}, open(os.path.join(ROOT, "results/uconn_spoof_followup2.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
