"""Experiment 4g, part D (2026-11-01, red team v3 Q4): the two-time-scale reference of 4f (spoof_followup2.part_d)
with the scaled R0 of 4f part C, so that it uses the same synthesis as the other spoofing results.
Output: results/uconn_spoof_scaled_d.json, results/UCONN_SPOOF_SCALED_D.md
usage: .venv/bin/python experiments/uconn/spoof_scaled_d.py
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spoof_followup as F
import spoof_followup2 as F2
import spoof_scaled as SC

ROOT = os.path.join(HERE, "..", "..")


def main():
    F.load_uconn = SC.load_scaled
    r = F2.part_d()
    L = [f"# Experiment 4g D: two time scales with R0 scaled by {SC.SCALE:.3f}", "", "experiments/uconn/spoof_scaled_d.py", "",
         "Thresholds: " + ", ".join(f"{k} {v:.2f}" for k, v in r["thresholds"].items()) + ".",
         f"Test cells: false alarms {r['false_alarm_pct']:.2f} %, longest run {r['longest_false_alarm_run']}.", "",
         "Persistent attack (30 charges):", "", pd.DataFrame(r["persistent"]).T.round(1).to_markdown(), "",
         "Slow ramp to k = 1.08:", "", pd.DataFrame(r["ramp"]).T.round(4).to_markdown(), ""]
    open(os.path.join(ROOT, "results/UCONN_SPOOF_SCALED_D.md"), "w").write("\n".join(L) + "\n")
    json.dump({"R0_scale": SC.SCALE, "D": r}, open(os.path.join(ROOT, "results/uconn_spoof_scaled_d.json"), "w"), indent=1)
    print("\n".join(L))


if __name__ == "__main__":
    main()
