import sys, numpy as np, pandas as pd
sys.path.insert(0, sys.argv[1]); from load import load
d = load(sys.argv[2]); cid = list(d)[0]; D = d[cid]["data"]
for c in map(int, sys.argv[3:]):
    x = D[c]; ch = x[~x.Status.str.contains("discharge")].reset_index(drop=True)
    k = int((ch["Current (mA)"] > 3000).values.nonzero()[0][-1])
    print(f"-- cycle {c}"); print(ch.iloc[max(0, k - 3):k + 8].to_string())
    print("charge end:", ch.iloc[-3:].to_string(header=False))
# cycle count where 5C step first ends below 850 mAh
first = None
for c in sorted(D):
    x = D[c]; ch = x[~x.Status.str.contains("discharge")]; f = ch["Current (mA)"] > 3000
    if f.any() and ch["Capacity (mAh)"][f].iloc[-1] < 850: first = c; break
print("first cycle with 5C step ending <850 mAh:", first, "of", len(D))
