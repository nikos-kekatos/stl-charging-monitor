"""E1 stage 2 (after the freeze, exploratory): validate the reachable voltage envelopes and compare the E1
verdicts with the voltage-limited steps observed by the Phase 2 monitor.

Set validity: fraction of fast-step samples (V < 3.59 V) of cycles 2-5 and of cycles 6-100 inside the envelope
of the cell's own step (the band used for the cell excludes its policy). Envelope width per step.
Verdicts against observations (protocol logs, Phase 2 abstraction): per cell and fast step, whether a vlim event
occurs in cycles 2-5 and in cycles 6-100, and the throughput at the first one.

Output: results/e1_reach.json, results/E1_REACH.md
usage: .venv/bin/python experiments/ecm_eval.py
"""
import collections
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from declared_protocol import vlim_step

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
E = os.path.join(ROOT, "data/processed/ecm")
LOGS = os.path.join(ROOT, "experiments/out/protocol_logs")
END_MARGIN = 0.5      # per cent; the verdicts concern the step up to q1 - END_MARGIN (julia/e1_reach.jl)


def observed_vlim(b, c, C1, Q1, C2):
    """{declared step: [(cycle, q)]} of the voltage-limit events in the protocol log (cycles >= 2)."""
    out = collections.defaultdict(list)
    cyc = 0
    for line in open(os.path.join(LOGS, f"{b}_cell{c:03d}.csv")):
        x = line.strip().split(",")
        if x[0] == "cycle":
            cyc = int(x[1])
        elif x[0] == "vlim" and cyc >= 2:
            q = int(x[2]) / 10
            out[vlim_step(int(x[1]), q, C1, Q1, C2)].append((cyc, q))
    return out


def summarise_obs(ev, q1):
    """Observed limit within the verdict window (before q1 - END_MARGIN, as the verdicts are defined), split into
    cycles 2-5 and 6-100; events at the planned end are counted separately (deep review 2026-10-25)."""
    win = [(n, q) for n, q in ev if q < q1 - END_MARGIN]
    return {"early": any(2 <= n <= 5 for n, _ in win), "late": any(n >= 6 for n, _ in win),
            "q_first": win[0][1] if win else None, "cycles": len({n for n, _ in win}),
            "at_end_cycles": len({n for n, q in ev if q >= q1 - END_MARGIN})}


def auc_margin(t):
    """AUC of the margin (planned end minus first possible throughput; -1 when excluded) for observed steps."""
    from sklearn.metrics import roc_auc_score
    m = np.where(t.verdict == "excluded", -1.0, t.q1 - t.q_possible.astype(float).fillna(t.q1))
    return float(roc_auc_score(t.observed_any, m)) if t.observed_any.nunique() == 2 else None


def inside(env, q, V):
    e = np.asarray(env)
    m = (e[:, 0] <= q) & (q <= e[:, 1])
    if not m.any():
        return None
    return bool(e[m, 2].min() <= V <= e[m, 3].max()), float(e[m, 3].max() - e[m, 2].min())


WINDOWS = [(2, 5), (6, 25), (26, 50), (51, 75), (76, 100)]


def env_grid(env, q0, q1, res=0.1):
    """Envelope of one step on a q grid: lowest V_lo and highest V_hi over the reach sets meeting each point."""
    g = np.arange(q0, q1 + res, res)
    lo = np.full(g.size, np.inf); hi = np.full(g.size, -np.inf)
    for qa, qb, vl, vh in env:
        m = (g >= qa) & (g <= qb)
        lo[m] = np.minimum(lo[m], vl); hi[m] = np.maximum(hi[m], vh)
    return g, lo, hi


def coverage_by_window(r, C):
    """Fraction of fast-step samples (I > 1.05C, V < 3.59 V) inside the envelope, per cycle window."""
    out = {w: [0, 0] for w in WINDOWS}
    per = []
    Cg = C.groupby(["batch", "cell"])
    for x in r["cells"]:
        g = Cg.get_group((x["batch"], x["cell"]))
        g = g[(g.I > 1.05) & (g.V < 3.59)]
        for st in x["steps"]:
            q0, q1, I = st["q0"], st["q1"], st["I"]
            gs = g[(g.q >= q0 + 0.5) & (g.q <= q1 - 0.5) & (np.abs(g.I - I) <= 0.05 * I)]
            if gs.empty:
                continue
            grid, lo, hi = env_grid(st["envelope"], q0, q1)
            k = np.clip(np.round((gs.q.values - q0) / 0.1).astype(int), 0, grid.size - 1)
            ok = (gs.V.values >= lo[k]) & (gs.V.values <= hi[k])
            for w in WINDOWS:
                m = (gs.cycle.values >= w[0]) & (gs.cycle.values <= w[1])
                out[w][0] += int(ok[m].sum()); out[w][1] += int(m.sum())
                if m.any():
                    per.append({"batch": x["batch"], "cell": x["cell"], "step": st["step"], "window": f"{w[0]}-{w[1]}",
                                "coverage": float(ok[m].mean()), "below": float((gs.V.values[m] < lo[k][m]).mean()),
                                "above": float((gs.V.values[m] > hi[k][m]).mean())})
    return {f"{w[0]}-{w[1]}": (v[0] / v[1] if v[1] else None) for w, v in out.items()}, per


def main():
    tag = os.environ.get("TAG", "")
    r = json.load(open(os.path.join(E, f"e1_reach{tag}.json")))
    U = pd.read_csv(os.path.join(E, "U_obs.csv.gz"))
    s = np.load(os.path.join(E, "samples_c2-5.npz"))
    S = pd.DataFrame({k: s[k] for k in s.files})
    pol = pd.read_csv(os.path.join(ROOT, "data/processed/severson_features.csv")).set_index(["batch", "cell"])
    rows, cover = [], []
    for x in r["cells"]:
        b, c = x["batch"], x["cell"]
        pc = pol.loc[(b, c)]
        obs = observed_vlim(b, c, pc.C1, pc.Q1, pc.C2)
        g = S[(S.batch == b) & (S.cell == c)]
        for st in x["steps"]:
            k, q0, q1 = st["step"], st["q0"], st["q1"]
            o = summarise_obs(obs.get(k, []), q1)
            gs = g[(g.q >= q0 + 0.5) & (g.q <= q1 - 0.5)]
            hits = [inside(st["envelope"], q, V) for q, V in zip(gs.q, gs.V)]
            hits = [h for h in hits if h is not None]
            cov = float(np.mean([h[0] for h in hits])) if hits else None
            width = float(np.median([h[1] for h in hits])) if hits else None
            rows.append({"batch": b, "cell": c, "policy": x["policy"], "step": k, "I": st["I"], "q0": q0, "q1": q1,
                         "verdict": st["verdict"], "q_possible": st["q_possible"], "q_unavoidable": st["q_unavoidable"],
                         "vlim_c2_5": o["early"], "vlim_c6_100": o["late"], "vlim_cycles": o["cycles"],
                         "q_first_vlim": o["q_first"], "vlim_at_end_cycles": o["at_end_cycles"], "coverage_c2_5": cov, "width_mV": None if width is None else 1e3 * width,
                         "n_samples": len(hits)})
    C = np.load(os.path.join(E, "charge_c1-100.npz"))
    C = pd.DataFrame({k: C[k] for k in C.files})
    cov_w, cov_per = coverage_by_window(r, C)
    cp = pd.DataFrame(cov_per)
    t = pd.DataFrame(rows)
    t["observed_any"] = t.vlim_c2_5 | t.vlim_c6_100
    ct = pd.crosstab(t.verdict, [t.vlim_c2_5], margins=True)
    ct2 = pd.crosstab(t.verdict, [t.observed_any], margins=True)
    poss = t[t.verdict != "excluded"]
    consistent_q = poss[poss.q_first_vlim.notna()]
    out = {"steps": len(t), "seconds_julia": r["seconds"],
           "verdict_vs_vlim_c2_5": ct.to_dict(), "verdict_vs_vlim_any": ct2.to_dict(),
           "excluded_but_observed_c2_5": t[(t.verdict == "excluded") & t.vlim_c2_5][["batch", "cell", "policy", "step"]].to_dict("records"),
           "excluded_but_observed_any": t[(t.verdict == "excluded") & t.observed_any][["batch", "cell", "policy", "step", "q_first_vlim"]].to_dict("records"),
           "unavoidable_not_observed": t[(t.verdict == "unavoidable") & ~t.observed_any][["batch", "cell", "policy", "step"]].to_dict("records"),
           "steps_limit_only_at_planned_end": t[(t.vlim_at_end_cycles > 0) & ~t.observed_any][["batch", "cell", "policy", "step", "verdict"]].to_dict("records"),
           "auc_margin_all_steps": auc_margin(t),
           "observed_before_first_possible_q": int((consistent_q.q_first_vlim + 0.5 < consistent_q.q_possible).sum()),
           "coverage_c2_5_median": float(t.coverage_c2_5.median()), "coverage_c2_5_mean": float(t.coverage_c2_5.mean()),
           "coverage_c2_5_steps_below_95": int((t.coverage_c2_5 < 0.95).sum()),
           "width_mV_median": float(t.width_mV.median()),
           "coverage_by_window": cov_w,
           "steps_below_95_by_window": cp.assign(b=cp.coverage < 0.95).groupby("window").b.sum().astype(int).to_dict(),
           "outside_direction_by_window": cp.groupby("window")[["below", "above"]].mean().round(4).to_dict(),
           "margin_to_end_possible_pct_by_observed": t[t.verdict == "possible"].assign(m=lambda z: z.q1 - z.q_possible)
               .groupby("observed_any").m.describe().round(2).to_dict(),
           "per_step": rows}
    json.dump(out, open(os.path.join(ROOT, f"results/e1_reach{tag}.json"), "w"), indent=1, default=str)
    L = ["# E1: reachability of the voltage limit before the planned end of each fast step (exploratory)", "",
         f"steps {len(t)}; JuliaReach time {r['seconds']:.1f} s for all cells", "",
         "## Verdict against observed voltage-limited steps (cycles 2-5)", "", ct.to_markdown(), "",
         "## Verdict against observed voltage-limited steps (cycles 2-100)", "", ct2.to_markdown(), "",
         f"- excluded but observed (cycles 2-5): {out['excluded_but_observed_c2_5']}",
         f"- excluded but observed (any): {out['excluded_but_observed_any']}",
         f"- unavoidable but never observed: {out['unavoidable_not_observed']}",
         f"- limit only at the planned end (outside the verdict window): {out['steps_limit_only_at_planned_end']}",
         f"- AUC of the margin over all steps (observed in cycles 2-100): {out['auc_margin_all_steps']}",
         f"- observed at a throughput below the first possible one: {out['observed_before_first_possible_q']}",
         "", "## Set validity (cycles 2-5, own policy left out of the band)", "",
         f"- coverage median {out['coverage_c2_5_median']:.3f}, mean {out['coverage_c2_5_mean']:.3f}; steps below 95 %: {out['coverage_c2_5_steps_below_95']}",
         f"- envelope width median {out['width_mV_median']:.0f} mV",
         f"- coverage by cycle window (all fast-step samples at the declared current): {out['coverage_by_window']}",
         f"- steps with coverage below 95 % by window: {out['steps_below_95_by_window']}",
         f"- mean fraction below / above the envelope by window: {out['outside_direction_by_window']}", "",
         f"- distance from the first possible throughput to the planned end, by observed: {out['margin_to_end_possible_pct_by_observed']}"]
    open(os.path.join(ROOT, f"results/E1_REACH{tag}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
