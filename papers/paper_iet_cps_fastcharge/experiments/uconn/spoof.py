"""Experiment 4d (2026-10-30, exploratory): current-sensor gain spoofing (P3 attack A3) on recorded UConn charges.

Attack (as A3): the current sensor reports I / k; the charger regulates the reported current, so the cell receives
k C while the log shows C. The protocol monitor sees a conforming charge (P3: PROTO 0-1.6 %). The charge throughput
q (per cent of 1.2 Ah, integrated from the reported current) under-counts the true throughput by k.

Synthesised attacked CC phase from a recorded nominal charge (same cell, same charge): at reported throughput q the
cell is at true throughput k q, so V_att(q) = V_nom(k q) + R0 C (k - 1) until V_att reaches 3.59 V (CV entry).
R0 is the cell's instantaneous resistance at the start of the charge (voltage step over the first sample / C).
Conservative: the extra polarisation of the higher current is ignored (variant "no R0" ignores the ohmic term too).

Detectors (one-sided; the attack raises V(q) and lowers the throughput at CV entry):
  SELF   the charge against the median of the same cell's previous N_REF unattacked charges (causal):
         fV = mean over q in [Q_LO, q_common] of V(q) - Vref(q);  fq = q_lim / q_lim_ref - 1
  FLEET  the same features against the median of the other cells of the group in the same 5-day file (P3 VCHECK analogue)
Alarm: fV > thV or fq < -thq. Thresholds from the calibration cells (lowest-numbered cell of each group), each
feature at half the target false-alarm rate (1 % and 0.1 %); evaluated on the other cells.
Groups: non-derating one-step groups present on disk (G19 deleted); first-life charges; last charge of a file excluded.
Attacked charges: every 5th test charge, k in K.

Output: results/uconn_spoof.json, results/UCONN_SPOOF.md; per-file curves in experiments/uconn/out_spoof/.
usage: .venv/bin/python experiments/uconn/spoof.py [--workers 10]
"""
import json
import os
import pickle
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import one_step as O

OUT = os.path.join(HERE, "out_spoof")
ROOT = os.path.join(HERE, "..", "..")
QG = np.arange(0.5, 100.0, 0.25)       # reported throughput grid, per cent of 1.2 Ah
Q_LO = 5.0
N_REF = 10
K = [1.02, 1.03, 1.05, 1.08]
EVERY = 5
GROUPS = ["G1", "G2", "G3", "G4", "G5", "G16", "G17", "G23"]


def curve(ts, V, I):
    """V on the reported-throughput grid over the CC phase (NaN after CV entry), q at CV entry, R0."""
    q = np.concatenate([[0.0], np.cumsum(100.0 * np.clip(I[1:], 0, None) * np.diff(ts) / 3600.0 / O.C_NOM)])
    lim = int(np.argmax(V >= O.VLIM)) if (V >= O.VLIM).any() else len(V) - 1
    if lim < 20:
        return None
    v = np.interp(QG, q[:lim + 1], V[:lim + 1], right=np.nan)
    v[QG > q[lim]] = np.nan
    return v.astype(np.float32), float(q[lim])


def job(a):
    g, c, n, src, member = a
    path = os.path.join(OUT, f"{c}_{n}.pkl")
    if os.path.exists(path):
        return pickle.load(open(path, "rb"))
    ts, V, I, phase = O.load(src, member)
    rows = []
    if phase == "First life":
        cs = O.charges(ts, V, I)
        for k, (i, j) in enumerate(cs[:-1]):                     # last charge of the file is cut off for the RPT
            r = curve(ts[i:j], V[i:j], I[i:j])
            if r is None or i == 0 or abs(I[i - 1]) > O.I_ON:
                continue
            R0 = (V[i] - V[i - 1]) / I[i] if I[i] > 0.5 else np.nan
            rows.append({"group": g, "cell": c, "file": n, "k": k, "start": float(ts[i]), "C": float(np.median(I[i + 1:i + 30])),
                         "v": r[0], "qlim": r[1], "R0": float(R0)})
    pickle.dump(rows, open(path, "wb"))
    return rows


def attack(v, qlim, C, R0, k, ohmic=True):
    """Attacked CC curve on the reported grid and its CV-entry throughput."""
    va = np.interp(k * QG, QG, np.nan_to_num(v, nan=9.0), right=9.0) + (R0 * C * (k - 1) if ohmic else 0.0)
    va[k * QG > qlim] = 9.0                                       # beyond the nominal CV entry the cell is in CV
    hit = np.flatnonzero(va >= O.VLIM)
    ql = QG[hit[0]] if hit.size else qlim / k
    va[QG >= ql] = np.nan
    return va.astype(np.float32), float(min(ql, qlim / k))


def feats(v, ql, vref, qref):
    m = (QG >= Q_LO) & np.isfinite(v) & np.isfinite(vref)
    if m.sum() < 10:
        return np.nan, np.nan
    return float(np.mean(v[m] - vref[m])), ql / qref - 1.0


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 10
    os.makedirs(OUT, exist_ok=True)
    fl = [r for r in O.files() if r[0] in GROUPS]
    with Pool(workers) as p:
        rows = [x for y in p.imap_unordered(job, fl) for x in y]
    d = pd.DataFrame(rows).sort_values(["cell", "start"]).reset_index(drop=True)
    d = d[d.R0.notna()]
    print(f"{len(d)} charges, {d.cell.nunique()} cells", flush=True)
    calib = {g: sorted(d[d.group == g].cell.unique(), key=lambda c: int(c.split("C")[-1]))[0] for g in GROUPS}
    d["calib"] = [calib[g] == c for g, c in zip(d.group, d.cell)]
    # fleet reference: median curve of the other cells of the group in the same file
    fleet = {}
    for (g, n), x in d.groupby(["group", "file"]):
        for c in x.cell.unique():
            o = x[x.cell != c]
            if len(o):
                fleet[(c, n)] = (np.nanmedian(np.stack(o.v.values), axis=0), float(np.median(o.qlim)))
    out = []
    for c, x in d.groupby("cell"):
        V, Q = np.stack(x.v.values), x.qlim.values
        for idx in range(N_REF, len(x)):
            r = x.iloc[idx]
            vref, qref = np.nanmedian(V[idx - N_REF:idx], axis=0), float(np.median(Q[idx - N_REF:idx]))
            fr = fleet.get((c, r.file))
            cases = [("none", 1.0, r.v, r.qlim)]
            if not r.calib and idx % EVERY == 0:
                for k in K:
                    for ohm in (True, False):
                        va, qa = attack(r.v, r.qlim, r.C, r.R0, k, ohm)
                        cases.append((f"k{k}" + ("" if ohm else "_noR0"), k, va, qa))
            for name, k, v, ql in cases:
                sV, sq = feats(v, ql, vref, qref)
                fV, fq = feats(v, ql, *fr) if fr else (np.nan, np.nan)
                out.append({"group": r.group, "cell": c, "calib": r.calib, "case": name, "self_V": sV, "self_q": sq,
                            "fleet_V": fV, "fleet_q": fq, "R0": r.R0})
    f = pd.DataFrame(out)
    nom_cal = f[(f.case == "none") & f.calib]
    L = ["# Experiment 4d: current-sensor gain spoofing on recorded UConn charges", "",
         "experiments/uconn/spoof.py; groups " + ", ".join(GROUPS) + f"; reference N = {N_REF} previous charges (SELF) "
         "or the other cells of the group in the same file (FLEET).", "",
         f"Charges: {len(d)} first-life charges, {d.cell.nunique()} cells; calibration cells: {', '.join(calib.values())}.",
         f"R0 (instantaneous, ohm): median {d.R0.median():.4f}, IQR {d.R0.quantile(0.25):.4f}-{d.R0.quantile(0.75):.4f}.", "",
         "Natural spread on unattacked charges (calibration cells), per cent quantiles:", ""]
    L += [nom_cal[["self_V", "self_q", "fleet_V", "fleet_q"]].quantile([0.005, 0.05, 0.5, 0.95, 0.995]).round(5).to_markdown(), ""]
    res = {}
    for fa in (0.01, 0.001):
        th = {}
        for det in ("self", "fleet"):
            thV = float(nom_cal[f"{det}_V"].quantile(1 - fa / 2))
            thq = float(-nom_cal[f"{det}_q"].quantile(fa / 2))
            th[det] = (thV, thq)
        tab = []
        test = f[~f.calib]
        for case, x in test.groupby("case"):
            row = {"case": case, "n": len(x)}
            for det in ("self", "fleet"):
                thV, thq = th[det]
                aV, aq = x[f"{det}_V"] > thV, x[f"{det}_q"] < -thq
                row[f"{det}_V"], row[f"{det}_q"], row[f"{det}_any"] = aV.mean(), aq.mean(), (aV | aq).mean()
            tab.append(row)
        t = pd.DataFrame(tab).set_index("case")
        res[str(fa)] = {"thresholds": th, "table": t.reset_index().to_dict("records")}
        L += [f"## Target false-alarm rate {100 * fa:g} % (thresholds from calibration cells)", "",
              f"SELF thV {th['self'][0] * 1000:.2f} mV, thq {100 * th['self'][1]:.2f} %; "
              f"FLEET thV {th['fleet'][0] * 1000:.2f} mV, thq {100 * th['fleet'][1]:.2f} %.", "",
              "Rate of alarms on the test cells ('none' = false alarms):", "", (100 * t.drop(columns="n")).round(2).assign(n=t.n).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_SPOOF.md"), "w").write("\n".join(L) + "\n")
    json.dump(res, open(os.path.join(ROOT, "results/uconn_spoof.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
