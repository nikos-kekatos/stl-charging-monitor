# VLIM_MIN=2 (two consecutive samples at the limit for a voltage-limit event): old -> new (2026-11-15)
Old = results/before_vlim2/ (one-sample rule). New = results/ (default VLIM_MIN=2). Flags F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1.
Run log: results/VLIM2_RUNLOG.md. Scripts: experiments/run_vlim2_core.sh, run_vlim2_reach.sh.

## Unchanged (byte-identical result files)
V4_SIM_DEADLINE.md (simulator S + attacks A1/A2), V4_SWITCH_SWEEP_dl.md, SWITCH_CURVE.md, E1_QSTATIC*, REACH_CHECKS part (1)
corner evaluation, FAULT_SWEEP.md. Fault-injection tables (FAULTS*.md) change only in the F9 vlim_observation column
(0.857 -> 0). Table 5, Table 6 and the curve are unchanged.

## Changed (paper-relevant)
| Quantity | Old | New | Source |
|---|---|---|---|
| Protocol events (DejaVu agrees 124/124) | 1,200,168 | 1,200,098 | PROTOCOL_dl.md |
| DejaVu us/event | 24.6 | 36.4 (machine load ~200; paper keeps 24.6 from the idle run) | declared_protocol_dl.json |
| Cells / cycles with voltage-limited fast steps (1-100) | 26 / 1,677 | 24 / 1,607 | PROTOCOL_dl.md, COVERAGE.md |
| Dropped taper cells | - | 2017-05-12/6, 2017-06-30/24 (4.8C(80%)-4.8C) | PROTOCOL_dl.md |
| Table 3 derating deviation | 3 cells / 27 | 4 / 36 (/17 26, /21 1, /22 4, /25 5) | CATEGORIES_dl_pl.md, cache |
| Table 3 other extra step | 2 / 3 | 2 / 5 | same |
| Table 3 voltage-limited taper | 26 / 1,568 | 24 / 1,509 | same |
| Table 3 verdicts only after limit | 4 / 13 | 1 / 2 | same |
| Within-policy mixed stratum | 4.8C(80%)-4.8C, 2017-05-12, a pair | 4.8C(80%)-4.8C, 2017-06-30, 3 cells (24: 0, 25, 26) | vlim_within_policy.json (VWP_LOGS=protocol_logs_dl) |
| Confirmed steps / premise (ii) fails | 35,386 / 277 | 35,399 / 295 (239 in /3, /6 unchanged) | plateau_noise.json |
| Table 4 vlim % by band | 14.0 23.4 41.9 51.4 71.1 62.7 | 13.4 21.3 39.6 48.9 69.0 60.8 | CATEGORIES_dl_pl.md |
| Table 4 deviation % | 0.3 5.9 10.0 7.4 1.4 0.0 | 0.3 7.4 13.2 12.6 4.7 0.0 | same |
| Table 4 insufficient % | 0.3 3.4 7.9 12.2 15.2 4.6 | 0.2 2.0 4.7 7.0 11.9 4.6 | same |
| Table 4 finding % limited / other | 1.8/0.4 29.2/3.3 40.9/1.2 37.3/1.0 23.2/0.4 7.4/0.0 | 1.2/0.5 27.5/4.5 40.0/3.3 36.8/3.2 23.9/0.3 7.6/0.0 | same |
| After cycle 100: limited with finding | 12,235 of 37,731 (32.4 %) | 11,510 of 35,932 (32.0 %) | same |
| After cycle 100: other with finding | 612 of 40,908 (1.5 %) | 1,340 of 42,707 (3.1 %) | same |
| After cycle 100: deviation / insufficient | 5,221 (6.6 %) / 7,626 (9.7 %) | 7,958 (10.1 %) / 4,892 (6.2 %) | same |
| Top causes after 100 | post-limit 5,890; derating 3,089; start 1,589 | derating 4,054; start 3,262; post-limit 3,119 | same |
| Onset split insufficient 1/2/3 samples | 9.0 / 9.7 / 10.8 % | 5.5 / 6.2 / 7.3 % | ONSET_SPLIT.md |
| Combined test | 112 runs, 56 cycles, 111 level | 106, 53, 105 | V4_COMBINED_TEST.md |
| Masking (post-step-1-limit faults) | 72 runs, 62 conclusive, 0 dev, 69 ins, 3 taper; F1 46/46 | 48, 38, 0, 45, 3; F1 34/34 | AGED_FAULTS.md |
| F9 spike route | 11/11 deviations -> insufficient; 180/181 conforming -> taper | closed (categories equal unedited) | before_vlim2/AGED_FAULTS.md vs AGED_FAULTS.md |
| Aged unedited dev / ins (300; 600) | 9/7; 1/7 | 12/4; 3/5 | AGED_FAULTS.md |
| F2b at 600 dev/ins/taper | 53/9/3 | 56/6/3 | same |
| Table 7 protocol alarm dev/ins 50-60, 90-100, 190-200 | .001/.002 .010/.012 .070/.035 | .003/.000 .014/.009 .086/.019 | CATEGORIES_dl_pl.md fault-study cells |
| Reach: limited steps (2-100) | 23 | 20 | E1_REACH_*.md |
| Reach D possible (obs) / Dfix possible (obs) | 65 (19) / 70 (20) | 65 (16) / 70 (17) | E1_REACH_D, _Dfix |
| Reach offline AUC A,B,C,D | .973 .977 .979 .959 | .965 .969 .971 .952 | E1_REACH*.md |
| Online limited cycles; first occurrences | 1,116; 28 | 1,101; 24 | E1_ONLINE_D.md |
| LOPO reach TP/FP, first occ. flagged | 800/123, 13 | 793/130, 15 | E1_ONLINE_D.md |
| LOPO point TP/FP, first occ. | 1,078/46, 4 | 1,073/51, 7 | e1_point_D.json |
| Point online AUC; false limit; offline misses, AUC | .985; 145; 7, .847 | .988; 153; 4, .899 | e1_point_D.json |
| Persistence TP/FP | 1,088/28 | 1,077/20 | E1_ONLINE_D.md |
| Variant C online first occ. | 13 of 28 | 14 of 24 | E1_ONLINE_C.md |
| C-rate threshold online | 7,042 excluded, 1 wrong | 7,316 excluded, 0 wrong | REACH_CHECKS.md (2) |
| Online "possible" never reaching | 2,690 | 2,705 | E1_ONLINE_D.md |
| Adjudication frame IET-A / IET-B; sample size | 5,221 / 7,626; 200 | 7,958 / 4,892; 198 | results/adjudication/strata_sizes.csv |

## Claims that shift
1. Aged cells: findings after cycle 100 are now mostly deviations (derating, start outside band), not insufficient
   evidence. Abstract and conclusion reworded to "cannot be attributed to the charger".
2. C-rate threshold vs reachability: the threshold no longer makes a wrong exclusion, so reachability has no remaining
   advantage over it on exclusions (Section 6 and Discussion reworded).
3. Within-policy pair claim reworded (three cells in batch 2017-06-30).
