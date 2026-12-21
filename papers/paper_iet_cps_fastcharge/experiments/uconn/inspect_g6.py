"""Inspect the G6 charges with cvHeld / cvMonotone violations (red team v3, 2026-11-01).

Output: results/UCONN_G6_INSPECT.md. usage: python3 experiments/uconn/inspect_g6.py
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import one_step as O

ROOT = os.path.join(HERE, "..", "..")


def main():
    d = json.load(open(os.path.join(ROOT, "results/uconn_onestep.json")))
    hits = [x for x in d["charges"] if x["group"] == "G6" and {"cvHeld", "cvMonotone"} & set(x["proto"])]
    fl = {(c, n): (src, m) for g, c, n, src, m in O.files() if g == "G6"}
    L = ["# G6 charges with cvHeld / cvMonotone violations", "", "experiments/uconn/inspect_g6.py", ""]
    for x in hits:
        src, m = fl[(x["cell"], x["file"])]
        ts, V, I, phase = O.load(src, m)
        ch = [(i, j) for i, j in O.charges(ts, V, I) if float(ts[i]) == x["start"]][0]
        t, v, i = ts[ch[0]:ch[1]] - ts[ch[0]], V[ch[0]:ch[1]], I[ch[0]:ch[1]]
        C = d["declared"][x["group"]] if isinstance(d["declared"], dict) else None
        h = O.proto(x["cc_level"] if C is None else C, ts[ch[0]:ch[1]], V[ch[0]:ch[1]], I[ch[0]:ch[1]])
        kcv = int(np.argmax(v >= O.VLIM)) if (v >= O.VLIM).any() else None
        L += [f"## {x['cell']} file {x['file']}, charge start {x['start']:.0f}, {len(t)} samples", "",
              f"verdicts (obligation, s after start): {[(p, round(tt - ts[ch[0]], 1)) for p, tt in h]}",
              f"CC level {x['cc_level']:.3f} A; first sample >= 3.59 V at {t[kcv]:.0f} s" if kcv is not None else "no CV",
              "", "samples from 10 s before CV entry to 60 s after the first CV violation (t s, V, I A):", ""]
        tv = [tt - ts[ch[0]] for p, tt in h if p in ("cvHeld", "cvMonotone")]
        lo = t[kcv] - 10 if kcv is not None else 0
        hi = (min(tv) + 60) if tv else lo + 120
        sel = (t >= lo) & (t <= hi)
        L += [f"    {a:7.0f} {b:.4f} {c:.3f}" for a, b, c in zip(t[sel], v[sel], i[sel])][:120] + [""]
    open(os.path.join(ROOT, "results/UCONN_G6_INSPECT.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L)[:6000])


if __name__ == "__main__":
    main()
