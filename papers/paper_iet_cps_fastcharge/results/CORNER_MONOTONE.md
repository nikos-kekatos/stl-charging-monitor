# Corner evaluation: sign conditions on the online problems (readability review S7, 2026-11-17)

data/processed/ecm/online_problems_D.json (variant D, at the switch; itol 0.002 as in experiments/rf_reach_checks.py online()).

- problems: 8802
- with a negative v_p(0) corner: 0 (smallest v_p(0) 0.0155 V)
- with v_p(0) above I R_p at some corner (the condition v_p(0) <= I R_p stated in the text fails): 7395

Argument used in the paper (verified by hand, not by a tool): the verdicts are stated at fixed throughput q, with
t = 36 (q - q0) / I. Then V = U(q) + I R0(q) + I Rp + (vp0 - I Rp) exp(-t / tau) is nondecreasing in U, R0, Rp, vp0 and
I (for vp0 >= 0) and monotone in tau and q0 with the sign of vp0 - I Rp. Each parameter enters monotonically when
the others are fixed, so the maximum and minimum over the parameter box lie at corners. The condition vp0 <= I Rp
is not needed.
