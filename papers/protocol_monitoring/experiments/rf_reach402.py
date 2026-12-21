"""Readability review M4 (2026-11-17): observed outcome of the online corner verdicts (variant D, at the switch).
Reuses rf_reach_checks.online() unchanged (same inputs as results/REACH_CHECKS.md (1) online) and cross-tabulates the
corner verdict and the JuliaReach verdict against the observed voltage limit (obs_vlim of online_results_D.json).
Output: results/REACH402.md, results/reach402.json"""
import json, os, sys
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
import rf_reach_checks as RC

O = RC.online("_D")
O["obs"] = O["obs"].astype(bool)
ct_c = pd.crosstab(O.corner, O.obs)
ct_j = pd.crosstab(O.julia, O.obs)
ct_cj = pd.crosstab([O.julia, O.corner], O.obs)
res = {"n": int(len(O)), "corner_x_obs": ct_c.to_dict(), "julia_x_obs": ct_j.to_dict(),
       "corner_unavoidable": int((O.corner == "unavoidable").sum()),
       "corner_unavoidable_observed": int(((O.corner == "unavoidable") & O.obs).sum()),
       "corner_excluded": int((O.corner == "excluded").sum()),
       "corner_excluded_observed": int(((O.corner == "excluded") & O.obs).sum()),
       "julia_possible_corner_unavoidable": int(((O.julia == "possible") & (O.corner == "unavoidable")).sum()),
       "julia_possible_corner_unavoidable_observed": int(((O.julia == "possible") & (O.corner == "unavoidable") & O.obs).sum()),
       "limited_cycles": int(O.obs.sum())}
json.dump(res, open(os.path.join(ROOT, "results/reach402.json"), "w"), indent=1, default=str)
L = ["# Online corner and JuliaReach verdicts against the observed limit (variant D, at the switch)", "",
     "experiments/rf_reach402.py (rf_reach_checks.online('_D'); inputs data/processed/ecm/online_problems_D.json, "
     "online_results_D.json; obs = obs_vlim)", "",
     f"cycles: {res['n']}; observed limited cycles: {res['limited_cycles']}", "",
     "## Corner verdict x observed limit", "", ct_c.to_markdown(), "",
     "## JuliaReach verdict x observed limit", "", ct_j.to_markdown(), "",
     "## (JuliaReach, corner) x observed limit", "", ct_cj.to_markdown(), "",
     f"- corner unavoidable: {res['corner_unavoidable']}, of which observed: {res['corner_unavoidable_observed']}",
     f"- corner excluded: {res['corner_excluded']}, of which observed: {res['corner_excluded_observed']}",
     f"- JuliaReach possible / corner unavoidable: {res['julia_possible_corner_unavoidable']}, of which observed: "
     f"{res['julia_possible_corner_unavoidable_observed']}"]
open(os.path.join(ROOT, "results/REACH402.md"), "w").write("\n".join(L) + "\n")
print("\n".join(L))
