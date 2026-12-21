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
  0/6.7/16.7 %). Detection of F1a, F1b, F4, F6 = 1.0 at every age; F2a 0.94-0.98, F2b 0.92-0.99, F3 0.92-0.99;
  F5 (gap) and F8 (2 % bias) always inconclusive by design; F9 (one 3.62 V sample) 0.77-0.85 via volt.
  Median delay 4.7-6.7 s (level), 15.3-15.6 s (late switch) against 8.2-8.3 s and 25.0 s for the automaton.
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
