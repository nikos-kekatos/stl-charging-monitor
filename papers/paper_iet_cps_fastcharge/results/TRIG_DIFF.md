# Limit-triggered rule: old -> new (2026-11-16)
Old = results/before_trig/ (VLIM_MIN=2, plain two-sample rule, run of 2026-11-15 17:36). New = results/ with
VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1, DEADLINE_DT = t_c + 2 Delta_max = 18.14 s (loop r1 TH1),
F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 where used. Run log results/TRIG_RUNLOG.md; scripts experiments/run_trig_{core,sim,reach,fix}.sh.
Three changes are mixed in this diff: the limit-triggered rule (categories, reach, coverage), causal checker delays
(CAUSAL_DELAY=1: static/QS delays), and the new deadline margin (late-switch delays).
Cache note: aged/onset/curve first read stale per-cell caches (from before the rule); moved to
experiments/out/stale_before_trig/ and rerun by run_trig_fix.sh.

## Protocol and coverage (cycles 1-100)
| Quantity | Old | New | Source |
|---|---|---|---|
| Events (DejaVu agrees 124/124) | 1,200,098 | 1,200,210 | PROTOCOL_dl.md |
| Cells / cycles with voltage-limited fast steps | 24 / 1,607 | 24 / 1,719 | PROTOCOL_dl.md, COVERAGE.md |
| Limited steps by kind | taper 1,606, early next 1 | taper 1,706, early next 13 | PROTOCOL_dl.md |
| Plateau premise (ii) failures | 295 (0.83 %) | 282 (0.80 %) | plateau_noise.json |

## Categories (CATEGORIES_dl_pl.md)
| Quantity | Old | New |
|---|---|---|
| Cycles 1-100: derating deviations | 4 cells / 36 cycles | none |
| Cycles 1-100: extra-step deviations | 2 / 5 | none |
| Cycles 1-100: insufficient, verdict after limit | 1 / 2 | 4 / 43 |
| Cycles 1-100: taper | 24 / 1,509 | 24 / 1,580 |
| Cycles 1-100: deviation % / insufficient % | 0.34 / 0.24 | 0.00 / 0.58 (all 4.36C cells excluded from this row) |
| 101-200 dev / ins | 7.41 / 1.97 | 0.28 / 9.10 |
| 201-400 dev / ins | 13.19 / 4.65 | 1.47 / 16.38 |
| 401-700 dev / ins | 12.59 / 7.04 | 4.17 / 15.44 |
| 701-1000 dev / ins | 4.69 / 11.93 | 1.50 / 15.11 |
| After c100: limited charges, finding | 35,932, 32.03 % | 37,142, 33.27 % |
| After c100: other charges, finding | 42,707, 3.14 % | 41,497, 1.18 % |
| After c100 top causes | derating dev 4,054; start outside 3,262; after-limit ins 3,119 | after-limit ins 9,403; cut ins 1,429; start outside 1,120; derating dev 382 |
| Deviation cycles with an insufficient finding | 7,301 | 2,935 |

## Reachability
| Quantity | Old | New | Source |
|---|---|---|---|
| Limited steps (of 231, cycles 2-100) | 20 | 23 | E1_REACH_D.md |
| D offline: excluded / wrong | 163 / 1 | 163 / 1 (offline Julia not rerun; specs unchanged) | E1_REACH_D.md |
| D possible (observed) | 65 (16) | 65 (19) | E1_REACH_D.md |
| Dfix possible (observed) | 70 (17) | 70 (20) | E1_REACH_Dfix.md |
| Step AUC D / Dfix | 0.952 / 0.972 | 0.959 / 0.977 | E1_REACH_*.md |
| Online D (END_FIX default 1 now, so D = Dfix) excluded / wrong | 4,996 / 0 | 4,787 / 0 | E1_ONLINE_D.md |
| Online limited cycles; first occurrences | 1,101; 24 | 1,140; 38 | E1_ONLINE_D.md |
| Online AUC | 0.977 [0.94, 1.00] | 0.975 [0.93, 1.00] | E1_ONLINE_D.md |
| LOPO margin TP / FP / first occ. flagged | 793 / 130 / 15 of 24 | 793 / 130 / 15 of 38 | E1_ONLINE_D.md |
| Point sim LOPO missed / false | 25 / 153 (old file) | 45 / 134 | E1_POINT_D.md |
| Corner agreement online | 8,302 / 8,802 | 8,491 / 8,802; corner-only possible 0 | REACH_CHECKS.md |
| C-rate LOPO threshold excluded / wrong | 7,316 / 0 | 7,042 / 3 | REACH_CHECKS.md |

## Faults (FAULTS_f2bx_dl.md, E1_QSTATIC_f2bx.md)
| Quantity | Old | New |
|---|---|---|
| Detection rates F1-F9 (monitor) | unchanged | unchanged |
| Late-switch delay median / max (F2b) | 25.0 / 90.4 s | 30.0 / 92.6 s |
| F3 delay max | 90.4 s | 102.6 s |
| Static checker delay F1 median | 0.22 s | 3.78 s (CAUSAL_DELAY) |
| Static F6 median | 1.40 s | 9.33 s |
| QS (throughput) F2a / F2b median delay | 5.0 / 10.0 s | 15.0 / 20.0 s |
| Sweep F1a 0.97 monitor / strict | 0.438 / 0.371 | 0.171 / 0.076 |
| Sweep F1b 1.03 monitor / strict | 0.505 / 0.371 | 0.238 / 0.086 |
| Sweep F1a 0.965, F1b 1.035 | 0.99, 0.971 | 1.00, 1.00 |
| Static/QS delays on the simulator (F1 / F2a / F2b median) | 0.2 / 0.4 / 15 s | 9.8 / 10 / 25 s (CAUSAL_DELAY) |
| Level 3 % (F1a 0.97) monitor conclusive | 0.371 | 0.076 (LEVEL_RES 1: band tested on the 0.01C median) |
| In-band late shifts: deadline firings pooled | 0.4 % | 0.2 % |

Simulator (V4_SIM_DEADLINE.md) is byte-identical although it was recomputed from stored traces: on the simulator the
deadline is checked at whole-percent soc ticks, and the old and new margins fall before the same tick.

## Aged faults and masking (AGED_FAULTS.md, ONSET_SPLIT.md; after the cache fix)
| Quantity | Old | New |
|---|---|---|
| Unedited deviations at c300 / c600 | 12 / 3 | 1 / 2 |
| Unedited insufficient at c300 / c600 | 4 / 5 | 15 / 6 |
| F2b at c600 dev / ins / taper | 56 / 6 / 3 | 54 / 8 / 3 |
| QS3 range at c300/600 for F1-F6 | 0.83-0.95 (text had 93) | 0.83-0.95 |
| Masking: charges / runs / conclusive | 17 / 48 / 38 | 22 / 68 / 55 |
| Masking: deviation / insufficient / taper | 0 / 45 / 3 | 0 / 65 / 3 |
| Step-1 faults in those charges, deviations | 34 / 34 | 44 / 44 |
| F9 (one spike) changes categories | no | no |
| Onset 1/2/3 samples after c100: insufficient | 5.5 / 6.2 / 7.3 % | 13.5 / 14.2 / 15.3 % |
| Onset: deviation after c100 | 10.1 % | 2.1 % |
| Fault-study cells deviation 50-60 / 90-100 / 190-200 | 0.26 / 1.39 / 8.57 % | 0 / 0 / 0.17 % |
| Cut records in charges without a limit flag (TH4) | 4 of 6,057 | 0 of 6,058 |

## Claims that flipped
- Aged findings are mostly insufficient evidence again (after-limit verdicts), not deviations.
- The four "derating" cells of cycles 1-100 are no longer deviations: every step-down follows a sample at 3.598-3.600 V.
- The C-rate threshold makes 3 wrong exclusions online; reachability makes none (old: both 0).
- The throughput checker is no longer faster in the median with causal alarm times (recorded: early switch 15 vs 10 s;
  simulator: equal medians).
- Monitor detection of a level exactly 3 % off falls to 8 % conclusive (was 37 %): the old rate was a rounding artefact.
