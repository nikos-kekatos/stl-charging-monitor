"""Phase 5 (after the freeze, exploratory): requirements coverage and vacuity.

For every monitored obligation: activations on the recorded logs (how often its antecedent occurs, so a
satisfied verdict is not vacuous), violations on the recorded data (cells / cycles), and which injected faults
of results/fault_injection.json it detects. Obligations that the telemetry cannot support are listed with the
reason. Inputs: experiments/out/protocol_logs/*.csv, results/declared_protocol.json, results/fault_injection.json,
results/relational.json, results/e1_reach_C.json.
Output: results/coverage.json, results/COVERAGE.md
usage: .venv/bin/python experiments/coverage_table.py
"""
import collections
import json
import os

import pandas as pd

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOGS = os.path.join(ROOT, "experiments/out/protocol_logs")

UNOBSERVABLE = [
    ("Thermal response to current (heating bounded by current)", "one surface sensor at about 5 s, one chamber temperature; no property and no validated thermal model"),
    ("Absolute temperature limit during charge", "never approached in the data, so an always-satisfied limit carries no evidence"),
    ("State of charge from an independent measurement", "charge throughput is integrated from the same current sensor (a current bias moves both)"),
    ("Commanded versus delivered current", "the cycler command log is not in the data; the declared policy string stands in for the command"),
    ("Rest duration after the fast steps", "not part of the declared policy; differs by batch (56, 296, 10 s)"),
    ("Sensor plausibility (stuck or spoofed sensor)", "no redundant sensor; a stuck temperature sensor (F7) is not detected"),
]


def activations():
    a = collections.Counter()
    for f in os.listdir(LOGS):
        band, started, cyc_bands = collections.defaultdict(list), set(), set()
        for line in open(os.path.join(LOGS, f)):
            x = line.strip().split(",")
            n = x[0]
            if n == "band":
                band[int(x[1])].append((int(x[2]), int(x[3])))
            elif n == "cycle":
                a["cycles"] += 1
                started, cyc_bands = set(), set()
            elif n == "steplevel":
                a["levelDeclared"] += 1
            elif n == "levelconf":
                a["levelConfirmed"] += 1
            elif n == "stepstart":
                a["noExtraStep"] += 1
                started.add(int(x[1]))
                if int(x[1]) in band:
                    a["startInBand"] += 1
            elif n == "soc":
                q = int(x[1])
                for k, bs in band.items():
                    if k not in cyc_bands and all(h < q for _, h in bs):
                        cyc_bands.add(k)
                        a["switchDeadline"] += 1          # one decision point per declared transition and cycle
            elif n == "cv":
                a["tailBeforeCv"] += 1
            elif n == "vlim":
                pass
    a["noDataGap"] = a["cycles"]
    a["fastStepNotVoltageLimited"] = a["cycles"]
    a["startInconclusive"] = a["startInBand"]
    return a


def main():
    act = activations()
    dp = json.load(open(os.path.join(ROOT, "results/declared_protocol.json")))
    fi = json.load(open(os.path.join(ROOT, "results/fault_injection.json")))
    rel = json.load(open(os.path.join(ROOT, "results/relational.json")))
    by_fault = collections.defaultdict(lambda: collections.Counter())
    nf = collections.Counter()
    for r in fi["runs_detail"]:
        nf[r["fault"]] += 1
        for o in r["PROTO_obligations"]:
            by_fault[o][r["fault"]] += 1
    rows = []
    for p in ("levelDeclared", "levelConfirmed", "startInBand", "startInconclusive", "switchDeadline", "noExtraStep",
              "tailBeforeCv", "fastStepNotVoltageLimited", "noDataGap"):
        faults = {f: round(c / nf[f], 2) for f, c in sorted(by_fault[p].items()) if c / nf[f] >= 0.5}
        rows.append({"obligation": p, "activations": int(act[p]), "vacuous": act[p] == 0,
                     "violating_cells": dp["cells_with"].get(p), "violating_cycles": dp["cycles_with"].get(p),
                     "detects_injected (>= 50 % of runs)": faults or "-"})
    rr = json.load(open(os.path.join(ROOT, "results/relational_rtamt.json")))
    e1 = json.load(open(os.path.join(ROOT, "results/e1_reach_C.json")))
    det2 = next(x["det_s2.0"] for x in rel["sweep"] if x["monitor"] == "PAIR" and x["factor"] == 1.5)
    rows.append({"obligation": "PAIR (relational, replicate cells)", "activations": f"{rr['pairs']} pairs x 75 cycles",
                 "vacuous": False, "violating_cells": rel["false_alarm_cells_recorded"]["PAIR"]["cells_with_alarm"],
                 "violating_cycles": None, "detects_injected (>= 50 % of runs)": f"injected drift 2 s/cycle: {det2:.0%} (factor 1.5)"})
    rows.append({"obligation": "E1 reachability of 3.6 V before the planned end", "activations": f"{e1['steps']} fast steps",
                 "vacuous": False, "violating_cells": None, "violating_cycles": None,
                 "detects_injected (>= 50 % of runs)": "-"})
    out = {"rows": rows, "not_monitored": [{"obligation": a, "reason": b} for a, b in UNOBSERVABLE], "cycles": int(act["cycles"])}
    json.dump(out, open(os.path.join(ROOT, "results/coverage.json"), "w"), indent=1, default=str)
    L = ["# Requirements coverage and vacuity (exploratory), experiments/coverage_table.py", "",
         pd.DataFrame(rows).to_markdown(index=False), "", "## Obligations not monitored", ""]
    L += [f"- {a}: {b}" for a, b in UNOBSERVABLE]
    open(os.path.join(ROOT, "results/COVERAGE.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
