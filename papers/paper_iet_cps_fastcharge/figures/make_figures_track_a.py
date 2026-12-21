"""Figure data for the Track A sections (after the freeze). E1 envelope of one fast step (TAG, variant C by default) with the
measured voltage of two cycles. Output: figures/fig_e1_env.dat, figures/fig_e1_meas.dat, figures/figures_track_a.json
usage: .venv/bin/python figures/make_figures_track_a.py"""
import json, os, sys
import numpy as np, pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "experiments"))
from ecm_eval import env_grid
B, C, STEP, CYC = "2017-06-30", 0, 2, (3, 80)
TAG = os.environ.get("TAG", "_C")
r = json.load(open(os.path.join(ROOT, f"data/processed/ecm/e1_reach{TAG}.json")))
x = next(c for c in r["cells"] if c["batch"] == B and c["cell"] == C)
st = next(s for s in x["steps"] if s["step"] == STEP)
g, lo, hi = env_grid(st["envelope"], st["q0"], st["q1"], res=0.5)
m = np.isfinite(lo) & np.isfinite(hi)
pd.DataFrame({"q": g[m], "lo": np.minimum(lo[m], 3.70), "hi": np.minimum(hi[m], 3.70)}).to_csv(
    os.path.join(ROOT, "figures/fig_e1_env.dat"), sep=" ", index=False)
D = np.load(os.path.join(ROOT, "data/processed/ecm/charge_c1-100.npz"))
D = pd.DataFrame({k: D[k] for k in D.files})
rows = []
for n in CYC:
    s = D[(D.batch == B) & (D.cell == C) & (D.cycle == n) & (D.q >= st["q0"]) & (D.q <= st["q1"]) & (D.I > 1.05)]
    rows.append(s[["q", "V"]].assign(cycle=n))
M = pd.concat(rows)
M.to_csv(os.path.join(ROOT, "figures/fig_e1_meas.dat"), sep=" ", index=False)
meta = {"batch": B, "cell": C, "policy": x["policy"], "step": STEP, "I": st["I"], "q0": st["q0"], "q1": st["q1"],
        "verdict": st["verdict"], "q_possible": st["q_possible"], "cycles": CYC, "variant": TAG}
json.dump(meta, open(os.path.join(ROOT, "figures/figures_track_a.json"), "w"), indent=1)
print(meta)
