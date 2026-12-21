"""S3 (RQ2): does the inconclusive band keep conclusive verdicts stable under noise and sampling?

Inputs: cycles 50, 300, 600 of the fault-study cells (S2a set), unedited and edited near the tolerances (F1 level
scale 0.96-1.04, F2a/F2b switch shift 1.5-3 %), with F2B_EXACT edits. Perturbations of each input: three seeds of
added noise (current x (1 + 0.003 N), voltage + 0.5 mV N; above the plateau noise of the data) and downsampling (keep
every 2nd sample, offsets 0 and 1; every 5th, offset 0). Two monitor configurations: the band (defaults) and a
two-valued monitor (TAU = 0, VL_P = VL_S, no hysteresis). Configurations: see CONF (r1 ablation, 2026-11-15). A flip is a conclusive verdict (viol or sat/vac) on the
original that becomes the opposite conclusive verdict on a perturbed copy.
Output: results/s3_band.csv.gz, results/S3_BAND.md
usage: F2B_EXACT=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s3_band.py
"""
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

sys.path.insert(1, os.path.join(M.IET, "experiments"))
ROOT = os.path.join(HERE, "..")
CYCLES = (50, 300, 600)
EDITS = [(None, None)] + [("F1a", m) for m in (0.96, 0.97, 0.975, 0.98)] + [("F1b", m) for m in (1.02, 1.025, 1.03, 1.04)] \
    + [("F2a", m) for m in (1.5, 2.0, 2.5, 3.0)] + [("F2b", m) for m in (1.5, 2.0, 2.5, 3.0)]
PERT = [("noise", s) for s in range(3)] + [("ds2", 0), ("ds2", 1), ("ds5", 0)]
EXCL = {("2018-04-12", 7), ("2018-04-12", 10), ("2018-04-12", 16), ("2018-04-12", 45)}
# r1 review (2026-11-15): ablation of the band. Every configuration sets every switch, so none inherits from the last.
BASE = dict(TAU_REL=0.01, TAU_ABS=0.01, VL_P=3.590, DV_H=0.015, DV_S=0.002, DQ_ON=True, TWO_SAMPLE=True,
            RAMP_EXEMPT=True, VOLT_W=0.001)
OFF = dict(DQ_ON=False, TWO_SAMPLE=False, RAMP_EXEMPT=False, VOLT_W=0.0)
CONF = {"band": BASE,
        # the comparator of draft v1: tau 0, one threshold, no permissive hysteresis; keeps DV_S, dq, two-sample, ramp
        "single": dict(BASE, TAU_REL=0.0, TAU_ABS=0.0, VL_P=3.5995, DV_H=0.0),
        # one ingredient at a time; the readings differ only in that ingredient
        "tau_only": dict(BASE, **OFF, VL_P=3.5995, DV_H=0.002, DV_S=0.002),
        "thr_only": dict(BASE, **OFF, TAU_REL=0.0, TAU_ABS=0.0, VL_P=3.590, DV_H=0.002, DV_S=0.002),
        "hyst_only": dict(BASE, **OFF, TAU_REL=0.0, TAU_ABS=0.0, VL_P=3.5995, DV_H=0.015, DV_S=0.002),
        "rules_only": dict(BASE, TAU_REL=0.0, TAU_ABS=0.0, VL_P=3.5995, DV_H=0.002, DV_S=0.002, VOLT_W=0.0),
        # a true two-valued monitor: both readings identical, so no inc verdict (only gaps give inc_gap)
        "two_valued": dict(BASE, **OFF, TAU_REL=0.0, TAU_ABS=0.0, VL_P=3.5995, DV_H=0.002, DV_S=0.002)}
ORDER = list(CONF)


def cls(v):
    return "viol" if v == "viol" else ("ok" if v in ("sat", "vac") else "inc")


def perturb(t, V, I, kind, s):
    if kind == "noise":
        rng = np.random.default_rng(s)
        return t, V + 0.0005 * rng.standard_normal(V.size), I * (1 + 0.003 * rng.standard_normal(I.size))
    k = 2 if kind == "ds2" else 5
    return t[s::k], V[s::k], I[s::k]


def job(r):
    import fault_injection as FI
    z = np.load(os.path.join(M.IET, "data/processed", r["batch"], f"cell{r['cell']:03d}.npz"))
    o, nos = z["offsets"], list(z["cycle_no"])
    A = {k: z[k] for k in "tVIT"}
    rows = []
    for n in CYCLES:
        if n not in nos:
            continue
        j = nos.index(n)
        raw = [A[k][o[j]:o[j + 1]].astype(float) for k in "tVIT"]
        w = FI.charge_window(*raw)
        raw = [x[w] for x in raw]
        for f, mag in EDITS:
            if f is None:
                t, V, I = raw[0], raw[1], raw[2]
            else:
                try:
                    (t, V, I, _), _ = FI._inject(f, r["C1"], r["Q1"], r["C2"], *raw, mag=mag)
                except (IndexError, ValueError):
                    continue
            for cname, c in CONF.items():
                for k, v in c.items():
                    setattr(M, k, v)
                res, _ = M.monitor_charge(t, V, I, r["C1"], r["Q1"], r["C2"])
                if res is None:
                    continue
                for kind, s in PERT:
                    pt = perturb(t, V, I, kind, s)
                    rp, _ = M.monitor_charge(*pt, r["C1"], r["Q1"], r["C2"])
                    rows.append({"batch": r["batch"], "cell": r["cell"], "cycle": n, "fault": f or "none", "mag": mag,
                                 "conf": cname, "pert": f"{kind}{s}", "orig": res["verdict"],
                                 "pert_verdict": rp["verdict"] if rp else None, "rho_lev": res["rho"]["lev"]})
    return rows


def main():
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()
            if abs(x.C1 - x.C2) > 1e-9 and observable(x.C1, x.C2) and x.C1 > 1.05 and (x.batch, int(x.cell)) not in EXCL]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(ROOT, "results/s3_band.csv.gz"), index=False)
    summarise(R)


def summarise(R):
    R = R.copy()
    R["o"], R["p"] = R.orig.map(cls), R.pert_verdict.map(cls)
    R["flip"] = (R.o != "inc") & (R.p != "inc") & (R.o != R.p)
    R["conclusive"] = R.o != "inc"
    R["edited"] = R.fault != "none"
    R["kind"] = R.pert.str[:-1].str.replace(r"\d$", "", regex=True)
    R["conf"] = pd.Categorical(R.conf, [c for c in ORDER if c in set(R.conf)] + sorted(set(R.conf) - set(ORDER)))
    g = R.groupby(["conf", "edited", "kind"], observed=True).agg(runs=("flip", "size"), conclusive_orig=("conclusive", "mean"),
                                                 flips_per_run=("flip", "mean"),
                                                 flips_per_conclusive=("flip", lambda s: s.sum() / max(1, R.loc[s.index, "conclusive"].sum())))
    g = g.round(4)
    by_age = R.groupby(["conf", "cycle"], observed=True).agg(flips=("flip", "sum"), runs=("flip", "size"),
                                              conclusive=("conclusive", "mean")).round(4)
    inc_un = R[(R.fault == "none") & (R.pert == "noise0")].groupby(["conf", "cycle"], observed=True).o.value_counts(normalize=True).unstack().round(3)
    corr = correctness(R)
    L = ["# S3: stability of conclusive verdicts under noise and downsampling (experiments/s3_band.py)", "",
         "Configurations (r1 ablation): band = the paper's monitor; single = tau 0, one threshold, no permissive hysteresis "
         "(the draft-v1 comparator, keeps DV_S, dq, two-sample, ramp exemption); tau_only / thr_only / hyst_only = the "
         "readings differ only by tau / by the two thresholds V_P < V_S / by the hysteresis widths; rules_only = only the "
         "permissive rules (dq, two-sample, ramp exemption; VOLT_W = 0, so no volt widening); two_valued = identical readings (no inc).", "",
         g.to_markdown(), "", "## by cycle", "", by_age.to_markdown(), "", "## verdict shares on unedited charges", "",
         inc_un.to_markdown(), "", "## Correctness of conclusive verdicts on edited charges (unperturbed)", "",
         "truth: out = the edit lies outside the declared tolerance (level: |C1 (m - 1)| > delta(C1); early switch: shift > "
         "EPS), in = inside; edits at the tolerance are excluded. Only charges whose unedited charge is sat/vac under that "
         "configuration. correct = viol for out, sat/vac for in. Late-switch edits (F2b) are reported apart because the "
         "edit keeps the old level up to the first sample at or past the shift.", "", corr.to_markdown()]
    open(os.path.join(ROOT, "results/S3_BAND.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def correctness(R):
    import stl_monitor as MM
    pol = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    C1 = {(b, int(c)): v for b, c, v in zip(pol.batch, pol.cell, pol.C1)}
    U = R[R.pert == "noise0"].copy()
    if "o" not in U:
        U["o"] = U.orig.map(cls)
    base = U[U.fault == "none"].set_index(["conf", "batch", "cell", "cycle"]).o
    E = U[U.fault != "none"].copy()
    E["base"] = [base.get((cf, b, c, n)) for cf, b, c, n in zip(E.conf, E.batch, E.cell, E.cycle)]
    E = E[E.base == "ok"]

    def truth(r):
        if r.fault in ("F1a", "F1b"):
            d = abs(C1[(r.batch, r.cell)] * (r.mag - 1.0)) - float(MM.delta(C1[(r.batch, r.cell)]))
        else:
            d = r.mag - MM.EPS
        return "edge" if abs(d) < 1e-9 else ("out" if d > 0 else "in")
    E["truth"] = [truth(r) for r in E.itertuples()]
    E = E[E.truth != "edge"]
    E["family"] = np.where(E.fault == "F2b", "late switch (F2b)", "level and early switch")
    E["conc"] = E.o != "inc"
    E["correct"] = ((E.truth == "out") & (E.o == "viol")) | ((E.truth == "in") & (E.o == "ok"))
    g = E.groupby(["family", "truth", "conf"], observed=True).agg(
        runs=("conc", "size"), conclusive=("conc", "mean"), conclusive_n=("conc", "sum"),
        correct_n=("correct", "sum"))
    g["correct_of_conclusive"] = g.correct_n / g.conclusive_n.clip(lower=1)
    return g.round(4)


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise(pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz")))
    else:
        main()
