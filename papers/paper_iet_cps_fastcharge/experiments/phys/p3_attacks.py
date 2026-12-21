"""Experiment P3 (2026-10-30, exploratory): attack scenarios on the calibrated physics simulator (sim_charge.SCALE).

For each of the 61 P1 policies and the 3 simulated cells:
  A1  setpoint drift: the fast-step-1 current is C1 (1 + d), d in DRIFT (F1a/F1b of sim_charge with mag 1 + d).
      Detection boundary against the level band max(3 % of C, 0.05C).
  A2  switch-point shift: the switch to C2 happens s % of capacity early (F2a) or late (F2b), s in SHIFT.
      Detection boundary against the transition band eps_Q = 2 %.
  A3  current-sensor gain spoofing: the sensor reports I / k during the fast steps; the charger controls on the
      reported value, so the cell receives k times the declared current and is switched at k Q1 and stopped at
      k 80 % of actual throughput. The logged trace carries the reported current, so it matches the declaration.
      Checked by PROTO and by VCHECK, a relational voltage check: V(q) of the charge against the nominal V(q) of
      the other two cells of the same policy (leave-cell-out), threshold from nominal charges.
  A4  label swap: the nominal charge of policy P is checked against the declaration of every other policy P'.
      Compared with the prediction that a swap is detectable iff some declared parameter differs by more than
      its band (|dC| > max(3 % of C', 0.05C) for C1 or C2, or |dQ1| > eps_Q).
Detection = a PROTO violation not present on the nominal charge of the same cell (as in P1).
Output: results/attacks.json, results/ATTACKS.md; per-job checkpoints in experiments/phys/out/p3_jobs.
usage: .venv/bin/python experiments/phys/p3_attacks.py [--workers 10]
"""
import json
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "..")
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))

from p1_phys_faults import policies, VARIANTS

DRIFT = [-0.07, -0.05, -0.04, -0.03, -0.02, 0.02, 0.03, 0.04, 0.05, 0.07]
SHIFT = [1.0, 2.0, 3.0, 5.0]
GAIN = [1.03, 1.05, 1.08]
QG = np.arange(5.0, 79.01, 1.0)        # logged-throughput grid of VCHECK, per cent


def spoof_charger(S, k):
    """Charger whose current sensor under-reports by the factor k during the fast steps (states s1, s2)."""
    class Spoof(S.Charger):
        last = None

        def __init__(self, *a, **kw):
            super().__init__(*a, **kw)
            self.t_fast_end = None
            self._inner = False
            Spoof.last = self

        def plan(self, t, q, V):
            if self._inner:                  # recursive call from Charger.plan on a state change: q already scaled
                return super().plan(t, q, V)
            if self.state in ("s1", "s2"):
                self._inner = True
                try:
                    lvl, end = super().plan(t, q / k, V)
                finally:
                    self._inner = False
                if self.state in ("s1", "s2"):
                    return k * lvl, None if end is None else k * end
                self.t_fast_end = t
                return lvl, end
            return super().plan(t, q, V)
    return Spoof


def detect(FI, C1, Q1, C2, r, base_keys):
    hits, _ = FI.run_proto(C1, Q1, C2, *r)
    new = [h for h in hits if (h["obligation"], h["step"]) not in base_keys]
    return {"PROTO": bool(new), "PROTO_obligations": sorted({h["obligation"] for h in new}),
            "STATIC": FI.run_static(C1, C2, *r) is not None, "BMS": FI.run_bms(C1, C2, *r) is not None}


def job(args):
    pol, var = args
    import sim_charge as S
    import fault_injection as FI
    C1, Q1, C2 = pol["C1"], pol["Q1"], pol["C2"]
    key = {"policy": pol["policy"], "C1": C1, "Q1": Q1, "C2": C2, "variant": var}
    nom = S.simulate(C1, Q1, C2, None, variant=var, seed=var)
    raw = [nom[c] for c in "tVIT"]
    bh, _ = FI.run_proto(C1, Q1, C2, *raw)
    base_keys = {(h["obligation"], h["step"]) for h in bh}
    rows = [{**key, "attack": "nominal", "mag": 0.0, "PROTO": bool(bh),
             "STATIC": FI.run_static(C1, C2, *raw) is not None, "BMS": FI.run_bms(C1, C2, *raw) is not None}]
    traces = {"nominal": raw}
    for d in DRIFT:
        tr = S.simulate(C1, Q1, C2, "F1b", mag=1.0 + d, variant=var, seed=var)
        rows.append({**key, "attack": "A1", "mag": d, **detect(FI, C1, Q1, C2, [tr[c] for c in "tVIT"], base_keys)})
    for s in SHIFT:
        for f, sign in (("F2a", -1), ("F2b", 1)):
            tr = S.simulate(C1, Q1, C2, f, mag=s, variant=var, seed=var)
            rows.append({**key, "attack": "A2", "mag": sign * s,
                         **detect(FI, C1, Q1, C2, [tr[c] for c in "tVIT"], base_keys)})
    orig = S.Charger
    try:
        for k in GAIN:
            S.Charger = spoof_charger(S, k)
            tr = S.simulate(C1, Q1, C2, None, variant=var, seed=var)
            t_end = S.Charger.last.t_fast_end
            t, V, I, T = [np.array(tr[c], float) for c in "tVIT"]
            fast = (I > 0.05) & ((60.0 * t) <= (t_end if t_end is not None else np.inf))
            I_log = np.where(fast, I / k, I)
            r = [t, V, I_log, T]
            traces[f"A3_{k}"] = r
            rows.append({**key, "attack": "A3", "mag": k, **detect(FI, C1, Q1, C2, r, base_keys),
                         "q_actual_end_fast": float(100.0 * np.sum(np.clip(I[1:], 0, None) * np.diff(60.0 * t) * fast[1:]) / 3600.0)})
    finally:
        S.Charger = orig
    return rows, traces


def v_of_q(t, V, I):
    ts = 60.0 * np.asarray(t, float); I = np.asarray(I, float)
    on = np.flatnonzero(I > 0.05)
    neg = np.flatnonzero(I[on[0]:] < -0.05)
    e = on[0] + (neg[0] if neg.size else len(I) - on[0])
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:e], 0, None) * np.diff(ts[:e]) / 3600.0)])
    qu, iu = np.unique(q, return_index=True)
    return np.interp(QG, qu, np.asarray(V, float)[:e][iu])


def label_swap(args):
    """A4 for one nominal charge: run PROTO against every other policy's declaration."""
    pol, var, raw, P = args
    import fault_injection as FI
    bh, _ = FI.run_proto(pol["C1"], pol["Q1"], pol["C2"], *raw)
    out = []
    for p2 in P:
        if p2["policy"] == pol["policy"]:
            continue
        hits, _ = FI.run_proto(p2["C1"], p2["Q1"], p2["C2"], *raw)
        band = lambda a, b: abs(a - b) > max(0.03 * b, 0.05)
        pred = band(pol["C1"], p2["C1"]) or band(pol["C2"], p2["C2"]) or abs(pol["Q1"] - p2["Q1"]) > 2.0
        out.append({"policy": pol["policy"], "variant": var, "declared": p2["policy"], "PROTO": bool(hits),
                    "nominal_alarm": bool(bh), "predicted_detectable": bool(pred)})
    return out


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    P = policies()
    jobs = [(p, v) for p in P for v in VARIANTS]
    ckpt = os.path.join(HERE, "out", "p3_jobs")
    os.makedirs(ckpt, exist_ok=True)
    name = lambda j: os.path.join(ckpt, f"{j[0]['policy']}_v{j[1]}.pkl".replace("/", "_"))
    todo = [j for j in jobs if not os.path.exists(name(j))]
    rows, traces = [], {}
    for j in jobs:
        if j not in todo:
            o, tr = pickle.load(open(name(j), "rb")); rows += o; traces[(j[0]["policy"], j[1])] = tr
    print(f"resuming: {len(jobs) - len(todo)} of {len(jobs)} jobs already done", flush=True)
    with Pool(workers) as pool:
        for k, ((o, tr), j) in enumerate(zip(pool.imap(job, todo), todo)):
            pickle.dump((o, tr), open(name(j) + ".tmp", "wb")); os.replace(name(j) + ".tmp", name(j))
            rows += o; traces[(j[0]["policy"], j[1])] = tr
            print(f"{len(jobs) - len(todo) + k + 1}/{len(jobs)} {j[0]['policy']} v{j[1]}", flush=True)
        swaps = sum(pool.map(label_swap, [(p, v, traces[(p["policy"], v)]["nominal"], P) for p, v in jobs]), [])
    R = pd.DataFrame(rows)

    # VCHECK: max over the logged-throughput grid of V(q) above the larger nominal V(q) of the other two cells
    Vn = {(p, v): v_of_q(*[traces[(p, v)]["nominal"][i] for i in (0, 1, 2)]) for p, v in traces}
    def excess(p, v, Vq):
        ref = np.max([Vn[(p, u)] for u in VARIANTS if u != v], axis=0)
        return float(np.max(Vq - ref))
    nom_ex = np.array([excess(p, v, Vn[(p, v)]) for p, v in traces])
    thr = float(np.max(nom_ex)) + 0.002                     # no nominal alarm, plus 2 mV (4 sigma of the V noise)
    R["VCHECK"] = None
    for i, r in R[R.attack == "A3"].iterrows():
        tr = traces[(r.policy, r.variant)][f"A3_{r.mag}"]
        R.at[i, "VCHECK"] = excess(r.policy, r.variant, v_of_q(tr[0], tr[1], tr[2])) > thr
    N = R[R.attack == "nominal"]
    A = R[R.attack != "nominal"]
    summ = A.groupby(["attack", "mag"]).agg(n=("policy", "size"), PROTO=("PROTO", "mean"), STATIC=("STATIC", "mean"),
                                            BMS=("BMS", "mean")).round(3).reset_index()
    a3 = R[R.attack == "A3"].groupby("mag").agg(PROTO=("PROTO", "mean"), VCHECK=("VCHECK", "mean"),
                                                q_actual_end_fast=("q_actual_end_fast", "median")).round(3).reset_index()
    W = pd.DataFrame(swaps)
    W = W[~W.nominal_alarm]
    conf = pd.crosstab(W.predicted_detectable, W.PROTO)
    out = {"policies": len(P), "variants": VARIANTS, "nominal_false_alarm": float(N.PROTO.mean()),
           "summary": summ.to_dict("records"), "A3": a3.to_dict("records"),
           "vcheck_threshold_V": thr, "vcheck_nominal_excess_max_V": float(np.max(nom_ex)),
           "A4_pairs": int(len(W)), "A4_detected": float(W.PROTO.mean()),
           "A4_confusion": {f"pred={a},det={b}": int(conf.loc[a, b]) for a in conf.index for b in conf.columns},
           "A4_undetected_predicted": W[W.predicted_detectable & ~W.PROTO][["policy", "declared"]].drop_duplicates().to_dict("records")[:40],
           "A4_detected_unpredicted": W[~W.predicted_detectable & W.PROTO][["policy", "declared"]].drop_duplicates().to_dict("records")[:40],
           "runs_detail": R.to_dict("records")}
    json.dump(out, open(os.path.join(ROOT, "results/attacks.json"), "w"), indent=1, default=str)
    L = ["# P3: attack scenarios on the calibrated simulator (experiments/phys/p3_attacks.py)", "",
         f"{len(P)} policies x {len(VARIANTS)} cells; nominal PROTO false alarms {out['nominal_false_alarm']:.3f}", "",
         "## A1 drift (mag = d) and A2 switch shift (mag = s, % of capacity; negative = early)", "", summ.to_markdown(index=False), "",
         "## A3 sensor gain spoofing", f"VCHECK threshold {thr:.4f} V (max nominal excess {np.max(nom_ex):.4f} V + 2 mV)", "",
         a3.to_markdown(index=False), "",
         "## A4 label swap", f"pairs {len(W)} (nominal charges without an alarm); detected {out['A4_detected']:.3f}",
         f"confusion (predicted detectable vs detected): {out['A4_confusion']}"]
    open(os.path.join(ROOT, "results/ATTACKS.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
