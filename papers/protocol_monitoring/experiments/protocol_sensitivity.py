"""Sensitivity of the declared-protocol verdicts to the monitor's own settings (after the freeze, exploratory).
Compares the root causes and obligation counts of results/declared_protocol_<tag>.json (EPS_Q 1 / 3 %, level band
2 / 5 %, confirmation time 5 / 15 s; run with --no-dejavu) with the default run (EPS_Q 2 %, band 3 %, 8 s): per root
cause, the cells found and the cells added or lost.
Output: results/protocol_sensitivity.json, results/PROTOCOL_SENSITIVITY.md
usage: .venv/bin/python experiments/protocol_sensitivity.py
"""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PRE = os.environ.get("PREFIX", "")   # "_dl": runs with the corrected deadline (red team v4)
TAGS = {"eps1": "switch band 1 %", "eps3": "switch band 3 %", "band2": "level band 2 %", "band5": "level band 5 %",
        "conf5": "confirmation 5 s", "conf15": "confirmation 15 s"}


def causes(path):
    d = json.load(open(os.path.join(ROOT, path)))
    by = {}
    for r in d["per_cell"]:
        for k, v in r["causes"].items():
            by.setdefault(k, set()).add(f"{r['batch']}/{r['cell']}")
    vl = {f"{r['batch']}/{r['cell']}" for r in d["per_cell"] if r["fastStepNotVoltageLimited"] > 0}
    return by, vl, d["cells_with"], d.get("unobservable_switch_cells")


def main():
    base, base_vl, base_cw, _ = causes(f"results/declared_protocol{PRE}.json")
    out, L = {}, ["# Sensitivity of the declared-protocol verdicts (exploratory)", "",
                  "| Variant | Root cause | Cells | Added | Lost |", "|---|---|---|---|---|"]
    for t, name in TAGS.items():
        p = f"results/declared_protocol{PRE}_{t}.json"
        if not os.path.exists(os.path.join(ROOT, p)):
            continue
        by, vl, cw, unobs = causes(p)
        rec = {}
        for k in sorted(set(base) | set(by)):
            a, b = base.get(k, set()), by.get(k, set())
            rec[k] = {"cells": len(b), "added": sorted(b - a), "lost": sorted(a - b)}
            L.append(f"| {name} | {k} | {len(b)} (default {len(a)}) | {', '.join(sorted(b - a)) or '-'} | {', '.join(sorted(a - b)) or '-'} |")
        rec["voltage_limited_cells"] = {"cells": len(vl), "added": sorted(vl - base_vl), "lost": sorted(base_vl - vl)}
        L.append(f"| {name} | voltage-limited (observation) | {len(vl)} (default {len(base_vl)}) | {', '.join(sorted(vl - base_vl)) or '-'} | {', '.join(sorted(base_vl - vl)) or '-'} |")
        rec["cells_with"] = cw
        rec["unobservable_switch_cells"] = unobs
        out[t] = rec
    json.dump(out, open(os.path.join(ROOT, f"results/protocol_sensitivity{PRE}.json"), "w"), indent=1)
    open(os.path.join(ROOT, f"results/PROTOCOL_SENSITIVITY{PRE}.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
