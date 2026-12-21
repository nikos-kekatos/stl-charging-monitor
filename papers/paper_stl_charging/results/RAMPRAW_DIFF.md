# v5 -> v6 (RAMP_RAW=1, the ramp exemption R on raw samples): numbers cited by main.tex

Monitor: experiments/stl_monitor.py v6 (RAMP_RAW default 1; RAMP_RAW=0 = v5 = stl_monitor_before_rampraw.py; v5
two-step outputs equal v4, experiments/regress_nstep_rampraw0.log). Old results: results/before_rampraw/. Rerun:
experiments/run_rampraw.sh (log results/R1_RUNLOG.md, prefix rampraw:). Automatic paragraph-by-paragraph check:
results/RAMPRAW_DIFF_AUTO.md (experiments/rampraw_diff.py). v6 changes only the permissive reading, so a charge
can move from viol to inc (never to sat, never into viol except a change of the first clause); every adv sat / vac
share is unchanged.

## Claims that flipped

1. **Where the remaining violations are.** v5: after cycle 100 the first adv violation lay mostly in the level clause
   in the band around Q1 (677 of 1,335), then volt (395) and the last fast step (232). v6: 775 violations; volt 413,
   last fast step 228, Q1 band 103, other 31 (19 + 8 + 4). Over-voltage is now the largest group and the Q1 band the
   third. Discussion "violations ... concentrated in the band around Q1, in over-voltage samples and in the last fast
   step" must be reordered (over-voltage, last fast step, Q1 band).
2. **Adjudication, adv violations.** v5: adv violates 32 of the 199 sampled charges, 7 departures and 25 protective
   (18 lev + 7 volt). v6: adv violates 18, the same 7 departures and 11 protective (4 lev + 7 volt); the 14 others
   become inconclusive (all 14 rated protective). Stratum STL-C (adv viol, automaton no deviation; 1 departure,
   24 protective): v6 still violates 12 (the departure + 11 protective) and leaves 13 protective inconclusive. The
   sentence "18 are level-clause violations on charges that the raters judged protective" becomes 4. Departures:
   adv still violates 7 of 8 (six of the seven 4.55C second steps and the slow ramp) - unchanged.
   (results/ADJUDICATION_STL_rampraw.md)
3. **adv violation range per age band after cycle 100**: "0.1 to 3.1 %" -> "0.1 to 2.4 %" (abstract-free; RQ1 opening
   sentence and Conclusion). The maximum is still in 401-700.
4. **Taper-only (hold) still fails "on 11.8 to 15.5 % of charges in cycles 401 to 1,000"** -> 10.9 to 14.6 %;
   "0.2 to 15.5 %" -> "0.2 to 14.6 %"; Conclusion "a taper-only clause leaves up to 15.5 % violated" -> 14.6 %.
   (hold also uses R.) The src comment F18 numbers: hold viol 401-1000 5,104 (90.6 % with a fast-step limit; adv sat
   1,977, inc 1,943) -> 4,753 (90.0 %; adv inc 1,977, sat 1,968, viol 684).
5. **Inconclusive share**: "11.0 to 17.4 % of charges (cycles 101-700) inconclusive" -> 11.0 to 18.1 %; "10.1 to 14.0 %
   because the readings disagree" -> 10.2 to 14.5 % (Results RQ1, Discussion, Conclusion).
6. **Readings-disagree causes after cycle 100**: 9,096 -> 9,656 charges; companion causes 7,404 -> 7,501 (after a
   limit event), 1,190 -> 1,557 (voltage-limited fast step), 397 -> 466 (plateau cut before confirmation), 32 and 13
   unchanged.
7. **adv vs automaton taper**: adv violates 555 -> 161 of the 28,735 taper charges (sat 25,616 unchanged).
   adv vs checker alarm: viol 1,335 = 776 without + 559 with an alarm -> 775 = 280 + 495 (sat 700 unchanged).
8. **RQ2 (S3 band, matched subset)**: on level and early-switch edits outside the tolerance the band decides
   583 -> 586 of 996 and is correct on 554 -> 557 (95.0 -> 95.1 %); the two-valued monitor is correct on the same
   557; of the 413 -> 410 band-inconclusive edits the two-valued monitor is correct on 203 -> 200 (49 % -> 49 %).
   Over all 996 it is still correct on 76.0 %. Conclusive share of edited charges 26.4 -> 26.5 %. Noise moves
   10.1 -> 10.0 % of the band's edited conclusive verdicts to inconclusive (345/3,426 -> 345/3,435).
   "rules alone reverse 4.5 %" -> 4.4 % (374/8,301 -> 364/8,307). Late-switch numbers, in-band numbers, two-valued,
   tau-only, thresholds-only and hysteresis-only rows unchanged; single-threshold 93.7 % and 51.1 % unchanged.
9. **S6 sensitivity**: "the violation share in cycles 101 to 700 stays between 1.5 and 2.9 %" -> 1.1 to 2.4 %
   (base 1.64 -> 1.13; max VL_P_hi 2.85 -> 2.37; min TAU_hi 1.55 -> 1.05). "changes at most 2.0 % of verdicts" still
   holds (VL_P_hi 1.96 -> 1.94); VL_S_hi 4.72, T_P_lo 12.15 -> 12.07 (12.1), T_R_lo 71.86 unchanged.
10. **Cost** (S6 base timing, re-measured in this run): median 1.31 -> 1.21 ms per charge, p95 30.33 -> 1.81 ms,
    12.76 -> 2.38 us per raw sample. v6 adds a raw-window minimum (vectorised); the large p95 drop is a property of
    the machine load during the two runs, not of v6; quote the new run or re-time on an idle machine.

## Unchanged (checked)

- S0 dev constants (S0_DEV_CONSTANTS.md, s0_dev_constants.json): identical; dev violations still only the four 4.36C
  cells (100 of 100). S0b: identical. 4.36C cells: 6,345 of 6,345 violated.
- S2a detection rates, uniform crediting, clause counts: identical; only the median STL delay of F1b and F2a moves
  (F1b 6.67/6.64/6.68 -> 6.42/6.48/6.55 s, F2a 5.51/5.55/5.45 -> 5.44/5.37/5.42 s at cycles 50/300/600) and the size
  sweep F2a 3 % (0.295 -> 0.314 at 50, 0.255 -> 0.265 at 300) and 4 % at 300 (0.842 -> 0.851). F9 hidden: 49 of 275,
  unchanged.
- S2b (simulated faults, recomputed from the stored traces): 0 STL verdict changes, table identical.
- S4, S4b, S5, S5 split: identical (no dependence on the ramp exemption).
- RQ1 table columns Limit, none (24 to 57 %), Vac., Sat., Automaton, Checker: unchanged except none 101-200 24.3 ->
  24.2 and 201-400 37.1 -> 37.0.
- Whole-life adv sat share and vacuous share per band: identical (v6 moves viol only to inc).

## Table 3 (tab:s1), new values (v5 -> v6)

| Cycles | none | hold | adv | Inc. |
|---|---|---|---|---|
| 26-100 | 11.8 | 0 | 0 | 1.5 |
| 101-200 | 24.3 -> 24.2 | 0.2 | 0.1 | 11.0 |
| 201-400 | 37.1 -> 37.0 | 2.9 -> 2.2 | 0.7 -> 0.3 | 17.4 -> 17.8 |
| 401-700 | 37.5 | 11.8 -> 10.9 | 3.1 -> 2.4 | 17.3 -> 18.1 |
| 701-1,000 | 57.4 | 15.5 -> 14.6 | 1.8 -> 0.5 | 9.8 -> 11.1 |
| 1,001-end | 53.6 | 6.4 -> 4.6 | 2.3 -> 0.3 | 5.2 -> 7.3 |

(unrounded: adv 0.075 / 0.300 / 2.353 / 0.451 / 0.297; hold 0.192 / 2.242 / 10.932 / 14.564 / 4.588; inc 11.012 /
17.843 / 18.134 / 11.097 / 7.260; none 24.187 / 36.990 / 37.525 / 57.385 / 53.630; from results/s1_cycles.csv.gz)

## Table tab:s3, new values (v5 -> v6)

| Monitor | Noise unedited | Changed | Noise edited | Down by 2 edited | Conclusive | Correct |
|---|---|---|---|---|---|---|
| band | 0.4 (3/753) | 15.0 | 0.2 (6/3,426 -> 6/3,435) | 1.0 (22/2,284 -> 22/2,290) | 26.4 -> 26.5 | 95.0 (554/583) -> 95.1 (557/586) |
| rules only | 3.0 (24/804) | 7.0 | 4.5 (374/8,301) -> 4.4 (364/8,307) | 2.2 (123/5,534 -> 123/5,538) | 64.0 | 95.3 (588/617 -> 591/620) |
| single threshold | 93.7 | 93.7 | 51.1 (4,242/8,301 -> 4,242/8,307) | 2.2 (123/5,534 -> 123/5,538) | 64.0 | 95.3 (588/617 -> 591/620) |
| other rows | unchanged | | | | | |

Caption "On the charges that the band decides, the two-valued monitor is also correct in 95.0 %" -> 95.1 % (557/586).
R3 N1 ds5 unedited rules/single: 17 (6.3 %) -> 15 (5.6 %) to inc. Matched two-valued reversals: noise 111 of 3,435
(3.2 %), ds2 44 of 2,290 (1.9 %), ds5 202 of 1,145 (17.6 %).

## RTAMT cross-check (Section 3, Implementation)

Both checks now evaluate R on raw samples in the RTAMT input (an independent loop over raw samples) when the module
has RAMP_RAW on. v6 (module md5 330e419b...): check_rtamt_v3.py on the same 165 charges (cycles 50/300/600 of the
even cells and the four 4.36C cells, hold and adv, three readings): 11,385 of 11,385 compared values agree, 0
DISAGREE (experiments/rampraw_rtamt_v3.log, results/check_rtamt_v6_out.csv). check_rtamt_nstep.py on 63 synthetic
four-step charges: 4,158 of 4,158 agree (experiments/rampraw_rtamt_nstep.log). The sentence "the two agree on all
11,385 compared values" stays true for v6; the src comment should name rampraw_rtamt_v3.log and v6.

## Attia batch9 under v6 (new section material; v5 numbers in results/before_rampraw/)

adv violations 539 -> 40 (int) and 539 -> 39 (qc); after cycle 100 adv viol 0.23 / 0.21 / 0.8 % in 401-700 /
701-1000 / 1001-end (int); inc 4.92 / 10.96 / 21.81 %. Remaining 40: 31 partial dips in a band, 7 outside a band,
1 other in-band, 1 mon (results/ATTIA_VIOL_MECH.md). S2a on Attia: detection rates unchanged (F1a/F1b/F2a/F3 100 %,
F2b 100/97.8 %, F9 75.6/88.9 %, F5 inconclusive).
