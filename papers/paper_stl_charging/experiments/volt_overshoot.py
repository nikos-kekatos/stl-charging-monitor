"""Breakdown of the voltage-clause violations after cycle 100 (variant adv, main dataset without the 4.36C cells).

For each charge whose first violation lies in the voltage clause (results/s1_cycles.csv.gz, adv_clause == "volt"),
read the raw samples of the charge and report: the cell, the cycle, the throughput of the first violation, whether it
lies in the fast steps (q < 80 %) or in the constant-current constant-voltage tail, the peak voltage, the time with
V > 3.605 V on raw samples, and the current at the peak (C-rate).
Output: results/volt_overshoot.csv and results/VOLT_OVERSHOOT.md
usage: ../paper_iet_cps_fastcharge/.venv/bin/python experiments/volt_overshoot.py
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stl_monitor as M

ROOT = os.path.join(HERE, "..")


def main():
    R = pd.read_csv(os.path.join(ROOT, "results/s1_cycles.csv.gz"))
    R = R[~((R.batch == "2018-04-12") & R.cell.isin([7, 10, 16, 45]))]
    a = R[(R.cycle > 100) & (R.adv_verdict == "viol") & (R.adv_clause == "volt")]
    rows = []
    for (b, c), g in a.groupby(["batch", "cell"]):
        want = set(g.cycle)
        for n, (t, V, I, T) in M.cell_cycles(b, int(c)):
            if n not in want:
                continue
            raw = M.charge_raw(t, V, I)
            tt, VV, II = (np.asarray(x, float) for x in raw[:3])
            k = int(np.argmax(VV))
            over = VV > M.V_OV
            dt = np.diff(tt, append=tt[-1])
            r = g[g.cycle == n].iloc[0]
            rows.append({"batch": b, "cell": int(c), "policy": r.policy, "cycle": n, "q_first": r.adv_q,
                         "phase": "fast steps" if r.adv_q < 80 else "CC-CV tail",
                         "v_peak_mV_over_3600": round(1000 * (VV[k] - 3.6), 1),
                         "s_above_3605": round(float(dt[over].sum()), 1), "I_at_peak_C": round(II[k], 2)})
    D = pd.DataFrame(rows).sort_values(["batch", "cell", "cycle"])
    D.to_csv(os.path.join(ROOT, "results/volt_overshoot.csv"), index=False)
    L = ["# Voltage-clause violations after cycle 100 (adv, without the 4.36C cells)", "",
         f"Charges: {len(D)}; cells: {D.groupby(['batch', 'cell']).ngroups}; policies: {D.policy.nunique()}", "",
         "## By phase", "", D.phase.value_counts().to_markdown(), "",
         "## Peak above 3.600 V (mV), time above 3.605 V (s), current at the peak (C-rate)", "",
         D[["v_peak_mV_over_3600", "s_above_3605", "I_at_peak_C"]].describe(percentiles=[.1, .5, .9]).round(2).to_markdown(), "",
         "## By cell (charges, cycle range, median peak mV over 3.600 V)", "",
         D.groupby(["batch", "cell", "policy"]).agg(n=("cycle", "size"), first=("cycle", "min"), last=("cycle", "max"),
                                                    peak_mV=("v_peak_mV_over_3600", "median")).sort_values("n", ascending=False).to_markdown(), ""]
    open(os.path.join(ROOT, "results/VOLT_OVERSHOOT.md"), "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
