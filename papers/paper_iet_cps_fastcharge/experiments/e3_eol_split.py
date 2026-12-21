"""E3 follow-up: verdict share of charges with and without a voltage-limited fast step, by band of cycles,
for the cells without a deviation found in cycles 1-100. Input results/e3_eol.json; output results/E3_EOL_SPLIT.md."""
import json, os
import pandas as pd
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = json.load(open(os.path.join(ROOT, "results/e3_eol.json")))
known = {tuple(x) for x in R["known_deviation_cells"]}
BINS = [(1, 100), (101, 200), (201, 400), (401, 700), (701, 1000), (1001, 99999)]
rows = []
for lo, hi in BINS:
    a = {"vlim": [0, 0], "novlim": [0, 0]}
    for x in R["per_cell"]:
        if (x["batch"], x["cell"]) in known:
            continue
        vl, vc = set(x["vlim_cycles"]), {int(k) for k in x["verdict_cycles"]}
        for c in x["cycles"]:
            if lo <= c <= hi:
                k = "vlim" if c in vl else "novlim"
                a[k][0] += 1; a[k][1] += c in vc
    rows.append({"cycles": f"{lo}-{hi if hi < 99999 else 'end'}",
                 "charges_vlim": a["vlim"][0], "verdict_pct_vlim": round(100 * a["vlim"][1] / max(a["vlim"][0], 1), 2),
                 "charges_no_vlim": a["novlim"][0], "verdict_pct_no_vlim": round(100 * a["novlim"][1] / max(a["novlim"][0], 1), 2),
                 "verdicts_no_vlim": a["novlim"][1]})
T = pd.DataFrame(rows)
tot = {k: int(T[k].sum()) for k in ("charges_vlim", "charges_no_vlim", "verdicts_no_vlim")}
late = T.iloc[1:]
s = (f"cycles > 100, other cells: verdict share {100 * (late.verdict_pct_vlim * late.charges_vlim).sum() / late.charges_vlim.sum() / 100:.2f} % "
     f"with a voltage-limited fast step ({int(late.charges_vlim.sum())} charges), "
     f"{100 * late.verdicts_no_vlim.sum() / late.charges_no_vlim.sum():.2f} % without ({int(late.charges_no_vlim.sum())} charges)")
open(os.path.join(ROOT, "results/E3_EOL_SPLIT.md"), "w").write("# E3 split by voltage-limited fast step (experiments/e3_eol_split.py)\n\n"
    + T.to_markdown(index=False) + "\n\n" + s + "\n")
print(T.to_markdown(index=False)); print(s)
