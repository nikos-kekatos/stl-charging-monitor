import sys, numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1]); from load import load
for f in sys.argv[2:]:
    d = load(f); cid = list(d)[0]; D = d[cid]["data"]; cyc = sorted(D)
    print(f"\n== {cid}: {len(cyc)} cycles; dq first/last {d[cid]['dq'][cyc[0]]:.3f}/{d[cid]['dq'][cyc[-1]]:.3f}; rul[1]={d[cid]['rul'][cyc[0]]}")
    if f.endswith("2-5.pkl"):
        x = D[cyc[1]]; print(x.Status.unique()); print(x.head(3).to_string())
    rows = []
    for c in cyc[:: max(1, len(cyc) // 12)] + [cyc[-1]]:
        x = D[c]; ch = x[x.Status.str.contains("charge") & ~x.Status.str.contains("discharge", case=False)]
        I = ch["Current (mA)"].values; V = ch["Voltage (V)"].values; Q = ch["Capacity (mAh)"].values; t = ch["Time (s)"].values
        fast = I > 3000
        if not fast.any(): rows.append((c, None)); continue
        Vf = V[fast]; Qsw = Q[fast][-1]; dt = np.diff(t[fast])
        # taper inside fast step: current below 5.3 A while V at limit before Q reaches 860 mAh
        hit = (V >= 3.599) & (Q < Qsw + 1)
        rows.append(dict(cycle=c, n=len(ch), fast_n=int(fast.sum()), I_fast_med=np.median(I[fast]), Vmax_fast=Vf.max(),
                         Q_switch=Qsw, dt_med=np.median(dt) if len(dt) else np.nan, n_at_lim_in_fast=int((V[fast] >= 3.599).sum()),
                         I_min_mid=I[(I > 1300)].min() if (I > 1300).any() else np.nan,
                         statuses="|".join(ch.Status.unique())))
    print(pd.DataFrame([r for r in rows if isinstance(r, dict)]).round(3).to_string())
