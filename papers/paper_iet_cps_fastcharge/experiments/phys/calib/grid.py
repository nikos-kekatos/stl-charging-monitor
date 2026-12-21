"""Grid calibration of the negative particle diffusivity multiplier (rule in calib/RULE.md)."""
import json, os, sys
from multiprocessing import Pool
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, ".."))
from sens import q_hit

KEY = "Negative particle diffusivity [m2.s-1]"
GRID = [1, 1.25, 1.5, 1.75, 2, 2.5, 3]
T = json.load(open(os.path.join(HERE, "target.json")))
POL = T["per_policy"]

def run(args):
    k, p = args
    import sim_charge as S
    if S.SCALE.get(KEY) != k:
        S.SCALE.clear(); S._SIMS.clear(); S.SCALE[KEY] = k
    return k, p["policy"], q_hit(S.simulate(p["C1"], p["Q1"], p["C2"], noise=False))

if __name__ == "__main__":
    with Pool(10) as pool:
        res = pool.map(run, [(k, p) for k in GRID for p in POL], chunksize=4)
    rec = {p["policy"]: p["limited"] for p in POL}
    out = []
    for k in GRID:
        r = {pol: q for kk, pol, q in res if kk == k}
        lim = {pol: q is not None for pol, q in r.items()}
        brier = float(np.mean([(lim[p] - rec[p]) ** 2 for p in rec]))
        qs = [q for q in r.values() if q is not None]
        out.append({"k": k, "brier": round(brier, 4), "share_limited": round(float(np.mean(list(lim.values()))), 3),
                    "q_hit_median": None if not qs else round(float(np.median(qs)), 1), "q_hit": r})
        print(k, out[-1]["brier"], out[-1]["share_limited"], out[-1]["q_hit_median"], flush=True)
    best = min(out, key=lambda o: o["brier"])["brier"]
    sel = min(o["k"] for o in out if o["brier"] <= best + 0.005)
    print("selected k", sel, "| recorded: share cells", round(T["share_cells_limited"], 3),
          "policy-mean", round(float(np.mean(list(rec.values()))), 3), "median q_hit", T["q_hit_quantiles_limited"]["0.5"])
    json.dump({"selected_k": sel, "grid": out}, open(os.path.join(HERE, "grid.json"), "w"), indent=1)
