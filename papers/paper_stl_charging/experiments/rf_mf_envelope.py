"""Red-team 2026-11-18, item 4: a model-free lower bound on the first-limit throughput from the recent voltage
curves of the same cell, as a like-for-like comparator of the enclosure's lower bound q_lo.

For each charge, Vmax_k = largest fast-step grid voltage (I > 1.05C, q < 78 %, fresh samples ~G, as in
s4c_headroom.py) in throughput bin [k, k+1) %. For cycle n, env(k) = max over cycles n-10..n-1 of Vmax_k, empty bins
filled by linear interpolation (as the U envelope of s4_predict.py). q_lo_MF(d) = first k with env(k) + d >= V_S,
78 when there is none. Population, limited charges and first episodes as in s4c_headroom.py / s5_calibrate.py.
Reported for a sweep of d and for d matched to the enclosure's flag rate (q_lo < 78): flag rate, precision, misses on
limited charges (q_lo above q_lim + 1 %, the tolerance of s5_calibrate.py), misses of the 144 first episodes, and the
median slack q_lim - q_lo on limited charges; the same for the enclosure.
Output: results/rf_mf_envelope.csv.gz (per cycle Vmax per bin), results/MF_ENVELOPE.md, results/mf_envelope.json
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/rf_mf_envelope.py [--summary]
"""
import json
import os
import sys
from multiprocessing import Pool

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M
import s5_calibrate as C

ROOT = os.path.join(HERE, "..")
W, QCAP, TOL = 10, 78.0, 1.0
NB = 78
OUT = os.path.join(ROOT, "results/rf_mf_envelope.csv.gz")


def job(bc):
    batch, cell = bc
    out = []
    for n, (t, V, I, T) in M.cell_cycles(batch, cell):
        raw = M.charge_raw(t, V, I)
        if raw is None or len(raw[0]) < 10:
            continue
        S = M.grid(*raw)
        m = (S["I"] > 1.05) & (S["q"] < QCAP) & ~S["G"]
        v = np.full(NB, np.nan)
        if m.any():
            b = np.floor(S["q"][m]).astype(int)
            s = pd.Series(S["V"][m]).groupby(b).max()
            v[s.index.to_numpy()] = s.to_numpy()
        out.append([batch, cell, n] + list(np.round(v, 5)))
    return out


def run():
    d = pd.read_csv(os.path.join(M.IET, "data/processed/severson_features.csv"))
    cells = [(x.batch, int(x.cell)) for x in d.itertuples()]
    rows = []
    with Pool(int(os.environ.get("WORKERS", "4"))) as pool:
        for k, r in enumerate(pool.imap_unordered(job, cells)):
            rows += r
            print(k + 1, len(cells), flush=True)
    pd.DataFrame(rows, columns=["batch", "cell", "cycle"] + [f"b{k}" for k in range(NB)]).to_csv(OUT, index=False)
    print("DONE run", len(rows), flush=True)


def summarise():
    H = pd.read_csv(OUT).sort_values(["batch", "cell", "cycle"])
    B = [f"b{k}" for k in range(NB)]
    env = {}
    for (b, c), g in H.groupby(["batch", "cell"]):
        A = g[B].to_numpy()
        cyc = g.cycle.to_numpy()
        for j in range(W, len(g)):
            e = np.nanmax(A[j - W:j], axis=0) if np.isfinite(A[j - W:j]).any() else np.full(NB, np.nan)
            e = pd.Series(e).interpolate(limit_direction="both").to_numpy()
            env[(b, c, int(cyc[j]))] = e
    R = pd.read_csv(os.path.join(ROOT, "results/s4_predictions.csv.gz"))
    R = R[~R[["batch", "cell"]].apply(tuple, axis=1).isin(C.EXCL)]
    R = R[R.q_lo.notna() & (R.cycle > 25)].reset_index(drop=True)
    R["lim"] = R.q_lim < QCAP
    fo = []
    for _, g in R.groupby(["batch", "cell"]):
        lim = g.lim.to_numpy()
        for j in range(10, len(g)):
            if lim[j] and not lim[j - 10:j].any():
                fo.append(g.index[j])
    R["first"] = False
    R.loc[fo, "first"] = True
    E = np.vstack([env.get((r.batch, r.cell, r.cycle), np.full(NB, np.nan)) for r in R.itertuples()])
    have = np.isfinite(E).all(axis=1)
    y = np.minimum(R.q_lim.to_numpy(), QCAP)
    lim, first = R.lim.to_numpy(), R["first"].to_numpy()

    def qlo_mf(dV):
        hit = E + dV >= M.VL_S
        q = np.where(hit.any(axis=1), hit.argmax(axis=1).astype(float), QCAP)
        return np.where(have, q, QCAP)

    def stats(q):
        flag = q < QCAP
        miss = lim & (q > y + TOL)
        return {"flag_rate": float(flag.mean()), "precision": float(lim[flag].mean()) if flag.any() else None,
                "recall_limited": float(flag[lim].mean()), "miss_limited": int(miss.sum()),
                "miss_limited_pct": float(100 * miss[lim].mean()), "first_miss": int((first & ((q > y + TOL) | ~flag)).sum()),
                "slack_median": float(np.median((y - q)[lim])), "slack_p90": float(np.quantile((y - q)[lim], 0.9))}

    out = {"n": int(len(R)), "n_limited": int(lim.sum()), "n_first": int(first.sum()), "env_missing": int((~have).sum()),
           "enclosure": stats(R.q_lo.to_numpy())}
    rate = out["enclosure"]["flag_rate"]
    sweep = {}
    for dmv in (0, 2, 5, 10, 20, 30, 40, 60):
        sweep[str(dmv)] = stats(qlo_mf(dmv / 1000))
    # d matched to the enclosure's flag rate (bisection on d)
    lo, hi = 0.0, 0.2
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        if (qlo_mf(mid) < QCAP).mean() < rate:
            lo = mid
        else:
            hi = mid
    out["matched_d_mV"] = 1000 * hi
    out["matched"] = stats(qlo_mf(hi))
    out["sweep"] = sweep
    # smallest d with no miss on limited charges and no first-episode miss
    for dmv in np.arange(0, 201, 1):
        s = stats(qlo_mf(dmv / 1000))
        if s["miss_limited"] == 0 and s["first_miss"] == 0:
            out["d_no_miss_mV"] = int(dmv)
            out["no_miss"] = s
            break
    # d chosen on cycles 26-100 only (smallest d without a miss there), evaluated on cycles > 100, for both bounds
    young = (R.cycle <= 100).to_numpy()
    def stats_sel(q, sel):
        flag = q < QCAP
        l, f1 = lim & sel, first & sel
        miss = l & (q > y + TOL)
        return {"n": int(sel.sum()), "n_limited": int(l.sum()), "n_first": int(f1.sum()),
                "flag_rate": float(flag[sel].mean()), "precision": float(lim[flag & sel].mean()),
                "miss_limited": int(miss.sum()), "first_miss": int((f1 & ((q > y + TOL) | ~flag)).sum()),
                "slack_median": float(np.median((y - q)[l]))}
    for dmv in np.arange(0, 201, 1):
        q = qlo_mf(dmv / 1000)
        if not (young & lim & (q > y + TOL)).any() and not (young & first & ((q > y + TOL) | (q >= QCAP))).any():
            out["d_young_mV"] = int(dmv)
            out["young_choice_old"] = stats_sel(q, ~young)
            break
    out["enclosure_old"] = stats_sel(R.q_lo.to_numpy(), ~young)
    json.dump(out, open(os.path.join(ROOT, "results/mf_envelope.json"), "w"), indent=1)
    L = ["# Model-free voltage-envelope lower bound vs the enclosure (experiments/rf_mf_envelope.py)", "",
         f"{out['n']} predicted charges (cycles > 25, 120 cells), {out['n_limited']} limited, {out['n_first']} first "
         f"episodes; envelope missing for {out['env_missing']} (bound set to 78 %). Miss = q_lo above q_lim + 1 %;",
         "first_miss counts first episodes not flagged or missed. d values were chosen on these evaluation data.", "",
         "| bound | d (mV) | flag rate | precision | recall limited | misses limited (%) | first-episode misses | slack median | slack p90 |",
         "|---|---|---|---|---|---|---|---|---|"]
    def row(name, d, s):
        return (f"| {name} | {d} | {s['flag_rate']:.4f} | {s['precision']:.4f} | {s['recall_limited']:.4f} | "
                f"{s['miss_limited']} ({s['miss_limited_pct']:.2f}) | {s['first_miss']} | {s['slack_median']:.2f} | {s['slack_p90']:.2f} |")
    L.append(row("enclosure q_lo", "-", out["enclosure"]))
    for k, s in sweep.items():
        L.append(row("model-free", k, s))
    L.append(row("model-free, matched flag rate", f"{out['matched_d_mV']:.1f}", out["matched"]))
    if "no_miss" in out:
        L.append(row("model-free, smallest d without misses", out["d_no_miss_mV"], out["no_miss"]))
    L += ["", f"## d chosen on cycles 26-100 (smallest d without a miss there): {out.get('d_young_mV')} mV; evaluated on cycles > 100", "",
          f"- model-free: {out.get('young_choice_old')}", f"- enclosure: {out['enclosure_old']}"]
    open(os.path.join(ROOT, "results/MF_ENVELOPE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if "--summary" not in sys.argv:
        run()
    summarise()
