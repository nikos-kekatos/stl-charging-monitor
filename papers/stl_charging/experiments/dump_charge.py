"""Print the segment structure of one charge (debug aid). usage: python dump_charge.py batch cell cycle"""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, __import__("os").path.dirname(__file__))
import stl_monitor as M
b, c, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
d = pd.read_csv(M.COMP + "/data/processed/severson_features.csv").set_index(["batch", "cell"])
r = d.loc[(b, c)]
for cyc, (t, V, I, T) in M.cell_cycles(b, c):
    if cyc != n:
        continue
    ts, V, I, q = M.charge_raw(t, V, I)
    cls = np.where(I < 0.05, "rest", np.where(V >= M.VLIM, "LIM", "cc"))
    i, out = 0, []
    while i < len(I):
        k = i
        while k + 1 < len(I) and cls[k + 1] == cls[i] and abs(I[k + 1] - I[i]) < 0.15 * max(I[i], 0.3):
            k += 1
        out.append(f"{cls[i]} t{ts[i]-ts[0]:.0f}-{ts[k]-ts[0]:.0f} q{q[i]:.2f}-{q[k]:.2f} I{I[i]:.2f}..{I[k]:.2f} V{V[k]:.3f} n{k-i+1}")
        i = k + 1
    print(r.policy, "C1", r.C1, "Q1", r.Q1, "C2", r.C2)
    print("\n".join(out[:60]))
    res, S = M.monitor_charge(t, V, I, r.C1, r.Q1, r.C2)
    print(res)
