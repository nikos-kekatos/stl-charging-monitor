"""Attia et al. 2020 validation batch (2019-01-24, "batch9"): per-cell features, cohort flags and
protocol measurements. Reads the raw .mat (channel_id, barcode, summary, Qc) and the npz files
written by preprocess.py with PREPROC_OUT=data/processed_attia.

Writes, under data/processed_attia/:
  attia_features.csv       one row per cell (policy, CC1..CC4, switch points, life, flags)
  attia_switch_points.csv  one row per (cell, sampled cycle, boundary): measured Qc at the current dip
  attia_limit_contact.csv  one row per cell: first cycle with V >= 3.599 V inside the fast steps

Cycle numbering: the Attia file has no empty first record, so raw record j is summary cycle j+1.
Fast-step contact is computed from the raw file (needs Qc). All columns named *cycle* below use the summary numbering (1-based); npz cycle_no = cycle - 1.

usage: .venv/bin/python experiments/attia_features.py
"""
import csv
import os
import re

import h5py
import numpy as np

from preprocess import dedupe

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
RAW = os.path.join(ROOT, "data/raw/2019-01-24_batchdata_updated_struct_errorcorrect.mat")
OUT = os.path.join(ROOT, "data/processed_attia")
BATCH = "2019-01-24"
QNOM = 1.1                      # Ah, nominal capacity
SWITCH_PCT = (20, 40, 60, 80)   # declared switch points, % of QNOM
VLIM = 3.599                    # V; the clamp reads 3.600
POL = re.compile(r"^([\d.]+)-([\d.]+)-([\d.]+)-([\d.]+)$")

# Cohort notes from the data.matr.io batch page (via ../paper_stl_charging/lit/SECOND_DATASET_2026-11-16.md)
NOTE_FAILED = {"46": "failed", "5": "restarted (no valid start)"}
NOTE_ARBIN = {"45", "48"}
NOTE_ANOM = {"12"}


def mcos_strings(f):
    """MATLAB string objects in a v7.3 file: object id k is #subsystem#/MCOS cell k+1.
    Each is a uint64 array [1, ndims, dims..., nchars, packed UTF-16LE]."""
    refs = np.asarray(f["#subsystem#"]["MCOS"]).ravel()
    out = {}
    for k in range(2, len(refs)):
        w = np.asarray(f[refs[k]])
        if w.dtype != np.uint64:
            continue
        w = w.ravel()
        nd = int(w[1]); n = int(w[2 + nd])
        out[k - 1] = w[3 + nd:].astype("<u8").tobytes().decode("utf-16-le")[:n]
    return out


def string_field(f, ref, strings):
    d = np.asarray(f[ref]).ravel()   # [0xDD000000, 2, 1, 1, object_id, class_id]
    return strings[int(d[4])]


def drop_t_glitches(t, *sig):
    """Drop samples whose time stamp falls below the running maximum (single-sample glitches with
    t of about -1e3 to -4e4 min occur in ~1.4 % of Attia cycles; the npz files keep them)."""
    keep = t >= np.maximum.accumulate(t)
    return (t[keep],) + tuple(x[keep] for x in sig)


def throughput(t, I):
    """Charge throughput in Ah from the current (C-rate x QNOM), trapezoid rule, charge only."""
    return np.r_[0, np.cumsum(np.clip(0.5 * (I[1:] + I[:-1]), 0, None) * np.clip(np.diff(t), 0, None))] / 60 * QNOM


QSW = np.array(SWITCH_PCT) / 100 * QNOM   # 0.22, 0.44, 0.66, 0.88 Ah
QEND = QSW[3] - 0.002                      # fast phase: throughput below 0.878 Ah


def fast_contact(t, V, I, Qc, cc):
    """Per fast step: number of samples on the 3.6 V clamp with the current below the commanded
    level (I < 0.97 CC_k): the cycler is derating, not running the declared CC step.
    Steps are assigned by the cycler's own charge counter Qc (the integral of the logged current
    overestimates Qc by up to ~10 % in aged cycles, see ATTIA_NOTES.md)."""
    neg = np.where(I < -0.1)[0]
    ce = neg[0] if neg.size else I.size
    t, V, I, Qc = t[:ce], V[:ce], I[:ce], Qc[:ce]
    m = (Qc < QEND) & (I > 0.15)
    st = np.searchsorted(QSW[:3], Qc, side="right")
    der = m & (V >= VLIM) & (I < 0.97 * np.asarray(cc)[np.minimum(st, 3)])
    return np.bincount(st[der], minlength=4)[:4]


def main():
    f = h5py.File(RAW, "r")
    b = f["batch"]
    strings = mcos_strings(f)
    ncell = b["summary"].shape[0]
    feats, sw_rows, lim_rows = [], [], []
    for c in range(ncell):
        pol = "".join(chr(x) for x in np.asarray(f[b["policy_readable"][c, 0]]).ravel())
        ch = string_field(f, b["channel_id"][c, 0], strings)
        bc = string_field(f, b["barcode"][c, 0], strings)
        L = int(np.asarray(f[b["cycle_life"][c, 0]]).ravel()[0])
        cc = [float(x) for x in POL.match(pol).groups()]
        cc4_formula = 0.2 / (1 / 6 - 0.2 / cc[0] - 0.2 / cc[1] - 0.2 / cc[2])
        s = f[b["summary"][c, 0]]
        Qd = np.asarray(s["QDischarge"]).ravel()
        cyc = np.asarray(s["cycle"]).ravel().astype(int)
        below = np.where(Qd[1:] < 0.88)[0]
        first_below = int(cyc[below[0] + 1]) if below.size else -1
        # single-cycle capacity dips (> 30 mAh down and back within one cycle) before end of life
        d = np.diff(Qd)
        one = [int(cyc[i + 1]) for i in range(1, min(L, Qd.size) - 2)
               if d[i] < -0.03 and d[i + 1] > 0.03]

        z = np.load(os.path.join(OUT, BATCH, f"cell{c:03d}.npz"))
        t, V, I, T, o, cn = z["t"], z["V"], z["I"], z["T"], z["offsets"], z["cycle_no"]
        nrec = len(cn)

        # thermocouple: per-cycle peak T during charge (t < 16 min), 20-cycle block medians up to L
        pk = np.array([T[o[j]:o[j + 1]][t[o[j]:o[j + 1]] < 16].max() for j in range(min(L, nrec))])
        rise = np.array([np.ptp(T[o[j]:o[j + 1]][t[o[j]:o[j + 1]] < 16]) for j in range(min(L, nrec))])
        blocks = np.array([np.median(pk[i:i + 20]) for i in range(0, len(pk) - 19, 20)])
        drop = float(-np.diff(blocks).min()) if blocks.size > 1 else 0.0

        # fast-step limit contact (clamp + derating), every cycle up to L
        hist, first_step = [], []
        cr = f[b["cycles"][c, 0]]
        for j in range(min(L, nrec)):
            raw = [np.asarray(f[cr[n][j, 0]]).ravel() for n in ("t", "V", "I", "Qc")]
            n = fast_contact(*drop_t_glitches(*dedupe(*raw)), cc)
            hist.append(n.sum() >= 3)
            first_step.append(f"CC{int(np.argmax(n > 0)) + 1}" if n.sum() >= 3 else "")
        h = np.array(hist)
        first_lim = int(np.argmax(h)) + 1 if h.any() else -1
        run5 = next((j + 1 for j in range(len(h) - 4) if h[j:j + 5].all()), -1)
        always = next((j + 1 for j in range(len(h)) if h[j:].all()), -1)
        lim_rows.append(dict(cell=c, channel_id=ch, policy=pol, cycle_life=L,
                             first_contact_cycle=first_lim,
                             first_contact_step=first_step[first_lim - 1] if first_lim > 0 else "",
                             first_run5_cycle=run5, contact_every_cycle_from=always,
                             n_cycles_with_contact=int(h.sum()),
                             frac_cycles_with_contact=round(float(h.mean()), 3),
                             frac_life_first=round(first_lim / L, 3) if first_lim > 0 else "",
                             frac_life_run5=round(run5 / L, 3) if run5 > 0 else "",
                             contact_step_at_eol=first_step[-1]))

        # switch points and sampling, sampled cycles from the raw file (Qc is the cycler's counter)
        samp = sorted(set([2, 10] + list(range(100, L, 100)) + [L - 1]))
        for j in samp:
            tt, II, QQ, VV = (np.asarray(f[cr[n][j, 0]]).ravel() for n in ("t", "I", "Qc", "V"))
            tt, VV, II, QQ = drop_t_glitches(*dedupe(tt, VV, II, QQ))
            q = throughput(tt, II)
            fast = (QQ < QEND) & (II > 0.15)
            neg = np.where(II < -0.1)[0]
            chg_end = neg[0] if neg.size else II.size       # charge part only (Qc is held in discharge)
            for k in range(4):
                w = np.where(np.abs(QQ[:chg_end] - QSW[k]) < 0.03)[0]
                m = w[np.argmin(II[w])]                    # dip (~0C) or first ramp sample
                nxt = cc[k + 1] if k < 3 else 1.0
                visible = II[m] < 0.9 * min(II[m - 1], nxt)
                stp = fast & (np.searchsorted(QSW[:3], QQ, side="right") == k)
                plat = stp & (II > 0.97 * cc[k])
                dt = np.diff(tt[plat]) * 60
                dt = dt[dt < 60]                           # gaps between plateau runs
                clamp = stp & (VV >= VLIM)
                sw_rows.append(dict(cell=c, policy=pol, cycle=j + 1, step=f"CC{k + 1}",
                                    declared_C=cc[k], next_C=nxt, equal_next=(nxt == cc[k]),
                                    declared_Q_Ah=round(QSW[k], 3),
                                    Qc_at_change_Ah=round(float(QQ[m]), 4),
                                    Qc_last_plateau_Ah=round(float(QQ[m - 1]), 4),
                                    q_int_at_change_Ah=round(float(q[m]), 4),
                                    I_at_change=round(float(II[m]), 3), change_visible=bool(visible),
                                    t_change_min=round(float(tt[m]), 3),
                                    median_I_plateau=round(float(np.median(II[plat])), 3) if plat.any() else "",
                                    median_dt_plateau_s=round(float(np.median(dt)), 3) if dt.size else "",
                                    median_dt_clamp_s=round(float(np.median(np.diff(tt[clamp]) * 60)), 3) if clamp.sum() > 2 else "",
                                    n_samples=int(stp.sum()), n_clamp=int(clamp.sum())))

        flags, excl = [], False
        if ch in NOTE_FAILED:
            flags.append("failed/restarted"); excl = True
        if ch in NOTE_ARBIN:
            flags.append("arbin_stop")
        if ch in NOTE_ANOM:
            flags.append("anomalous_prediction")
        if one:
            flags.append("capacity_dip_cycles=" + "/".join(map(str, one)))
        if drop > 3:
            flags.append(f"thermocouple_dropout(block_drop={drop:.1f}C)")
        if np.median(rise[5:]) < 0.5:
            flags.append("thermocouple_flat(median_charge_rise<0.5C)")
        ok = abs(cc[3] - cc4_formula) <= 0.0005 * max(1, cc[3]) + 0.001
        feats.append(dict(batch=BATCH, cell=c, channel_id=ch, barcode=bc, policy=pol,
                          CC1=cc[0], CC2=cc[1], CC3=cc[2], CC4=cc[3],
                          CC4_formula=round(cc4_formula, 4), cc4_formula_ok=ok,
                          S1=20, S2=40, S3=60, end_fast=80, cycle_life=L, n_cycles=nrec,
                          first_cycle_Qd_below_0p88=first_below,
                          median_peak_T_charge=round(float(np.median(pk)), 2),
                          median_T_rise_charge=round(float(np.median(rise[5:])), 2),
                          exclude=excl, flag=";".join(flags)))
        print(c, ch, pol, L, nrec, first_lim, run5, always, first_step[-1], ";".join(flags), flush=True)

    def dump(name, rows):
        with open(os.path.join(OUT, name), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    dump("attia_features.csv", feats)
    dump("attia_switch_points.csv", sw_rows)
    dump("attia_limit_contact.csv", lim_rows)
    present = {r["channel_id"] for r in feats}
    print("channels present:", sorted(present, key=int))
    print("channels 1-48 absent:", [str(i) for i in range(1, 49) if str(i) not in present])


if __name__ == "__main__":
    main()
