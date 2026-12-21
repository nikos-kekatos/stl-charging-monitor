"""Fresh red team v4 #8b (T5, R4, R5; 2026-11-15), no Julia:
 (1) corner evaluation: for the linear one-RC model with constant current per mode, evaluate V at every corner of the
     parameter box (Rp, tau, vp0, I +- I_TOL per mode, start q) in closed form and derive the same verdicts
     (excluded / possible / unavoidable) as experiments/julia/e1_reach.jl (offline, variant D, 231 steps) and
     e1_online.jl (online at the switch, variant D, 8,802 cycles); compare verdicts and first possible throughput.
 (2) C-rate threshold baseline for the online exclusions: exclude step 2 when C2 <= c, c chosen leave-one-policy-out
     as the largest C2 of the training policies below which no training cycle reaches the limit.
 (3) variant selection out of sample: choose the narrowest of A-D whose envelope covers >= 99 % of the fast-step
     samples in both windows 2-5 and 6-25, then score its offline verdicts against the limit observed in cycles 26-100.
Output: results/reach_checks.json, results/REACH_CHECKS.md"""
import collections, json, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, HERE)
V_LIM, END_MARGIN = 3.5995, 0.5
E = os.path.join(ROOT, "data/processed/ecm")
J = lambda p: json.load(open(p))


def ugrid(qgrid, arr, q, hi):
    g = np.asarray(qgrid); a = np.asarray(arr)
    i0 = np.clip(np.floor(q).astype(int), 0, len(g) - 1); i1 = np.clip(np.ceil(q).astype(int), 0, len(g) - 1)
    return np.maximum(a[i0], a[i1]) if hi else np.minimum(a[i0], a[i1])


def r0(s, q, which):
    qs = min(s["q_switch"], 79.0)
    a, b = s["R0s"][which], s["R0r"][which]
    return a + (b - a) * np.clip((q - qs) / (80.0 - qs), 0.0, 1.0)


def corners_mode(s, band, I, q0s, q1, vp0s, itol):
    """Returns (q_possible, q_unavoidable, end states) over corners; end states are (vp_end per corner, q_end)."""
    qs_eval = np.arange(min(q0s), q1 - END_MARGIN, 0.02)
    if qs_eval.size == 0:
        return None, None, []
    Vhi_max = np.full(qs_eval.size, -np.inf); Vlo_min = np.full(qs_eval.size, np.inf)
    ends = []
    for q0 in q0s:
        for vp0 in vp0s:
            for Rp in s["Rp"]:
                for tau in s["tau"]:
                    for Ii in (I - itol, I + itol):
                        t = np.clip(qs_eval - q0, 0, None) * 3600.0 / (100.0 * Ii)
                        vp = Ii * Rp + (vp0 - Ii * Rp) * np.exp(-t / tau)
                        valid = qs_eval >= q0
                        vhi = ugrid(band["qgrid"], band["U_hi"], qs_eval, True) + Ii * r0(s, qs_eval, 1) + vp
                        vlo = ugrid(band["qgrid"], band["U_lo"], qs_eval, False) + Ii * r0(s, qs_eval, 0) + vp
                        Vhi_max = np.where(valid, np.maximum(Vhi_max, vhi), Vhi_max)
                        Vlo_min = np.where(valid, np.minimum(Vlo_min, vlo), Vlo_min)
                        te = (q1 - q0) * 3600.0 / (100.0 * Ii)
                        ends.append(Ii * Rp + (vp0 - Ii * Rp) * np.exp(-te / tau))
    ip = np.flatnonzero(Vhi_max >= V_LIM); iu = np.flatnonzero(Vlo_min >= V_LIM)
    return (float(qs_eval[ip[0]]) if ip.size else None), (float(qs_eval[iu[0]]) if iu.size else None), ends


def verdict(qp, qu):
    return "unavoidable" if qu is not None else ("possible" if qp is not None else "excluded")


def offline(tag="_D", itol=0.005):
    specs = J(os.path.join(E, f"specs{tag}.json")); reach = J(os.path.join(E, f"e1_reach{tag}.json"))["cells"]
    rmap = {(c["batch"], c["cell"]): c["steps"] for c in reach}
    rows = []
    for s in specs:
        vp0s, q0s = list(s["vp0"]), [0.0, 0.2]
        for k, m in enumerate(s["modes"], start=1):
            qp, qu, ends = corners_mode(s, s, m["I"], q0s if k == 1 else [m["q0"], m["q0"] + 0.05], m["q1"], vp0s, itol)
            vp0s = [min(ends), max(ends)] if ends else vp0s
            jr = rmap[(s["batch"], s["cell"])][k - 1]
            rows.append({"batch": s["batch"], "cell": s["cell"], "step": k, "corner": verdict(qp, qu), "julia": jr["verdict"],
                         "q_possible_corner": qp, "q_possible_julia": jr["q_possible"]})
    return pd.DataFrame(rows)


def online(tag="_D", itol=0.002):
    P = J(os.path.join(E, f"online_problems{tag}.json")); res = J(os.path.join(E, f"online_results{tag}.json"))["results"]
    rmap = {(r["batch"], r["cell"], r["cycle"]): r for r in res}
    rows = []
    for s in P["problems"]:
        b = P["bands"][s["band"]]
        qp, qu, _ = corners_mode(s, b, s["I"], [s["q0"], s["q0"] + 0.05], s["q1"], list(s["vp0"]), itol)
        jr = rmap[(s["batch"], s["cell"], s["cycle"])]
        rows.append({"batch": s["batch"], "cell": s["cell"], "cycle": s["cycle"], "policy": s["policy"], "I": s["I"],
                     "corner": verdict(qp, qu), "julia": jr["verdict"], "q_possible_corner": qp,
                     "q_possible_julia": jr["q_possible"], "obs": jr["obs_vlim"]})
    return pd.DataFrame(rows)


def crate_baseline(O):
    O = O.copy(); O["c_excl"] = False
    for p in O.policy.unique():
        tr = O[O.policy != p]
        lim = tr[tr.obs].I.min()                     # smallest C2 at which a training cycle reached the limit
        O.loc[O.policy == p, "c_excl"] = O.loc[O.policy == p, "I"] < lim
    return O


def observed_26_100(tag):
    import ecm_eval as EV
    from declared_protocol import vlim_step
    reach = J(os.path.join(ROOT, f"results/e1_reach{tag}.json"))["per_step"]
    feat = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv")).set_index(["batch", "cell"])
    cache = {}
    out = []
    for st in reach:
        key = (st["batch"], st["cell"])
        if key not in cache:
            f = feat.loc[key]
            cache[key] = EV.observed_vlim(st["batch"], int(st["cell"]), f.C1, f.Q1, f.C2)
        ev = [(n, q) for n, q in cache[key].get(st["step"], []) if q < st["q1"] - END_MARGIN]
        out.append({**{k: st[k] for k in ("batch", "cell", "step", "verdict")},
                    "obs_2_25": any(2 <= n <= 25 for n, _ in ev), "obs_26_100": any(26 <= n <= 100 for n, _ in ev)})
    return pd.DataFrame(out)


def main():
    L = ["# Reachability checks (experiments/rf_reach_checks.py, fresh red team #8b)", ""]
    res = {}
    F = offline()
    ct = pd.crosstab(F.julia, F.corner)
    dq = (F.q_possible_corner - F.q_possible_julia).dropna()
    res["offline"] = {"crosstab": ct.to_dict(), "agree": int((F.julia == F.corner).sum()), "n": len(F),
                      "q_possible_diff_pct": {"median": float(dq.median()), "min": float(dq.min()), "max": float(dq.max())} if len(dq) else None,
                      "disagree": F[F.julia != F.corner].to_dict("records")}
    L += ["## (1) Corner evaluation vs JuliaReach, offline, variant D (rows Julia, columns corners)", "", ct.to_markdown(), "",
          f"agree {res['offline']['agree']}/{len(F)}; corner minus Julia first possible throughput (pct points): {res['offline']['q_possible_diff_pct']}", "",
          f"disagreements: {res['offline']['disagree']}", ""]
    O = online()
    ct = pd.crosstab(O.julia, O.corner)
    dq = (O.q_possible_corner - O.q_possible_julia).dropna()
    res["online"] = {"crosstab": ct.to_dict(), "agree": int((O.julia == O.corner).sum()), "n": len(O),
                     "q_possible_diff_pct": {"median": float(dq.median()), "p1": float(dq.quantile(0.01)), "p99": float(dq.quantile(0.99))},
                     "corner_excluded_but_observed": int(((O.corner == "excluded") & O.obs).sum())}
    L += ["## (1) Corner evaluation vs JuliaReach, online at the switch, variant D", "", ct.to_markdown(), "",
          f"agree {res['online']['agree']}/{len(O)}; corner minus Julia q_possible: {res['online']['q_possible_diff_pct']}; "
          f"corner exclusions observed: {res['online']['corner_excluded_but_observed']}", ""]
    O = crate_baseline(O)
    je = O.julia == "excluded"
    res["crate"] = {"julia_excluded": int(je.sum()), "julia_excluded_observed": int((je & O.obs).sum()),
                    "crate_excluded": int(O.c_excl.sum()), "crate_excluded_observed": int((O.c_excl & O.obs).sum()),
                    "both": int((je & O.c_excl).sum()), "julia_only": int((je & ~O.c_excl).sum()),
                    "crate_only": int((~je & O.c_excl).sum()), "not_observed": int((~O.obs).sum())}
    L += ["## (2) C-rate threshold baseline at the switch (exclude when C2 < smallest C2 with a limit in other policies)", "",
          *[f"- {k}: {v}" for k, v in res["crate"].items()], ""]
    var = []
    for tag in ("", "_B", "_C", "_D"):
        r = J(os.path.join(ROOT, f"results/e1_reach{tag}.json"))
        cov = r["coverage_by_window"]
        ob = observed_26_100(tag)
        ex = ob.verdict == "excluded"
        var.append({"variant": tag.strip("_") or "A", "width_mV": round(r["width_mV_median"], 1), "cov_2_5": round(cov["2-5"], 4),
                    "cov_6_25": round(cov["6-25"], 4), "cov_26_100_min": round(min(cov["26-50"], cov["51-75"], cov["76-100"]), 4),
                    "selectable": cov["2-5"] >= 0.99 and cov["6-25"] >= 0.99, "excluded": int(ex.sum()),
                    "excluded_obs_26_100": int((ex & ob.obs_26_100).sum()), "excluded_obs_2_25": int((ex & ob.obs_2_25).sum()),
                    "steps_obs_26_100": int(ob.obs_26_100.sum()),
                    "nonexcl_obs_26_100": int((~ex & ob.obs_26_100).sum())})
    V = pd.DataFrame(var)
    sel = V[V.selectable].sort_values("width_mV").iloc[0]["variant"] if V.selectable.any() else None
    res["variants"] = var; res["selected_on_2_25"] = sel
    L += ["## (3) Variant selection on cycles 2-25, scoring on cycles 26-100", "", V.to_markdown(index=False), "",
          f"selected (narrowest with coverage >= 0.99 in 2-5 and 6-25): {sel}", ""]
    json.dump(res, open(os.path.join(ROOT, "results/reach_checks.json"), "w"), indent=1, default=str)
    open(os.path.join(ROOT, "results/REACH_CHECKS.md"), "w").write("\n".join(L) + "\n"); print("\n".join(L))


if __name__ == "__main__":
    main()
