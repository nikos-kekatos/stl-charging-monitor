"""Round-3 review analyses (2026-11-15), from existing results only.
N1: S3 stability counting moves to inconclusive as well as reversals, plus the matched reversal rate on the edited
charges that the band decides. Output: results/R3_ANALYSES.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/r3_analyses.py"""
import os
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
# Same classes as s3_band.cls: viol, ok (sat or vac), inc (inc or inc_gap).
CLS = {"viol": "viol", "sat": "ok", "vac": "ok", "inc": "inc", "inc_gap": "inc"}


def kind(p):
    return "noise" if p.startswith("noise") else ("ds2" if p.startswith("ds2") else "ds5")


def main():
    d = pd.read_csv(os.path.join(ROOT, "results/s3_band.csv.gz"))
    d["kind"] = d.pert.map(kind)
    d["o"], d["p"] = d.orig.map(CLS), d.pert_verdict.map(CLS)
    d["edited"] = d.fault != "none"
    L = ["# R3 analyses (experiments/r3_analyses.py, from results/s3_band.csv.gz)", "",
         "## N1: conclusive verdicts (viol, or sat/vac as in s3_band.cls) that are reversed or moved to inconclusive", "",
         "| monitor | perturbation | charges | conclusive | reversed | to inc | changed (reversed + to inc) |",
         "|---|---|---|---|---|---|---|"]
    for conf in ("band", "tau_only", "thr_only", "hyst_only", "rules_only", "two_valued", "single"):
        for k in ("noise", "ds2", "ds5"):
            for ed in (False, True):
                g = d[(d.conf == conf) & (d.kind == k) & (d.edited == ed) & (d.o != "inc")]
                n = len(g)
                if n == 0:
                    continue
                rev = int(((g.p != "inc") & (g.p != g.o)).sum())
                inc = int((g.p == "inc").sum())
                ch = rev + inc
                L.append(f"| {conf} | {k} | {'edited' if ed else 'unedited'} | {n} | {rev} ({100*rev/n:.1f} %) | "
                         f"{inc} ({100*inc/n:.1f} %) | {ch} ({100*ch/n:.1f} %) |")
    key = ["batch", "cell", "cycle", "fault", "mag", "pert"]
    for k in ("noise", "ds2", "ds5"):
        b = d[(d.conf == "band") & (d.kind == k) & d.edited & (d.o != "inc")][key]
        t = d[(d.conf == "two_valued") & (d.kind == k) & d.edited].merge(b, on=key)
        t = t[t.o != "inc"]
        rev = int(((t.p != "inc") & (t.p != t.o)).sum())
        L += ["", f"Matched ({k}, edited charges that the band decides): two-valued conclusive {len(t)}, reversed {rev} "
              f"({100*rev/max(len(t),1):.1f} %)"]
    open(os.path.join(ROOT, "results/R3_ANALYSES.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


def tr_by_batch():
    """F10: vacuous share and changed share per batch at T_R = 4 s (results/s6/T_R_lo.csv.gz vs base.csv.gz)."""
    b = pd.read_csv(os.path.join(ROOT, "results/s6/base.csv.gz"))
    t = pd.read_csv(os.path.join(ROOT, "results/s6/T_R_lo.csv.gz"))
    m = b.merge(t, on=["batch", "cell", "cycle"], suffixes=("_b", "_t"))
    L = ["", "## F10: T_R = 4 s by batch (results/s6/base.csv.gz vs T_R_lo.csv.gz)", "",
         "| batch | charges | vacuous at T_R = 4 s | changed |", "|---|---|---|---|"]
    for bt, g in m.groupby("batch"):
        vac = (g.verdict_t == "vac").mean() * 100
        ch = (g.verdict_t != g.verdict_b).mean() * 100
        L.append(f"| {bt} | {len(g)} | {vac:.1f} % | {ch:.1f} % |")
    vac = (m.verdict_t == "vac").mean() * 100
    ch = (m.verdict_t != m.verdict_b).mean() * 100
    L.append(f"| all | {len(m)} | {vac:.1f} % | {ch:.2f} % |")
    return L


if __name__ == "__main__":
    main()
    L = tr_by_batch()
    open(os.path.join(ROOT, "results/R3_ANALYSES.md"), "a").write("\n".join(L) + "\n")
    print("\n".join(L))
