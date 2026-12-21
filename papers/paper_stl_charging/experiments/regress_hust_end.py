"""Regression of the per-declaration end of the fast phase (stl_monitor.declared(..., end=), HUST, 2026-11-16).

The edited module (default end = 80) must reproduce the stored v6 whole-life outputs exactly:
  Severson: every charge of results/s1_cycles.csv.gz (s1_whole_life.py, v6), STL columns only (the companion
            columns qstatic, comp_cat, comp_cause are not recomputed);
  Attia:    every charge of results/attia_s1_cycles.csv.gz and results/attia_s1_cycles_qc.csv.gz (attia_stl.py job_s1).
Recomputed rows go through the same to_csv / read_csv round trip as the stored files and are compared cell by cell
(floats with ==, NaN equal to NaN). Output: results/REGRESS_HUST_END.md
usage: ../../tools/heavy_gate.sh run regress_hust -- ../paper_iet_cps_fastcharge/.venv/bin/python experiments/regress_hust_end.py
"""
import io
import os
import pickle
import subprocess
import sys
from multiprocessing import Pool

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import stl_monitor as M

VARIANTS = ("none", "hold", "adv")
STL_COLS = ([f"{v}_{x}" for v in VARIANTS for x in ("verdict", "clause", "t", "q")]
            + [f"{p}_{c}" for c in M.CLAUSES for p in ("rho", "cl")] + ["ev", "fast_vlim", "q_vlim", "advanced", "q_end"])


def sev_job(r):
    rows = []
    for n, (t, V, I, T) in M.cell_cycles(r["batch"], r["cell"]):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        rec = {"batch": r["batch"], "cell": r["cell"], "cycle": n}
        for v in VARIANTS:
            M.VARIANT = v
            res = M.verdict(S, r["C1"], r["Q1"], r["C2"])
            rec[f"{v}_verdict"] = res["verdict"]
            rec[f"{v}_clause"] = res["first"][0] if res["first"] else None
            rec[f"{v}_t"] = res["first"][1] if res["first"] else None
            rec[f"{v}_q"] = res["first"][2] if res["first"] else None
        for c, x in res["rho"].items():
            rec[f"rho_{c}"] = x
            rec[f"cl_{c}"] = res["clause"][c]
        rec["ev"] = ";".join(f"{int(e)}{int(s)}" for e, s in res["evidence"])
        rec["fast_vlim"], rec["q_vlim"], rec["advanced"] = res["fast_vlim"], res["q_vlim"], res["advanced"]
        rec["q_end"] = float(S["q"][-1])
        rows.append(rec)
    M.VARIANT = "adv"
    return rows


def roundtrip(D):
    b = io.StringIO()
    D.to_csv(b, index=False)
    b.seek(0)
    return pd.read_csv(b)


def compare(new, old, keys, name):
    new, old = roundtrip(new), old.copy()
    m = old.merge(new, on=keys, how="outer", suffixes=("_old", "_new"), indicator=True)
    miss = int((m._merge != "both").sum())
    m = m[m._merge == "both"]
    bad = {}
    for c in STL_COLS:
        a, b = m[f"{c}_old"], m[f"{c}_new"]
        diff = ~((a == b) | (a.isna() & b.isna()))
        if diff.any():
            bad[c] = int(diff.sum())
    ok = miss == 0 and not bad
    return ok, f"{name}: {len(m)} charges compared, {miss} unmatched rows, differing columns {bad or 'none'} -> {'PASS' if ok else 'FAIL'}"


def main():
    L = ["# Regression: per-declaration end of the fast phase (experiments/regress_hust_end.py)", "",
         "stl_monitor.py (HUST edit, default end 80) against the stored v6 outputs; exact equality of every STL column.", ""]
    md5 = subprocess.run(["md5", "-q", os.path.join(HERE, "stl_monitor.py")], capture_output=True, text=True).stdout.strip()
    L.append(f"stl_monitor.py md5 {md5}")
    cache = pickle.load(open(os.path.join(M.IET, "experiments/out/categories_cache_99999_dl_pl.pkl"), "rb"))
    jobs = [{"batch": x["batch"], "cell": int(x["cell"]), "C1": x["C1"], "Q1": x["Q1"], "C2": x["C2"]} for x in cache]
    with Pool(4) as pool:
        rows = [r for o in pool.imap_unordered(sev_job, jobs) for r in o]
    old = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"))
    ok1, msg = compare(pd.DataFrame(rows), old[["batch", "cell", "cycle"] + STL_COLS], ["batch", "cell", "cycle"], "Severson S1")
    L.append(msg); print(msg, flush=True)
    oks = [ok1]
    for src, f in (("int", "attia_s1_cycles.csv.gz"), ("qc", "attia_s1_cycles_qc.csv.gz")):
        env = dict(os.environ, Q_SRC=src)
        code = ("import sys, pandas as pd; sys.path.insert(0, %r); import attia_stl as A; d = A.features(); "
                "d = d[d.exclude.astype(str).str.lower() != 'true']; "
                "R = pd.DataFrame(A.run_pool(A.job_s1, [dict(r) for _, r in d.iterrows()])); "
                "R.to_csv(sys.argv[1], index=False)") % HERE
        tmp = os.path.join(ROOT, f"results/.regress_attia_{src}.csv.gz")
        subprocess.run([sys.executable, "-c", code, tmp], env=env, check=True, stdout=subprocess.DEVNULL)
        new = pd.read_csv(tmp)
        old = pd.read_csv(os.path.join(ROOT, "results", f))
        ok, msg = compare(new[["cell", "cycle"] + STL_COLS], old[["cell", "cycle"] + STL_COLS], ["cell", "cycle"], f"Attia S1 Q_SRC={src}")
        os.remove(tmp)
        L.append(msg); print(msg, flush=True)
        oks.append(ok)
    L += ["", "OVERALL " + ("PASS" if all(oks) else "FAIL")]
    open(os.path.join(ROOT, "results/REGRESS_HUST_END.md"), "w").write("\n".join(L) + "\n")
    print(L[-1])


if __name__ == "__main__":
    main()
