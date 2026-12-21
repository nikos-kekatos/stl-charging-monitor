"""Fresh red team v4 #12 (R8, R9; 2026-11-15): 95 % intervals for the detection fractions of main_v4 Tables 5, 6, 7, 8, 9.
Wilson score interval on runs; cluster bootstrap (B = 2000, seed 20261115) over policies (Table 5) or cells (Table 6)
where per-run records exist. Simulator (Table 8) and UConn (Table 9) results exist only as fractions, so k = round(p n)
and Wilson on runs is given, plus a conservative Wilson with n = 61 policies for the simulator (3 dependent charges
per policy). Table 7: learned detectors with the 105-run denominator (runs without a feature vector count as misses).
Output: results/ci_tables_v4.json, results/CI_TABLES_v4.md"""
import json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import ci
ci.RNG = np.random.default_rng(20261115)
J = lambda p: json.load(open(os.path.join(ROOT, p)))
fmt = lambda k, n, w: f"{k}/{n} = {k / n:.3f} [{w[0]:.3f}, {w[1]:.3f}]"
out, L = {}, ["# 95 % intervals for Tables 5-9 of main_v4 (experiments/rf_ci_tables.py)", ""]

# Table 5
R = pd.DataFrame(J("results/fault_injection_f2bx_dl.json")["runs_detail"])
R["BMSc"] = R.BMS & ~R.base_BMS; R["STATICc"] = R.STATIC & ~R.base_STATIC
qs = {s["fault"]: s for s in J("results/e1_qstatic_f2bx.json")["recorded"]["summary"]}
rows = []
for f, g in R.groupby("fault"):
    row = {"fault": f}
    for m, col in (("BMS", "BMSc"), ("Static", "STATICc"), ("Protocol", "PROTO")):
        k, n = int(g[col].sum()), len(g)
        cb = ci.cluster_boot(g[col].values, g.policy.values)
        row[m] = fmt(k, n, ci.wilson(k, n)) + f" boot [{cb[0]:.3f}, {cb[1]:.3f}]"
    s = qs.get(f)
    if s:
        k = int(round(s["QSTATIC"] * s["n"])); row["Thr."] = fmt(k, s["n"], ci.wilson(k, s["n"]))
    rows.append(row)
T5 = pd.DataFrame(rows); out["table5"] = rows
L += ["## Table 5 (recorded cycle 50; BMS and static credited against the unedited cycle; boot = cluster bootstrap over policies)", "", T5.to_markdown(index=False), ""]

# Table 6
S = pd.DataFrame(J("results/v4_switch_sweep_dl.json")["runs_detail"])
S = S[S.fault.isin(["F2a", "F2b"])]
rows = []
for (f, m), g in S.groupby(["fault", "mag"]):
    cl = (g.batch + "/" + g.cell.astype(str)).values
    row = {"fault": f, "shift": m}
    for col in ("PROTO_conclusive", "PROTO", "QS_3", "QS_1"):
        k, n = int(g[col].sum()), len(g)
        row[col] = fmt(k, n, ci.wilson(k, n))
    rows.append(row)
T6 = pd.DataFrame(rows); out["table6"] = rows
L += ["## Table 6 (switch sweep, cycle 50; one run per cell, so the Wilson interval is the cell-level interval)", "", T6.to_markdown(index=False), ""]

# Table 7
ml = J("results/ml_validation_f2bx.json")["PHYS0"]["detection"]; e2 = J("results/e2b_ml_heldout_f2bx.json")["CELL"]["detection"]
rows = []
for f in sorted(ml):
    row = {"fault": f, "n_features": ml[f]["n"]}
    for name, src in (("LOF other", ml[f]["LOF"]), ("AE other", ml[f]["AUTOENC"]), ("LOF own", e2[f]["LOF"]), ("AE own", e2[f]["AUTOENC"])):
        nn = ml[f]["n"] if "other" in name else e2[f]["n"]
        k = int(round(src * nn)); row[name] = fmt(k, 105, ci.wilson(k, 105)) + (f" (was {src:.3f} of {nn})" if nn != 105 else "")
    rows.append(row)
T7 = pd.DataFrame(rows); out["table7"] = rows
L += ["## Table 7 (learned detectors, denominator 105; runs without a feature vector are misses)", "", T7.to_markdown(index=False), ""]

# Table 8
rows = []
for reg in ("calibrated", "uncalibrated"):
    for s in J("results/v4_sim_deadline.json")[reg]["summary"]:
        for col in ("PROTO_conclusive", "PROTO"):
            if col not in s: continue
            k = int(round(s[col] * s["n"]))
            kp = int(round(s[col] * 61))
            rows.append({"regime": reg, "fault": s["fault"], "metric": col, "runs": fmt(k, s["n"], ci.wilson(k, s["n"])),
                         "conservative n=61": f"[{ci.wilson(kp, 61)[0]:.3f}, {ci.wilson(kp, 61)[1]:.3f}]"})
    fa = J("results/v4_sim_deadline.json")[reg]["false_alarms"]
    rows.append({"regime": reg, "fault": "nominal", "metric": "false alarm", "runs": fmt(fa, 183, ci.wilson(fa, 183)),
                 "conservative n=61": ""})
T8 = pd.DataFrame(rows); out["table8"] = rows
L += ["## Table 8 (simulator; per-run records not stored, k = round(p n))", "", T8.to_markdown(index=False), ""]

# Table 9
rows = []
for s in J("results/uconn_faults_nodecl.json")["without_decl"]:
    row = {"fault": s["fault"]}
    for col in ("proto", "static", "bms"):
        k = int(round(s[col] * s["n"])); row[col] = fmt(k, s["n"], ci.wilson(k, s["n"]))
    rows.append(row)
T9 = pd.DataFrame(rows); out["table9"] = rows
L += ["## Table 9 (UConn, without declaration; names F1-F10 of the result file)", "", T9.to_markdown(index=False), ""]
json.dump(out, open(os.path.join(ROOT, "results/ci_tables_v4.json"), "w"), indent=1)
open(os.path.join(ROOT, "results/CI_TABLES_v4.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))
