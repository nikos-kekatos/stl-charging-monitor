# PAUSE_TRIG regeneration (2026-11-16): old -> new values used by the paper

Change: experiments/abstraction_causal.py PAUSE_TRIG=1. A step-down through a zero-current sample directly after a fast
sample with V >= 3.5945 V is a voltage-limit event (the limit-triggered rule had skipped it because the pause branch
reset the previous voltage). Found by the LLM adjudication (results/ADJUDICATION.md). Chains: run_ptrig_core.sh,
run_ptrig_reach.sh, run_ptrig_sim.sh (results/PTRIG_RUNLOG.md, 0 FAILED). Old files: results/before_ptrig/.
The simulator rows (V4_SIM_DEADLINE) changed for another reason: the 11-15 sim_full run started before the loop r1
TH1/TH3 code changes; part S is identical with PAUSE_TRIG=0 (STATUS.md 05:38).

## Calibration of the rule
| Item | Old | New | Source |
|---|---|---|---|
| Direct step-downs to a declared level after V >= 3.5945 V, cycles 1-25 | 0 of 16,757 | unchanged (direct only) | TRIG_DEV.md |
| Pause transitions after V >= 3.5945 V, cycles 1-25, inside a switching band | not counted | 537 of 5,386 | PAUSETRIG_DEV.md |
| Same, outside the switching bands | not counted | 1 of 6 | PAUSETRIG_DEV.md |

## Cycles 1-100 (CATEGORIES_dl_pl.md, PROTOCOL_dl.md, COVERAGE.md, PROTOCOL_SENSITIVITY_dl.md)
| Item | Old | New |
|---|---|---|
| Voltage-limited fast step (taper): cells / cycles | 24 / 1,580 | 32 / 2,253 |
| Taper cycles incl. 79 cut-plateau cycles | 1,659 | 2,332 |
| Sensitivity: cells with voltage-limited steps in every variant | 24 | 32 |
| DejaVu events (agreement 124/124 cells) | 1,200,210 | 1,200,890 |
| DejaVu time per event | 24.57 us (earlier logs, idle machine) | 21.42 us (current logs, one other job running) |
| Premise (ii) failing steps (plateau_noise.json) | 282 (99.2 %) | 278 (99.2 %); /3 and /6 still 100 + 139 |
| 4.36C cells, after-limit step-downs (4 cells, 43 cycles), cut-plateau cell (79 / 17) | | unchanged |

## Whole life (Table eol; CATEGORIES_dl_pl.md)
| Cycles | Limited % | Deviation % | Insufficient % | Finding limited % | Finding other % |
|---|---|---|---|---|---|
| 1-100 | 14.32 -> 19.93 | 0 -> 0 | 0.58 -> 0.58 | 3.49 -> 2.51 | 0.10 -> 0.10 |
| 101-200 | 26.15 -> 32.33 | 0.28 -> 0.11 | 9.10 -> 9.27 | 34.66 -> 28.74 | 0.43 -> 0.14 |
| 201-400 | 40.94 -> 45.47 | 1.47 -> 0.29 | 16.38 -> 17.56 | 41.24 -> 39.17 | 1.63 -> 0.07 |
| 401-700 | 49.80 -> 55.69 | 4.17 -> 0.95 | 15.44 -> 18.66 | 37.80 -> 35.09 | 1.56 -> 0.16 |
| 701-1000 | 69.42 -> 75.49 | 1.50 -> 0.06 | 15.11 -> 16.56 | 23.79 -> 21.87 | 0.34 -> 0.42 |
| 1001-end | 61.38 -> 67.88 | 0 -> 0 | 4.64 -> 4.64 | 7.56 -> 6.84 | 0 -> 0 |

| Item (after cycle 100, 78,639 charges) | Old | New |
|---|---|---|
| Voltage-limited charges, share with a finding | 37,142, 33.27 % | 41,530, 30.81 % |
| Other charges, share with a finding | 41,497, 1.18 % | 37,109, 0.14 % |
| Deviation / insufficient (two-sample onset rule) | 1,682 (2.14 %) / 11,165 (14.20 %) | 343 (0.44 %) / 12,504 (15.90 %) |
| Insufficient with one / three onset samples | 10,616 / 11,999 | 11,955 / 13,338 |
| Verdict after the limit (insufficient) | 9,403 | 10,774 |
| Plateau cut before confirmation | 1,429 | 1,429 |
| Start outside band (deviation) | 1,120 | 126 |
| Undeclared derating step (deviation) | 382 | 42 |
| C2 step not delivered (deviation) | 149 | 149 |
| Level outside band / extra step | 26 / 5 | 26 / 0 |
| Cut records in charges without a limit event | 0 of 6,058 | 0 of 6,058 |
| Fault-study cells: deviation % at 50-60 / 90-100 / 190-200 | 0 / 0 / 0.17 | 0 / 0 / 0 |
| Fault-study cells: finding % | 0.26 / 2.25 / 10.49 | unchanged |

## Fault tests on recorded charges
| Item | Old | New | Source |
|---|---|---|---|
| Step-1 level faults in taper cycles: runs / cycles; deviations | 106 / 53; 106 (105 level, 1 C2) | 128 / 64; 128 (126 level, 2 C2) | V4_COMBINED_TEST.md |
| Masking: charges with first limit in step 1 (50/300/600) | 22 (1/9/12) | 27 (2/11/14) | AGED_FAULTS.md |
| Masking: late switch, skipped C2, C2 level runs | 68 | 88 | |
| Masking: new conclusive | 55 | 75 | |
| Masking: deviation / insufficient / taper | 0 / 65 / 3 | 0 / 85 / 3 | |
| Masking: step-1 level faults deviations | 44 of 44 | 54 of 54 | |
| Unedited 300: deviation / insufficient / QS3 | 1 / 15 / 7 | 0 / 16 / 7 | |
| Unedited 600: deviation / insufficient / QS3 | 2 / 6 / 11 | 0 / 8 / 11 | |
| Late switch at 600: deviation / insufficient / taper | 54 / 8 / 3 | 52 / 10 / 3 | |
| Conclusive range F1-F6 at 300/600, checker range, in-band conclusive | 92-100 %, 83-95 %, 23-26 % | unchanged | |
| FAULTS_f2bx_dl (cycle 50) detection and delays | | unchanged (vlim_observation F1b 0.01 -> 0) | |

## Reachability
| Item | Old | New | Source |
|---|---|---|---|
| Offline D: excluded 163 (1 wrong), possible 19, unavoidable 3, 23 of 231 limited; END_FIX 158 / 0, 20 / 3 | | unchanged | E1_REACH_D(fix).md |
| Steps limited only at the planned end (outside the window) | 1 | 9 | E1_REACH_D.md |
| Online: excluded 4,787 / 0 wrong; AUC 0.975 [0.934, 0.998] | | unchanged | E1_ONLINE_Dfix.md |
| Online: limited cycles | 1,140 | 1,141 | |
| Corners agree 8,491; 200 + 111; C-rate 7,042 excl., 3 wrong | | unchanged | REACH_CHECKS.md |

## Simulator (V4_SIM_DEADLINE.md; stale since 11-15, see above)
| Item | Old | New |
|---|---|---|
| Calibrated F2b delay median / max | 25 / 91 s | 30 / 100 s |
| Calibrated F3 delay median / max | 25 / 95 s | 30 / 110 s |
| Uncalibrated F2b / F3 delay median | 30 / 30 s | 32.4 / 35 s |
| Attack A1 -3 % / +3 % | 0.377 / 0.383 | 0.027 / 0.049 |
| False alarms, missed runs (both regimes), detection shares | | unchanged |

## Claims that flipped
1. Deviations after cycle 100: 2.1 % -> 0.4 % of charges (1,682 -> 343). The aged findings are almost all insufficient
   evidence (15.9 %); deviations stay below 1 % in every band.
2. The most common aged deviations are now C2 steps not delivered (149) and starts outside the band (126), and no
   longer starts outside the band (1,120) and derating steps (382). The LLM adjudication found 44 of 50 sampled old
   deviations protective; after the fix 7 of the 10 sampled charges that remain deviations are departures.
3. Findings among charges that are not voltage-limited: 1.2 % -> 0.1 % after cycle 100.
4. Voltage-limited share after cycle 200: 41-69 % -> 45-75 % (more limit events are recognised).
5. Unedited aged fault-study charges carry no deviation (was 1 and 2).
6. Simulator: the monitor's late-switch median is 30 s (was 25 s), so the checker (25 s) is faster on late switches
   on the simulator too; longest simulated delay 110 s (was 95 s). A 3 % setpoint drift is detected in at most 5 % of
   simulated runs (was 38 %).
7. Learned-detector table row of protocol alarm rates was stale since the limit-triggered rule (it showed the
   VLIM_MIN=2 split 0.086 / 0.019); now deviation 0 in every row.
