"""S3 band curve and interval semantics on every atom (steelman review r3: rubric MAJOR 2, internal critique A M2; 2026-11-16).

Same charges, edits and perturbations as experiments/s3_band.py (cycles 50, 300, 600; F1a/F1b 0.96-1.04, F2a/F2b
1.5-3 %; noise x3 seeds, ds2 x2 offsets, ds5), so every number is comparable with Table tab:s3.

Families (rules = the permissive rules of the band: two-sample, ramp exemption):
  band_s       the band with its widening scaled jointly by s: tau (TAU_REL = TAU_ABS = 0.01 s), V_S - V_P
               (VL_P = 3.5995 - 0.0095 s), the permissive hysteresis (DV_H = 0.002 + 0.013 s), the volt widening
               (VOLT_W = 0.001 s) and the throughput widening dq (DQ_ON = s, a multiplier of the per-sample dq);
               strict guard VL_S = 3.5995 and DV_S = 0.002 fixed; rules on. s = 1 is the paper's band.
  isym_k       interval semantics on every atom, guards included, for the S3 noise model (eta_V = 0.5 mV,
               eta_I = 0.3 % of I): a sample may be at the limit when V + k eta_V >= 3.5995 (VL_P = 3.5995 - k eta_V)
               and is at the limit when V - k eta_V >= 3.5995 (VL_S = 3.5995 + k eta_V); level and rise atoms carry
               the current interval (TAU_REL = 0.003 k, TAU_ABS = 0); the over-voltage atom the voltage interval
               (VOLT_W = k eta_V); hysteresis widths 0.002 V in both readings (the interval moves the thresholds);
               no rules, throughput bands at their nominal width (dq off).
  ical_k       as isym_k with the strict guard kept at VL_S = 3.5995 (below every constant-voltage sample of the
               development cycles): the interval acts on the permissive side of the guard only.
k and s are swept. A verdict is ok (sat or vac), viol or inc, as in s3_band.cls.
Metrics: s3_margin.metrics. Cell-clustered 95 % intervals: 1,000 bootstrap resamples of cells on the per-cell counts
(ratio of summed numerators to summed denominators); the same intervals are computed for the rows of Table tab:s3
(s3_band.csv.gz configurations, s3_margin.csv.gz margin 0.9, s3_interval.csv.gz interval k = 8 and clause margin k = 2).
Output: results/s3_band_curve.csv.gz (per charge and copy), results/s3_band_curve_points.csv, results/S3_BAND_CURVE.md,
        figures/risk_coverage.pdf (band curve with the margin, interval and clause-margin curves)
usage: F2B_EXACT=1 ../protocol_monitoring/.venv/bin/python experiments/s3_band_curve.py [--summary]
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M
import s3_band as B
import s3_margin as SM

ROOT = os.path.join(HERE, "..")
VS0, EV, EI = 3.5995, 0.0005, 0.003
TWO = dict(B.CONF["two_valued"], VL_S=VS0)
S_VALS = [0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0]
K_SYM = [0.5, 1.0, 2.0, 4.0]
K_CAL = [1.0, 2.0, 4.0, 8.0, 16.0]


def conf_band(s):
    return dict(TAU_REL=0.01 * s, TAU_ABS=0.01 * s, VL_S=VS0, VL_P=VS0 - 0.0095 * s, DV_H=0.002 + 0.013 * s, DV_S=0.002,
                VOLT_W=0.001 * s, DQ_ON=s, TWO_SAMPLE=True, RAMP_EXEMPT=True)


def conf_int(k, sym):
    return dict(TAU_REL=EI * k, TAU_ABS=0.0, VL_S=VS0 + (EV * k if sym else 0.0), VL_P=VS0 - EV * k, DV_H=0.002,
                DV_S=0.002, VOLT_W=EV * k, DQ_ON=False, TWO_SAMPLE=False, RAMP_EXEMPT=False)


CONFS = {f"band_s{s:g}": conf_band(s) for s in S_VALS}
CONFS.update({f"isym_k{k:g}": conf_int(k, True) for k in K_SYM})
CONFS.update({f"ical_k{k:g}": conf_int(k, False) for k in K_CAL})


def job(r):
    sys.path.insert(1, os.path.join(M.COMP, "experiments"))
    import fault_injection as FI
    z = np.load(os.path.join(M.COMP, "data/processed", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    A = {k: z[k] for k in "tVIT"}
    rows = []
    for n in B.CYCLES:
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [A[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        for f, mag in B.EDITS:
            if f is None:
                t, V, I = raw[0], raw[1], raw[2]
            else:
                try:
                    (t, V, I, _), _ = FI._inject(f, r["C1"], r["Q1"], r["C2"], *raw, mag=mag)
                except (IndexError, ValueError):
                    continue
            pert = [("orig", None)] + B.PERT
            copies = [(t, V, I)] + [B.perturb(t, V, I, kind, s) for kind, s in B.PERT]
            base = {"batch": r["batch"], "cell": r["cell"], "cycle": n, "fault": f or "none", "mag": mag}
            for cname, c in CONFS.items():
                for k, v in c.items():
                    setattr(M, k, v)
                for (kind, s), cp in zip(pert, copies):
                    res, _ = M.monitor_charge(*cp, r["C1"], r["Q1"], r["C2"])
                    if res is None:
                        continue
                    rows.append(dict(base, conf=cname, pert="orig" if kind == "orig" else f"{kind}{s}",
                                     verdict=res["verdict"]))
    return rows


# ---------------------------------------------------------------- per-cell counts and clustered intervals
KEY = ["batch", "cell", "cycle", "fault", "mag"]
NUM = {"noise_unedited_pct": ("nu_rev", "nu_conc"), "noise_edited_pct": ("ne_rev", "ne_conc"),
       "ds2_edited_pct": ("ds_rev", "ds_conc"), "changed_pct": ("nu_chg", "nu_conc"),
       "edited_conclusive_share": ("ed_conc", "ed_n"), "le_out_correct_of_conc_pct": ("le_ok", "le_conc")}


def cell_counts(O, P):
    """O: original rows (KEY, c, truth); P: perturbed rows (KEY, pert, cp). Per-cell numerators and denominators."""
    J = P.merge(O[KEY + ["c"]], on=KEY, how="inner")
    J["edited"] = J.fault != "none"
    J["kind"] = J.pert.str[:-1]
    J["flip"] = (J.c != "inc") & (J.cp != "inc") & (J.c != J.cp)
    J["conc"] = J.c != "inc"
    J["chg"] = J.conc & (J.cp != J.c)
    out = []
    for nm, kind, ed in (("nu", "noise", False), ("ne", "noise", True), ("ds", "ds2", True)):
        g = J[(J.kind == kind) & (J.edited == ed)].groupby(["batch", "cell"])
        d = pd.DataFrame({f"{nm}_rev": g.flip.sum(), f"{nm}_conc": g.conc.sum()})
        if nm == "nu":
            d["nu_chg"] = g.chg.sum()
        out.append(d)
    E = O[O.fault != "none"].copy()
    g = E.groupby(["batch", "cell"])
    out.append(pd.DataFrame({"ed_conc": g.c.apply(lambda s: (s != "inc").sum()), "ed_n": g.c.size()}))
    base = O[O.fault == "none"].set_index(["batch", "cell", "cycle"]).c
    E["base"] = [base.get((b, c, n)) for b, c, n in zip(E.batch, E.cell, E.cycle)]
    E = E[(E.base == "ok") & (E.truth == "out") & (E.fault != "F2b")]
    g = E.groupby(["batch", "cell"])
    out.append(pd.DataFrame({"le_conc": g.c.apply(lambda s: (s != "inc").sum()), "le_ok": g.c.apply(lambda s: (s == "viol").sum())}))
    return pd.concat(out, axis=1).fillna(0)


def point_and_ci(C, nb=1000, seed=0):
    rng = np.random.default_rng(seed)
    X = C.to_numpy(float)
    cols = {c: i for i, c in enumerate(C.columns)}
    idx = rng.integers(0, len(X), size=(nb, len(X)))
    S = X[idx].sum(axis=1)                       # nb x ncols
    tot = X.sum(axis=0)
    res = {}
    for name, (a, b) in NUM.items():
        mult = 1.0 if name == "edited_conclusive_share" else 100.0
        res[name] = mult * tot[cols[a]] / max(tot[cols[b]], 1)
        r = mult * S[:, cols[a]] / np.clip(S[:, cols[b]], 1, None)
        res[name + "_lo"], res[name + "_hi"] = np.percentile(r, 2.5), np.percentile(r, 97.5)
    for c in ("nu_rev", "nu_conc", "ne_rev", "ne_conc", "ds_rev", "ds_conc", "le_ok", "le_conc"):
        res[c] = int(tot[cols[c]])
    return res


def truth_col(O):
    return ["none" if f == "none" else t for f, t in zip(O.fault, SM.truth_table(O.assign(mag=O.mag.replace(-1, np.nan))))]


def summarise():
    R = pd.read_csv(os.path.join(ROOT, "results/s3_band_curve.csv.gz"))
    R["mag"] = R.mag.fillna(-1)
    R["c"] = R.verdict.map(B.cls)
    O_all = R[R.pert == "orig"].copy()
    tr = O_all.drop_duplicates(KEY)[KEY].copy()
    tr["truth"] = truth_col(tr)
    O_all = O_all.merge(tr, on=KEY)
    rows = []
    for cname in CONFS:
        O = O_all[O_all.conf == cname]
        P = R[(R.conf == cname) & (R.pert != "orig")].rename(columns={"c": "cp"})
        d = point_and_ci(cell_counts(O, P))
        fam, val = cname.split("_")
        d.update(monitor=cname, family=fam, param=float(val[1:]))
        rows.append(d)
    # rows of Table tab:s3 with clustered intervals
    tab = []
    S = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
    S["mag"] = S.mag.fillna(-1)
    for cname in B.ORDER:
        g = S[S.conf == cname]
        O = g[g.pert == "noise0"].drop_duplicates(KEY).copy()
        O["c"] = O.orig.map(B.cls)
        O["truth"] = truth_col(O)
        P = g.assign(cp=g.pert_verdict.map(B.cls))
        d = point_and_ci(cell_counts(O, P))
        d.update(monitor=cname)
        tab.append(d)
    Mg = pd.read_csv(os.path.join(ROOT, "results/s3_margin.csv.gz"))
    Mg["mag"] = Mg.mag.fillna(-1)
    O = Mg[Mg.pert == "orig"].copy()
    O["c"] = SM.mclass(O.verdict, O.rho_min, 0.9)
    O["truth"] = truth_col(O)
    P = Mg[Mg.pert != "orig"].copy()
    P["cp"] = SM.mclass(P.verdict, P.rho_min, 0.9)
    d = point_and_ci(cell_counts(O, P))
    d.update(monitor="two-valued, margin 0.9")
    tab.append(d)
    Iv = pd.read_csv(os.path.join(ROOT, "results/s3_interval.csv.gz"))
    Iv["mag"] = Iv.mag.fillna(-1)
    for col, nm in (("a8", "interval, k = 8"), ("b2", "clause margin, k = 2")):
        O = Iv[Iv.pert == "orig"].copy()
        O["c"] = O[col]
        O["truth"] = truth_col(O)
        P = Iv[Iv.pert != "orig"].copy()
        P["cp"] = P[col]
        d = point_and_ci(cell_counts(O, P))
        d.update(monitor=nm)
        tab.append(d)
    Cv = pd.DataFrame(rows)
    T = pd.DataFrame(tab)
    Cv.to_csv(os.path.join(ROOT, "results/s3_band_curve_points.csv"), index=False)
    T.to_csv(os.path.join(ROOT, "results/s3_table_ci.csv"), index=False)
    # check: s = 1 against the band row of s3_band.csv.gz
    b1 = Cv[Cv.monitor == "band_s1"].iloc[0]
    bt = T[T.monitor == "band"].iloc[0]
    chk = {k: (b1[k], bt[k]) for k in ("nu_rev", "nu_conc", "ne_rev", "ne_conc", "ds_rev", "ds_conc", "le_ok", "le_conc")}
    fmt = lambda r, k, p=1: f"{r[k]:.{p}f} [{r[k + '_lo']:.{p}f}, {r[k + '_hi']:.{p}f}]"
    cols = ["edited_conclusive_share", "noise_unedited_pct", "changed_pct", "noise_edited_pct", "ds2_edited_pct",
            "le_out_correct_of_conc_pct"]

    def table(D):
        out = []
        for _, r in D.iterrows():
            out.append({"monitor": r.monitor, **{c: fmt(r, c, 3 if c == "edited_conclusive_share" else 1) for c in cols},
                        "counts nu/ne/ds/le": f"{r.nu_rev}/{r.nu_conc}, {r.ne_rev}/{r.ne_conc}, {r.ds_rev}/{r.ds_conc}, "
                                              f"{r.le_ok}/{r.le_conc}"})
        return pd.DataFrame(out).to_markdown(index=False)
    # matched shares: the band curve point closest to each comparator's lowest share with satisfied charges
    L = ["# S3 band curve and interval semantics on every atom (experiments/s3_band_curve.py; steelman r3)", "",
         "Charges, edits and perturbations of s3_band.py. Point estimate [95 % interval from 1,000 bootstrap resamples "
         "of cells]. changed_pct: unedited conclusive verdicts that noise reverses or moves to inconclusive.", "",
         f"Check s = 1 against the band of s3_band.csv.gz (curve, table): {chk}", "",
         "## Band with its widening scaled by s, and interval semantics on every atom", "", table(Cv), "",
         "## Rows of Table tab:s3 with cell-clustered intervals", "", table(T)]
    # satisfied verdicts left on unedited charges per config (does the monitor still satisfy charges?)
    sat = R[(R.pert == "orig") & (R.fault == "none")].groupby("conf").c.apply(lambda s: int((s == "ok").sum()))
    L += ["", "## Unedited original charges satisfied (ok) per configuration", "", sat.to_frame("ok").to_markdown()]
    open(os.path.join(ROOT, "results/S3_BAND_CURVE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    plot(Cv)


def plot(Cv):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    Mc = pd.read_csv(os.path.join(ROOT, "results/s3_margin_curve.csv"))
    Mc = Mc[(Mc.monitor != "band") & (Mc.m < 1)].sort_values("edited_conclusive_share")
    Ic = pd.read_csv(os.path.join(ROOT, "results/s3_interval_curve.csv"))
    Ia = Ic[(Ic.family == "interval") & (Ic.noise_unedited_conc > 100)].sort_values("edited_conclusive_share")
    Ib = Ic[(Ic.family == "clause margin") & (Ic.noise_unedited_conc > 100)].sort_values("edited_conclusive_share")
    # readability review 2026-11-17 (M2): plot only points that still satisfy unedited charges and have a non-empty
    # correctness denominator, with the rule used for the interval curves (more than 100 conclusive unedited
    # verdicts); this drops ical_k16 (9 conclusive unedited verdicts, 0 satisfied, correctness 0/0)
    keep = (Cv.nu_conc > 100) & (Cv.le_conc > 0)
    Bc = Cv[(Cv.family == "band") & keep].sort_values("edited_conclusive_share")
    Is = Cv[(Cv.family == "ical") & keep].sort_values("edited_conclusive_share")
    b1 = Cv[Cv.monitor == "band_s1"].iloc[0]
    fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.8))
    for a, (k, lab) in zip(ax, (("noise_edited_pct", "reversals under noise,\nedited charges (%)"),
                                ("noise_unedited_pct", "reversals under noise,\nunedited charges (%)"),
                                ("le_out_correct_of_conc_pct", "correct conclusive verdicts,\nedits outside tolerance (%)"))):
        a.plot(100 * Mc.edited_conclusive_share, Mc[k], "-", lw=1, color="0.45", label="robustness margin")
        a.plot(100 * Ia.edited_conclusive_share, Ia[k], "--", lw=1, color="C0", label="interval (values)")
        a.plot(100 * Ib.edited_conclusive_share, Ib[k], ":", lw=1.2, color="C2", label="clause margin")
        a.plot(100 * Is.edited_conclusive_share, Is[k], "-.", lw=1, color="C4", label="interval (all atoms)")
        a.plot(100 * Bc.edited_conclusive_share, Bc[k], "-o", ms=2.5, lw=1.2, color="C3", label="band, scaled")
        a.plot(100 * b1.edited_conclusive_share, b1[k], "s", ms=6, color="C3")
        a.set_xlabel("conclusive share,\nedited charges (%)", fontsize=8)
        a.set_ylabel(lab, fontsize=8)
        a.tick_params(labelsize=7)
        a.grid(alpha=0.3)
    ax[0].legend(frameon=False, fontsize=6)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures/risk_coverage.pdf"))


def main():
    sys.path.insert(1, os.path.join(M.COMP, "experiments"))
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(M.COMP, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()
            if abs(x.C1 - x.C2) > 1e-9 and observable(x.C1, x.C2) and x.C1 > 1.05 and (x.batch, int(x.cell)) not in B.EXCL]
    if "--cells" in sys.argv:
        jobs = jobs[:int(sys.argv[sys.argv.index("--cells") + 1])]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    pd.DataFrame(out).to_csv(os.path.join(ROOT, "results/s3_band_curve.csv.gz"), index=False)
    summarise()


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise()
    else:
        main()
