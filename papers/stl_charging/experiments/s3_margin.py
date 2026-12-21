"""S3 margin comparator (steelman review r1, MAJOR 2, 2026-11-16): a two-valued monitor that abstains when its
robustness margin is close to zero, compared with the band at matched conclusive share.

Same inputs, edits and perturbations as experiments/s3_band.py (cycles 50, 300, 600; F1a/F1b 0.96-1.04, F2a/F2b
1.5-3 %; noise x3 seeds, ds2 x2 offsets, ds5). The monitor is the two_valued configuration of s3_band.py (identical
readings). Per charge it records the verdict and the nominal robustness of every clause (normalised so that 0 is the
edge of the tolerance; end is +1 / -1), on the original and on every perturbed copy.
Margin rule with margin m >= 0: rho_min = min over clauses of the nominal robustness. Verdict viol is kept when
rho_min < -m, verdict sat or vac when rho_min > m; otherwise the charge is inconclusive (abstention). Gaps (inc_gap)
stay inconclusive. m = 0 reproduces the two-valued monitor up to verdicts with rho_min exactly 0.
Metrics per m, as in Table tab:s3: conclusive share on edited charges (original), reversals per conclusive verdict
under noise (unedited, edited) and under downsampling by two (edited), and correctness on level and early-switch
edits outside the tolerance (truth as in s3_band.correctness). The band row comes from results/s3_band.csv.gz.
Output: results/s3_margin.csv.gz (per charge and copy), results/S3_MARGIN.md, results/s3_margin_curve.csv,
        figures/risk_coverage.pdf
usage: F2B_EXACT=1 ../protocol_monitoring/.venv/bin/python experiments/s3_margin.py [--summary]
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

ROOT = os.path.join(HERE, "..")
CONF = B.CONF["two_valued"]


def rmin(res):
    return float(min(res["rho"].values()))


def job(r):
    sys.path.insert(1, os.path.join(M.COMP, "experiments"))
    import fault_injection as FI
    for k, v in CONF.items():
        setattr(M, k, v)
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
            res, _ = M.monitor_charge(t, V, I, r["C1"], r["Q1"], r["C2"])
            if res is None:
                continue
            base = {"batch": r["batch"], "cell": r["cell"], "cycle": n, "fault": f or "none", "mag": mag}
            rows.append(dict(base, pert="orig", verdict=res["verdict"], rho_min=rmin(res),
                             **{f"rho_{c}": v for c, v in res["rho"].items()}))
            for kind, s in B.PERT:
                rp, _ = M.monitor_charge(*B.perturb(t, V, I, kind, s), r["C1"], r["Q1"], r["C2"])
                if rp is None:
                    continue
                rows.append(dict(base, pert=f"{kind}{s}", verdict=rp["verdict"], rho_min=rmin(rp),
                                 **{f"rho_{c}": v for c, v in rp["rho"].items()}))
    return rows


def mclass(verdict, rho, m):
    """Verdict class under margin m: viol / ok / inc."""
    v = np.asarray(verdict)
    rho = np.asarray(rho, float)
    out = np.full(v.shape, "inc", dtype=object)
    out[(v == "viol") & (rho < -m)] = "viol"
    out[np.isin(v, ["sat", "vac"]) & (rho > m)] = "ok"
    if m == 0:  # the plain two-valued monitor: keep verdicts with rho exactly 0
        out[(v == "viol") & (rho >= 0)] = "viol"
        out[np.isin(v, ["sat", "vac"]) & (rho <= 0)] = "ok"
    return out


def truth_table(E):
    import stl_monitor as MM
    pol = pd.read_csv(os.path.join(M.COMP, "data/processed/severson_features.csv"))
    C1 = {(b, int(c)): v for b, c, v in zip(pol.batch, pol.cell, pol.C1)}

    def truth(r):
        if r.fault in ("F1a", "F1b"):
            d = abs(C1[(r.batch, r.cell)] * (r.mag - 1.0)) - float(MM.delta(C1[(r.batch, r.cell)]))
        else:
            d = r.mag - MM.EPS
        return "edge" if abs(d) < 1e-9 else ("out" if d > 0 else "in")
    return [truth(r) for r in E.itertuples()]


def metrics(O, P, label):
    """O: original rows with class 'c'; P: perturbed rows with class 'cp' and key columns. Returns a dict."""
    key = ["batch", "cell", "cycle", "fault", "mag"]
    J = P.merge(O[key + ["c"]], on=key, how="inner")
    J["edited"] = J.fault != "none"
    J["kind"] = J.pert.str[:-1]
    J["flip"] = (J.c != "inc") & (J.cp != "inc") & (J.c != J.cp)
    J["conc"] = J.c != "inc"
    out = {"monitor": label}
    for kind, ed, name in (("noise", False, "noise_unedited"), ("noise", True, "noise_edited"), ("ds2", True, "ds2_edited")):
        g = J[(J.kind == kind) & (J.edited == ed)]
        out[name + "_rev"] = int(g.flip.sum())
        out[name + "_conc"] = int(g.conc.sum())
    g = J[(J.kind == "noise") & ~J.edited & J.conc]
    out["noise_unedited_changed"] = int(((g.cp != g.c)).sum())
    E = O[O.fault != "none"]
    out["edited_conclusive_share"] = float((E.c != "inc").mean())
    # correctness: base (unedited) must be ok
    base = O[O.fault == "none"].set_index(["batch", "cell", "cycle"]).c
    E = E.copy()
    E["base"] = [base.get((b, c, n)) for b, c, n in zip(E.batch, E.cell, E.cycle)]
    E = E[E.base == "ok"]
    E = E[E.truth != "edge"]
    le = E[(E.fault != "F2b") & (E.truth == "out")]
    out["le_out_n"] = len(le)
    out["le_out_conc"] = int((le.c != "inc").sum())
    out["le_out_correct"] = int((le.c == "viol").sum())
    lin = E[(E.fault != "F2b") & (E.truth == "in")]
    out["le_in_conc"] = int((lin.c != "inc").sum())
    out["le_in_correct"] = int((lin.c == "ok").sum())
    return out


def summarise():
    R = pd.read_csv(os.path.join(ROOT, "results/s3_margin.csv.gz"))
    R["mag"] = R.mag.fillna(-1)
    O0 = R[R.pert == "orig"].copy()
    O0["truth"] = ["none" if f == "none" else t for f, t in zip(O0.fault, truth_table(O0.assign(mag=O0.mag.replace(-1, np.nan))))]
    P0 = R[R.pert != "orig"].copy()
    rows = []
    for m in np.round(np.concatenate([[0.0], np.arange(0.02, 0.5, 0.02), np.arange(0.5, 3.01, 0.1)]), 3):
        O = O0.assign(c=mclass(O0.verdict, O0.rho_min, m))
        P = P0.assign(cp=mclass(P0.verdict, P0.rho_min, m))
        d = metrics(O, P, f"margin {m:g}")
        d["m"] = m
        rows.append(d)
    Cv = pd.DataFrame(rows)
    # the band, from s3_band.csv.gz, with the same metric code
    S = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
    S = S[S.conf == "band"].copy()
    S["mag"] = S.mag.fillna(-1)
    Ob = S[S.pert == "noise0"].drop_duplicates(["batch", "cell", "cycle", "fault", "mag"]).copy()
    Ob["c"] = Ob.orig.map(B.cls)
    Ob["truth"] = ["none" if f == "none" else t for f, t in zip(Ob.fault, truth_table(Ob.assign(mag=Ob.mag.replace(-1, np.nan))))]
    Pb = S.assign(cp=S.pert_verdict.map(B.cls))
    band = metrics(Ob, Pb, "band")
    band["m"] = np.nan
    Cv = pd.concat([Cv, pd.DataFrame([band])], ignore_index=True)
    for k in ("noise_unedited", "noise_edited", "ds2_edited"):
        Cv[k + "_pct"] = 100 * Cv[k + "_rev"] / Cv[k + "_conc"].clip(lower=1)
    Cv["le_out_correct_of_conc_pct"] = 100 * Cv.le_out_correct / Cv.le_out_conc.clip(lower=1)
    Cv["le_out_correct_of_all_pct"] = 100 * Cv.le_out_correct / Cv.le_out_n.clip(lower=1)
    Cv["noise_unedited_changed_pct"] = 100 * Cv.noise_unedited_changed / Cv.noise_unedited_conc.clip(lower=1)
    Cv.to_csv(os.path.join(ROOT, "results/s3_margin_curve.csv"), index=False)
    # matched coverage: the margin whose edited conclusive share is closest to the band's
    bshare = band["edited_conclusive_share"]
    mm = Cv[Cv.monitor != "band"].iloc[(Cv[Cv.monitor != "band"].edited_conclusive_share - bshare).abs().argsort()[:1]]
    cols = ["monitor", "edited_conclusive_share", "noise_unedited_pct", "noise_unedited_rev", "noise_unedited_conc",
            "noise_unedited_changed_pct", "noise_edited_pct", "noise_edited_rev", "noise_edited_conc", "ds2_edited_pct",
            "ds2_edited_rev", "ds2_edited_conc", "le_out_conc", "le_out_correct", "le_out_n", "le_out_correct_of_conc_pct",
            "le_in_conc", "le_in_correct"]
    T = pd.concat([Cv[Cv.monitor == "band"], Cv[Cv.m == 0], mm])[cols]
    L = ["# S3 margin comparator (experiments/s3_margin.py; steelman r1 MAJOR 2)", "",
         "Two-valued monitor (s3_band two_valued configuration) that abstains when the smallest normalised nominal "
         "robustness over the clauses lies within [-m, m]. The band row is recomputed from results/s3_band.csv.gz with "
         "the same metric code. Reversals: conclusive verdict on the original that becomes the opposite conclusive "
         "verdict on the perturbed copy (both under the same rule), per conclusive verdict on the original. Correctness: "
         "level and early-switch edits outside the tolerance, unedited charge ok under the same rule.", "",
         f"Band conclusive share on edited charges: {bshare:.4f}. Matched margin: {mm.monitor.iloc[0]}.", "",
         T.round(4).to_markdown(index=False), "", "## Curve", "", Cv[["monitor"] + cols[1:]].round(4).to_markdown(index=False)]
    open(os.path.join(ROOT, "results/S3_MARGIN.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L[:9]))
    plot(Cv)


def plot(Cv):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(os.path.join(ROOT, "figures"), exist_ok=True)
    # margins >= 1 abstain on every satisfied verdict (normalised robustness is at most 1), so they keep only
    # violations and cannot reverse anything; they are left out of the curve and reported in S3_MARGIN.md
    C = Cv[(Cv.monitor != "band") & (Cv.m < 1)].sort_values("edited_conclusive_share")
    b = Cv[Cv.monitor == "band"].iloc[0]
    fig, ax = plt.subplots(1, 3, figsize=(7.4, 2.6))
    for a, (k, lab) in zip(ax, (("noise_edited_pct", "reversals under noise,\nedited charges (%)"),
                                ("noise_unedited_pct", "reversals under noise,\nunedited charges (%)"),
                                ("le_out_correct_of_conc_pct", "correct conclusive verdicts,\nedits outside tolerance (%)"))):
        a.plot(100 * C.edited_conclusive_share, C[k], "-o", ms=2.5, color="0.35", label="two-valued with margin")
        a.plot(100 * b.edited_conclusive_share, b[k], "s", ms=6, color="C3", label="band")
        a.set_xlabel("conclusive share,\nedited charges (%)", fontsize=8)
        a.set_ylabel(lab, fontsize=8)
        a.tick_params(labelsize=7)
        a.grid(alpha=0.3)
    ax[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "figures/risk_coverage.pdf"))


def main():
    sys.path.insert(1, os.path.join(M.COMP, "experiments"))
    from declared_protocol import observable
    d = pd.read_csv(os.path.join(M.COMP, "data/processed/severson_features.csv"))
    jobs = [{"batch": x.batch, "cell": int(x.cell), "C1": x.C1, "Q1": x.Q1, "C2": x.C2} for x in d.itertuples()
            if abs(x.C1 - x.C2) > 1e-9 and observable(x.C1, x.C2) and x.C1 > 1.05 and (x.batch, int(x.cell)) not in B.EXCL]
    out = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, rows in enumerate(pool.imap_unordered(job, jobs)):
            out += rows
            print(k + 1, len(jobs), flush=True)
    pd.DataFrame(out).to_csv(os.path.join(ROOT, "results/s3_margin.csv.gz"), index=False)
    summarise()


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summarise()
    else:
        main()
