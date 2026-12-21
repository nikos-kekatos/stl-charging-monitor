# P1 simulator calibration rule (fixed 2026-10-30, before the grid run)

Parameter: one multiplier k on "Negative particle diffusivity [m2.s-1]" of Prada2013 (the only one of four
transport parameters that moved the fast-step limit in calib/sens.py; positive diffusivity, positive
conductivity and electrolyte diffusivity had no effect at x3 and x10).
Grid: k in {1, 1.25, 1.5, 1.75, 2, 2.5, 3}. Variant 0 (nominal cell), no noise, all 61 P1 policies.
Statistic per policy: limited = the voltage reaches 3.599 V at throughput q < 80 %; q_hit = first such q.
Target (calib/target.json, recorded cycle 50, 105 cells): per-policy share of limited cells.
Selection: k minimising the Brier score sum_p (limited_sim(p) - share_rec(p))^2 / 61; ties (within 0.005)
go to the smaller k. Reported alongside: overall share limited and median q_hit, sim vs recorded.
The protocol monitor is not run during calibration. P1 is then rerun with the selected k for all three variants;
the uncalibrated run (results/phys_faults.json, sim_charge_uncalibrated.py) is kept as the heavy-limiting stress test.
