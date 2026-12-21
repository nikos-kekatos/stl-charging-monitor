"""Fault detection stratified by limit contact of the unedited charge (steelman review r2, MAJOR M1, 2026-11-16).

Severson S2a (results/s2a_runs.csv.gz, nominal fault sizes, clean base charge): stratum = the unedited charge has a
fast-step limit episode (fast_vlim of results/s1_cycles.csv.gz, adv monitor v6, same batch/cell/cycle).
Attia (results/attia_s2a_runs.csv.gz) and HUST (results/hust_s2a_runs.csv.gz): base_fast_vlim of the unedited
charge; applied edits only. PyBaMM S2b (results/s2b_runs.csv.gz): stratum = fast_vlim of the nominal charge of the
same policy and regime. Detection = adv viol on the edited charge whose unedited (nominal) verdict is not viol.
Wilson 95 % intervals. Output: results/FAULTS_BY_LIMIT.md, results/faults_by_limit.csv
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/faults_by_limit.py
"""
import os

import numpy as np
import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def tab(R, keys, name):
    rows = []
    for k, g in R.groupby(keys):
        n, d = len(g), int(g.det.sum())
        lo, hi = wilson(d, n)
        rows.append(dict(zip(keys, k if isinstance(k, tuple) else (k,)), dataset=name, n=n, detected=d,
                         rate=d / n if n else np.nan, lo=lo, hi=hi, inc=float(g.inc.mean())))
    return pd.DataFrame(rows)


def main():
    out = []
    # Severson
    R = pd.read_csv(os.path.join(ROOT, "results/s2a_runs.csv.gz"))
    S1 = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"), usecols=["batch", "cell", "cycle", "fast_vlim"])
    R = R[R.mag.isna() & (R.base_stl != "viol")].merge(S1, on=["batch", "cell", "cycle"], how="left")
    R["limit"] = R.fast_vlim.fillna(False).astype(bool)
    R["det"], R["inc"] = R.stl == "viol", R.stl.isin(["inc", "inc_gap"])
    sev = tab(R[R.fault.isin(["F1a", "F1b", "F2a", "F2b", "F3", "F4", "F6", "F9"])], ["cycle", "fault", "limit"], "Severson")
    out.append(sev)
    # Attia
    A = pd.read_csv(os.path.join(ROOT, "results/attia_s2a_runs.csv.gz"))
    A = A[A.applied.astype(bool) & (A.base_stl != "viol")].copy()
    A["limit"] = A.base_fast_vlim.astype(str).str.lower().eq("true")
    A["det"], A["inc"] = A.stl == "viol", A.stl.isin(["inc", "inc_gap"])
    out.append(tab(A[A.fault != "F5"], ["cycle", "fault", "limit"], "Attia"))
    # HUST
    H = pd.read_csv(os.path.join(ROOT, "results/hust_s2a_runs.csv.gz"))
    H = H[H.applied.astype(bool) & (H.base_stl != "viol")].copy()
    H["limit"] = H.base_fast_vlim.astype(str).str.lower().eq("true")
    H["cycle"] = H.regime.astype(str)
    H["det"], H["inc"] = H.stl == "viol", H.stl.isin(["inc", "inc_gap"])
    out.append(tab(H[H.fault != "F5"], ["cycle", "fault", "limit"], "HUST"))
    # PyBaMM S2b
    B = pd.read_csv(os.path.join(ROOT, "results/s2b_runs.csv.gz"))
    nom = B[B.fault == "N"].set_index(["regime", "policy"])
    B = B[B.fault != "N"].copy()
    B["base"] = [nom.stl.get((r, p)) for r, p in zip(B.regime, B.policy)]
    B["limit"] = [bool(nom.fast_vlim.get((r, p))) for r, p in zip(B.regime, B.policy)]
    B = B[B.base != "viol"]
    B["det"], B["inc"] = B.stl == "viol", B.stl.isin(["inc", "inc_gap"])
    B["cycle"] = B.regime
    out.append(tab(B, ["cycle", "fault", "limit"], "PyBaMM"))
    T = pd.concat(out, ignore_index=True)
    T.to_csv(os.path.join(ROOT, "results/faults_by_limit.csv"), index=False)
    L = ["# Fault detection by limit contact of the unedited charge (experiments/faults_by_limit.py; steelman r2 M1)", "",
         "limit = the unedited (nominal) charge has a fast-step limit episode. Detection = adv viol on an edited charge "
         "whose unedited verdict is not viol; inc = share inconclusive. Wilson 95 % intervals.", ""]
    for name, g in T.groupby("dataset", sort=False):
        g = g.copy()
        g["rate (CI)"] = [f"{r:.2f} ({lo:.2f}-{hi:.2f})" for r, lo, hi in zip(g.rate, g.lo, g.hi)]
        L += [f"## {name}", "", g[["cycle", "fault", "limit", "n", "detected", "rate (CI)", "inc"]].round(3)
              .to_markdown(index=False), ""]
    # switch-type faults pooled by stratum
    sw = T[T.fault.isin(["F2a", "F2b", "F3", "U4"])]
    P = sw.groupby(["dataset", "limit"]).agg(n=("n", "sum"), detected=("detected", "sum")).reset_index()
    P["rate"] = P.detected / P.n
    P["CI"] = ["%.2f-%.2f" % wilson(d, n) for d, n in zip(P.detected, P.n)]
    L += ["## Switch faults (F2a, F2b, F3, U4) pooled over cycles", "", P.round(3).to_markdown(index=False), ""]
    open(os.path.join(ROOT, "results/FAULTS_BY_LIMIT.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
