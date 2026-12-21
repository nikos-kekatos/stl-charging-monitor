"""Readability review M6 (2026-11-17): does any recorded charge fall in the gap between the deadline margin
(computed at 1.01 x the declared level, declared_protocol.deadlines()) and the 3 % level band?
Read-only over the existing protocol event logs of cycles 1-100 (experiments/out/protocol_logs_dl, the configuration
of results/PROTOCOL_dl.md: DEADLINE_FIX=1, VLIM_MIN=2, LIMIT_TRIG=1, PAUSE_TRIG=1). Units in the logs: levels
centi-C, throughput deci-per-cent.
(a) switchDeadline violations of step k (the soc tick passes every deadline of k before k has started in the cycle)
    after which step k does start in the same cycle with a start interval [a, b] that meets a start band of k
    (b >= lo and a <= hi), and the subset with [a, b] inside the band. These are the charges the gap could affect.
(b) confirmed levels (levelconf) of steps k >= 2 that lie inside a declared level band, relative to the band
    midpoint: number above 1.01 (the deadline margin assumes at most 1.01) and the largest ratio.
Output: results/DEADLINE_GAP.md, results/deadline_gap.json"""
import collections, glob, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
LOGS = os.path.join(HERE, "out/protocol_logs_dl")


def scan(path):
    declared, bands, dls = collections.defaultdict(list), collections.defaultdict(list), collections.defaultdict(list)
    res = {"cycles": 0, "deadline_viol": 0, "deadline_then_meets": [], "deadline_then_inside": [],
           "ratios": [], "steps_ge2": 0}
    cyc, started, fired = None, set(), set()
    for line in open(path):
        e = line.strip().split(",")
        n = e[0]
        if n == "declared":
            declared[int(e[1])].append((int(e[2]), int(e[3])))
        elif n == "band":
            bands[int(e[1])].append((int(e[2]), int(e[3])))
        elif n == "deadline":
            dls[int(e[1])].append(int(e[2]))
        elif n == "cycle":
            cyc, started, fired = int(e[1]), set(), set(); res["cycles"] += 1
        elif n == "soc":
            q = int(e[1])
            for k, ds in dls.items():
                if k not in started and k not in fired and max(ds) < q:
                    fired.add(k); res["deadline_viol"] += 1
        elif n == "stepstart":
            k, a, b = int(e[1]), int(e[2]), int(e[3]); started.add(k)
            if k in fired:
                meets = any(b >= lo and a <= hi for lo, hi in bands.get(k, []))
                inside = any(a >= lo and b <= hi for lo, hi in bands.get(k, []))
                rec = (os.path.basename(path), cyc, k, a, b, bands.get(k), dls.get(k))
                if meets:
                    res["deadline_then_meets"].append(rec)
                if inside:
                    res["deadline_then_inside"].append(rec)
        elif n == "levelconf":
            k, c = int(e[1]), int(e[2])
            if k >= 2 and k in declared:
                res["steps_ge2"] += 1
                inb = [(lo, hi) for lo, hi in declared[k] if lo <= c <= hi]
                if inb:   # only levels inside a declared band (levelConfirmed holds); out-of-band levels are deviations
                    lo, hi = inb[0]
                    res["ratios"].append(c / ((lo + hi) / 2.0))
    return res


def main():
    tot = collections.Counter(); meets, inside, ratios = [], [], []
    files = sorted(glob.glob(os.path.join(LOGS, "*.csv")))
    for f in files:
        r = scan(f)
        tot["cycles"] += r["cycles"]; tot["deadline_viol"] += r["deadline_viol"]; tot["steps_ge2"] += r["steps_ge2"]
        meets += r["deadline_then_meets"]; inside += r["deadline_then_inside"]; ratios += r["ratios"]
    above = sum(1 for x in ratios if x > 1.01)
    out = {"cells": len(files), "cycles": tot["cycles"], "switchDeadline_violations": tot["deadline_viol"],
           "deadline_then_start_meets_band": len(meets), "deadline_then_start_inside_band": len(inside),
           "examples_meets": meets[:20], "confirmed_steps_k_ge_2": tot["steps_ge2"], "in_band_levels_k_ge_2": len(ratios),
           "level_ratio_above_1.01": above, "level_ratio_max": max(ratios) if ratios else None}
    json.dump(out, open(os.path.join(ROOT, "results/deadline_gap.json"), "w"), indent=1)
    L = ["# Deadline margin vs level band (readability review M6, 2026-11-17)", "",
         "experiments/rf_deadline_gap.py over experiments/out/protocol_logs_dl (cycles 1-100, 124 cells; DEADLINE_FIX=1, "
         "VLIM_MIN=2, LIMIT_TRIG=1, PAUSE_TRIG=1). Read-only; the monitor code is unchanged.", "",
         f"- cells {out['cells']}, cycles {out['cycles']}",
         f"- switchDeadline violations (deadline passed before the step started): {out['switchDeadline_violations']}",
         f"- of these, the step then starts with a start interval meeting its band: {out['deadline_then_start_meets_band']}",
         f"- of these, with the start interval inside its band: {out['deadline_then_start_inside_band']}",
         f"- confirmed levels of steps k >= 2: {out['confirmed_steps_k_ge_2']}; of these inside a level band: {len(ratios)}; "
         f"in-band levels above 1.01 x the band midpoint: "
         f"{out['level_ratio_above_1.01']}; largest ratio {out['level_ratio_max']:.4f}", "",
         "Examples (file, cycle, step, a, b, bands, deadlines):"] + [f"- {m}" for m in meets[:20]]
    open(os.path.join(ROOT, "results/DEADLINE_GAP.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
