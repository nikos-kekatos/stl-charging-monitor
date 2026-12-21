# Results of S0-S5 (2026-11-15), monitor experiments/stl_monitor.py v3 (frozen copy stl_monitor_v3.py)

Constants frozen on cycles 1-25 (PLAN.md; S0_DEV_CONSTANTS.md). Four 4.36C cells (2018-04-12 cells 7, 10, 16, 45)
are excluded from the rates; they violate the level clause on every cycle (S1, 6,345 charges).

## RQ1: voltage-limit clause over the whole life (S1_WHOLE_LIFE.md, 96,984 charges, 124 cells)
Violation rate of three variants, adv verdict shares, companion automaton and checker (per cent of charges):

| cycles | fast-step limit | none viol | hold viol | adv viol | adv inc | adv vac | adv sat | automaton dev | automaton insuff. | checker |
|---|---|---|---|---|---|---|---|---|---|---|
| 26-100 | 11.8 | 11.8 | 0 | 0 | 1.5 | 0.8 | 97.6 | 0.3 | 0.3 | 0.3 |
| 101-200 | 17.4 | 24.3 | 0.2 | 0.1 | 11.0 | 1.1 | 87.8 | 6.0 | 3.4 | 2.7 |
| 201-400 | 35.8 | 37.2 | 2.9 | 0.7 | 17.4 | 1.4 | 80.5 | 10.0 | 7.9 | 7.5 |
| 401-700 | 40.6 | 37.5 | 11.8 | 3.1 | 17.4 | 1.3 | 78.2 | 7.4 | 12.2 | 12.8 |
| 701-1000 | 59.9 | 57.4 | 15.5 | 1.8 | 9.8 | 0.5 | 88.0 | 1.4 | 15.2 | 8.2 |
| 1001-end | 51.5 | 53.6 | 6.4 | 2.3 | 5.2 | 1.4 | 91.0 | 0 | 4.6 | 1.8 |

- The advance reading (a fast step that reaches the limit may end there; the cycler then runs C2 below the limit or
  rests) is what the cycler does: hold alone leaves 2.9-15.5 % violations in aged cells, adv 0.1-3.1 %.
- Remaining adv violations after cycle 100: level in the Q1 band, recorded over-voltage at the start of the 1C tail
  (up to 3.608 V), level in the last fast step (e.g. step 2 at 4.55C = 5.0 A where 5C is declared), see S1 regions.
- Inconclusive (11-17 % in cycles 101-700) are mostly derating steps after the voltage peaked between 3.590 and
  3.5995 V: the strict and permissive guards disagree there.

## RQ1: faults (S2A_RECORDED_FAULTS.md, S2B_SIM_FAULTS.md)
- Recorded, cycles 50/300/600: STL alarm rate on unedited charges 0/0/0 (automaton 1.9/16.3/18.2 %, checker
  0/6.7/16.7 %). Detection of F1a, F1b, F4, F6 = 1.0 at every age; F2a 0.94-0.98, F2b 0.91-0.97 (S2A rows 20/30/40), F3 0.92-0.99;
  F5 (gap) and F8 (2 % bias) always inconclusive by design; F9 (one 3.62 V sample) 0.77-0.85 via volt.
  Median delay 4.7-6.7 s (level), 25.3-25.4 s (late switch; corrected 2026-11-15, was 15.3-15.6) against 8.2-8.3 s and 25.0 s for the automaton.
- Simulated (PyBaMM, 61 policies, calibrated and aged regimes): STL nominal alarms 0 in both regimes (inconclusive
  6.6 % cal, 18 % aged; automaton alarms 39 % in aged). Faults under the limit: U1 early CV 1.0/1.0
  (automaton 0.016 cal), U2 high CV 1.0 (automaton 0/0.10, checker 0), U6 deep taper 1.0, U4 step cut short 1.0 cal /
  0.69 aged (checker 1.0; the advance reading admits a rest after a limit), U3 voltage-sensor offset 0 (not
  observable in the trace; see S4b). Aged switch faults: STL 0.74-0.84 against automaton 0.90-0.93.

## RQ2: band (S3_BAND.md)
- Added noise (0.3 % current, 0.5 mV voltage): conclusive verdicts flip in 0.4 % (unedited) and 0.2 % (edited)
  with the band, against 94 % and 51 % for the two-valued monitor (half a millivolt toggles a single limit threshold
  inside constant voltage).
- Downsampling: unedited flips 0 at factor 2; factor 5 (intervals near 25 s, outside the 5 s premise) flips 8 %.
  Edited near-tolerance faults: 5.8 % flips with the band (switching band widened/narrowed by the throughput charged
  since the last sample) against 7.7 % two-valued; the band makes 74 % of those edits inconclusive.

## RQ3: prediction (S5_CALIBRATION.md, S4B_MODEL_CLAUSE.md)
- Reachable interval of the first-limit throughput, re-identified on the previous 10 cycles, predicted at charge
  start: miscoverage <= 0.8 % in every age band without calibration, width 12-24 % of throughput.
- Persistence + conformal margin: miscoverage 3-9 % (split by cells) or 1-5 % (adaptive per cell), width near 0.
  Point model + adaptive conformal: 23-25 % miscoverage after cycle 700.
- First occurrences of a fast-step limit (144): reachable interval flags 144 (100 %), persistence 0, point model 25
  (17 %); the reachable interval also flags 64 % of charges that do not reach the limit.
- Model clause H(V <= V_hi(q)) below the limit: 0 alarms on unedited charges at cycles 50/300/600; detects a 30 mV
  voltage-sensor bias in 41-53 % of charges, 20 mV in <= 8 %; the trace-only STL monitor detects <= 2 %.

## Cross-checks
- RTAMT 0.3.5 against the numpy monitor: v1 4,284/4,284; v2 15,300/15,300 (reviews/correctness_stl_monitor*.md).

## Corrections 2026-11-15 (checked against the source files while writing main.tex v1)
- S3 downsampling by 5 flips 24.7 % (62/251) of unedited conclusive verdicts; the 8 % above is pooled over factors (results/S3_BY_FACTOR.md). Edited 5.8 vs 7.7 % is pooled too (1.0 vs 2.2 % at factor 2, 15.6 vs 18.6 % at factor 5).
- S5 persistence width is near 0 only with split calibration; adaptive gives 0.2-4.0 %.
- 3.608 V over-voltage and step 2 at 4.55C (5.0 A) have no results file; kept out of the paper.

## Round r1 (2026-11-15): monitor v4 (grid-time fix) rerun, experiments/run_chain_v4.sh, results/R1_RUNLOG.md
Snapshot of the pre-r1 results: results/before_r1/. S0, S1, S2a (main table), S2b, S4b and S5 reproduce at the printed
precision. New or changed:
- RTAMT check of v4 (experiments/check_rtamt_v3.py): 165 charges, 11,385/11,385 values agree (experiments/rtamt_v3.log).
- S2a uniform crediting (each monitor on its clean cells): STL F2b/F3 at cycle 600 0.91/0.92 vs automaton and checker
  1.00; the checker is 0.95-1.00 at every age (its earlier decline was its own alarm rate).
- S2a F9: 49 of 49 satisfied runs are spikes the 1 s hold never shows (results/S2A_F9_HIDDEN.md).
- S0b: the four 4.8C(80%)-4.8C cells run at 4.3628-4.3651C = 4.800 A (results/S0B_LEVEL_436.md).
- S3 ablation (results/S3_BAND.md, S3_BY_FACTOR.md): noise reversals unedited/edited: band 0.4/0.2 %, two-valued
  6.9/13.8 %, thresholds only 1.6/12.1 %, tau only 5.1/2.1 %, hysteresis only 7.0/13.8 %, rules only 3.0/4.5 %; the
  draft-v1 single-threshold comparator (93.7/51.1 %) violates the containment premise (DV_H 0 < DV_S). Edited conclusive
  share band 26.4 % vs two-valued 99.0 %; correct conclusive on out-of-tolerance level/early edits 95.0 % vs 76.0 %.
- S4 sound enclosure (interval recursion) differs from the 41- and 401-point grids in 4 of 87,639 charges (<= 1 %).
- S5 split (results/S5_SPLIT.md): q_hi unbounded in 97.9 % of charges (94.7 % of limited); on 31,930 limited charges
  miscoverage 1.2 % (369), mean width 31.6 %; flag recall 100 %, precision 47.3 %; persistence misses 2.8 % of limited.

## Review r2 additions (2026-11-15; results/R2_ANALYSES.md, results/S6_SENSITIVITY.md, results/S2B_SIM_FAULTS.md)
- S3 matched subset: on the level/early-switch edits outside the tolerance that the band decides (583), band and two-valued
  are both correct on 554; on the 413 band-inconclusive edits the two-valued monitor is correct on 203 (49 %). Late switch
  outside: band decides 34 (30 correct); two-valued correct on 441 of the 468 band-inconclusive (94 %).
- S5 on limited charges (31,930): reach misses 1.2 %, persistence (split k = 0) 16.5 %, point (split pooled) 24.5 %;
  flag precision 47.3 % vs 36.4 % always-flag; AUROC for "limited": persist 0.979, reach 0.814, point 0.630.
- S2a BMS (raw samples): F9 104/104, 104/104, 66/66; F1b 0.82, 0.82, 0.97. S2b BMS: U2 1.00 both regimes, F1b 0.70.
- S2b uniform crediting: automaton aged scored on 37 policies (U2 0, U3 0.54, switch faults 1.00).
- S2b aged U4: all 19 non-violated runs have A1 set at the rest onset; the hold variant violates all 19.
- S6: one-step changes of V_P, DV_H, DV_S, kappa, tau, eps, T_E, -V_S, +T_P, +T_R change <= 1.96 % of verdicts; +0.5 mV V_S 4.7 %,
  T_P = 1 s 12.2 %, T_R = 4 s 71.9 % (vacuous). Cost: median 1.31 ms per charge, 12.8 us per raw sample.

## Companion comparators on the two-sample limit rule (2026-11-15 17:41, experiments/run_comp_v2.sh)
- S1 automaton dev./ins. by band (%): 0.4/0.2, 7.4/2.0, 13.2/4.7, 12.6/7.0, 4.7/11.9, 0/4.6 (one-sample: 0.3/0.3,
  5.9/3.4, 10.0/7.9, 7.4/12.2, 1.4/15.2, 0/4.6). STL verdicts unchanged (0 charges differ).
- Cross-tab after cycle 100: none 41,367 (sat 41,155, viol 7); deviation 7,958 (inc 6,252 = 78.6 %, sat 334, viol 565);
  taper 24,422 (sat 21,512, viol 548). The 334 satisfied deviations are all 'start outside band' early step-2 starts
  after a step-1 limit contact (331 with the limit before Q1) that were 'verdict after the voltage limit' under the
  one-sample rule. Inconclusive 9,096 by companion cause: derating 3,981, start outside band 1,847, after the limit
  1,178, voltage-limited fast step 991.
- S2a, S2b and R2 outputs byte-identical to results/before_comp_v2/.

## Round 3 additions (2026-11-15)
- S3 stability incl. moves to inconclusive (results/R3_ANALYSES.md): band noise unedited 3 reversed + 110 to inc of 753
  (15.0 % changed) vs two-valued 56/807 (6.9 %); edited 6 + 345 of 3,426; matched two-valued reversals 111/3,426 (3.2 %).
- S2b delays under uniform crediting (results/S2B_SIM_FAULTS.md): AUT U1 aged 75.0 / cal 88.2 s, U6 10.3 / 12.2 s;
  STL U1 10.2 / 2.9 s, U6 2.2 s, U2 0.2 s.
- T_R = 4 s vacuous by batch: 61.2 / 52.1 / 97.1 % (all 73.0 %; 71.86 % of verdicts change).
