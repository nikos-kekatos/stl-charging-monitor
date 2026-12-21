# Fresh red team v4: experiment results and suggested text (2026-11-15)

Actions from reviews/redteam_fresh_v4_ACTIONS_2026-11-15.md. Flags F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1. Proportions
are given as k/n [Wilson 95 % interval]. The step log is in results/REDTEAM_FRESH_RUNLOG.md. Nothing here has been put into
main_v4.tex or supplement_v4.tex.

## #10 Sampling interval (T4): results/SAMPLING_MAX.md, experiments/rf_sampling_max.py
- The fast-step sampling interval is at most 5.07 s over all 124 cells and cycles 1-100: 12,400 cycles and 3,234,710
  fast-step intervals, with gaps above 60 s excluded. The per-cycle maximum has a median of 5.019 s and a 99th
  percentile of 5.038 s. Every cycle has at least one interval above 5.000 s, which is logger jitter around a nominal
  5 s. Only 2 cycles have an interval above 5.05 s.
- At the C1 -> C2 switch, no interval exceeds 5.05 s outside a gap (0 of 10,700 switches; maximum 5.039 s).
  2 switches fall inside a gap above 60 s.
- Premise Delta <= 5 s therefore fails by up to 0.07 s. The 1 % noise slack of the deadline absorbs it.
- Suggested text, main l.190. Old: "logged at most about 5 s apart during the fast steps". New: "logged at most 5.07 s
  apart during the fast steps (nominally every 5 s)". In Proposition 1 or the sentence after it, add: "With the
  recorded jitter, Delta is at most 5.07 s."

## #8b Reachability checks (T5, R4, R5): results/REACH_CHECKS.md, experiments/rf_reach_checks.py
(1) **Corner evaluation.** The closed-form one-RC model is evaluated at every corner of the box (Rp, tau, vp0, I +- I_TOL,
start q) on a 0.02 % throughput grid, with the same band and limit rules. It does not reproduce the JuliaReach verdicts
exactly.
- Offline (variant D) agreement is 218/231 steps; online at the switch it is 8,302/8,802 cycles.
- Some steps are excluded by the corners but called possible by Julia: 6 offline and 190 online. In these the Taylor-model
  enclosure is wider than the corners, so Julia is more conservative. None of the 190 cycles reaches the limit.
- Some steps are excluded by Julia but called possible by the corners: 5 offline and 199 online. In all of them the
  corners reach 3.6 V within 0.5-3 % of the planned end (offline q 77.0-79.0 % for q1 = 80 %). In that region e1_reach.jl
  drops reach sets whose throughput interval straddles q1 - 0.5 %, so they are never tested against the limit.
  One of the 5 offline steps is the wrong exclusion, 2017-05-12/20 step 1. The corners call it possible from 78.0 %;
  the cycle reaches the limit at 77.6 %.
- Online, the corner rule has 0 wrong exclusions (0 of 4,987 corner-excluded cycles reach the limit). Julia also has 0
  of 4,996.
- Consequence for the paper: the set-based computation adds no capability over corner evaluation for this model. The
  one wrong exclusion is partly an artefact of the end-window rule in e1_reach.jl. That rule ignores sets that straddle
  q1 - 0.5 % instead of testing the part before it. Suggested text, replacing the TODO at main l.644: "For this linear
  model with constant current per mode, evaluating the closed-form voltage at the corners of the parameter box gives
  the same verdict for 218 of the 231 steps and 8,302 of the 8,802 online cycles. The differences come from the wider
  Taylor-model enclosure (6 and 190 steps called possible only by the reachability analysis) and from reach sets that
  straddle the end of the verdict window, which the analysis does not test (5 and 199). One of these 5 steps is the
  wrong exclusion (2017-05-12/20), which the corner evaluation calls possible from 78.0 % throughput." Optionally fix
  e1_reach.jl to test the part of a straddling set before q1 - 0.5 %. That needs a Julia rerun, which was NOT done.
(2) **C-rate threshold baseline, online.** The rule excludes step 2 when C2 is below the smallest C2 at which a cycle of
another policy reached the limit (leave-one-policy-out). It excludes 7,042 of 8,802 cycles, with 1 wrong exclusion.
Reachability excludes 4,996 with 0 wrong. Every reachability exclusion is also a C-rate exclusion: 4,996 both,
0 reachability only, 2,046 C-rate only. Suggested text, replacing the TODO at main l.661: "A threshold on the step-2
current, set leave-one-policy-out, excludes 7,042 cycles, including all 4,996 that the reachability analysis excludes,
and is wrong on one cycle that reaches the limit. The reachability analysis makes no wrong exclusion."
(3) **Variant selection out of sample.** Selecting the narrowest variant whose envelope covers at least 99 % of
the samples in both cycles 2-5 and 6-25 again gives D: coverage 0.9964 / 0.9966, width 80.9 mV. Its exclusions are then
scored against the limits observed in cycles 26-100:
- variant D excludes 163 steps, and 1 of them is observed (2017-05-12/20, which already reaches the limit in cycles 2-25);
- A, B and C exclude 121, 142 and 155 steps with 0 observed in cycles 26-100;
- 23 steps reach the limit in cycles 26-100.
Suggested text, replacing the TODO at main l.647: "Selected on cycles 2 to 25 alone, the rule again gives variant D.
Scored on cycles 26 to 100, it excludes 163 steps, one of which (2017-05-12/20) reaches the limit."

## #12 Intervals (R8, R9): results/CI_TABLES_v4.md, experiments/rf_ci_tables.py
- Table 5: Wilson interval on 105 runs, plus a cluster bootstrap over policies (B = 2,000).
  - A detection of 105/105 is [0.965, 1.000]; 104/105 is [0.948, 0.998]; 0/105 is [0, 0.035].
  - BMS F1b 85/105 is 0.81 [0.72, 0.87]; static F6 91/105 is 0.87 [0.79, 0.92].
  - F8 protocol: the table prints the conclusive 0.01 (1/105). The CI file also gives all verdicts, 5/105.
- Table 6, at a 2.5 % shift:
  - early switch: monitor (conclusive) 67/105 = 0.64 [0.54, 0.72], checker (3 s allowance) 9/105 = 0.09 [0.05, 0.16];
  - late switch: monitor 103/105 = 0.98 [0.93, 0.995], checker 6/105 = 0.06 [0.03, 0.12].
- Table 7 (R9): with denominator 105, counting runs that have no feature vector as misses:
  - F3: LOF own 93/105 = 0.89 [0.81, 0.93] (was 0.979 of 95); AE other 55/105 = 0.52;
  - F4: own 98/105 = 0.93 [0.87, 0.97] (was 1.00 of 98).
  Suggested caption change: "105 runs per fault; runs whose edited charge records less than 80 % throughput give no
  feature vector and count as misses".
- Table 8 (simulator): per-run records were not stored, so k = round(p n). Wilson on 183 runs, plus a conservative
  interval with n = 61 policies:
  - 183/183 is [0.979, 1]; with n = 61 it is [0.941, 1];
  - nominal false alarms 0/183 are [0, 0.021].
- Table 9 (UConn): Wilson on 288-300 runs per fault, listed in the file.
- Suggested text: add one sentence to the Table 5 caption, "Intervals (Wilson, 95 %) are in Supplementary Table SX;
  105/105 corresponds to [0.965, 1]." Also add a supplement table built from CI_TABLES_v4.md.

## #7 Hand adjudication (R3), sample and protocol only: reviews/ADJUDICATION_PROTOCOL.md
- experiments/rf_adjudication_sample.py (seed 20261115) draws 200 charges after cycle 100. The frame is 78,639 charges of
  120 cells. The strata are:
  - IET-A deviation: 50 of 5,221;
  - IET-B insufficient: 50 of 7,626;
  - STL-C/D/E/F: 25 each of 847 / 4,732 / 2,228 / 2,047.
- No charge falls in two strata.
- Files:
  - IDs: results/ADJUDICATION_post100_sample.csv;
  - key, with verdicts: results/adjudication/KEY_do_not_open_before_rating.csv;
  - 3 example plots: results/adjudication/plots/R000-R002.png. Render all with `--plots all`.
- Rating is not done. It needs two people.
- Suggested placeholder sentence for the paper, until the rating exists: "Two raters labelled a stratified random sample
  of 100 post-cycle-100 findings (50 deviations, 50 insufficient evidence) without seeing the verdicts; \TODO{kappa,
  shares with intervals}."

## #13 Learned detectors at lower alarm rates (R10): results/E2B_MATCHED_f2bx.md, experiments/phys/rf_e2b_matched.py
These are the own-cell (CELL) detectors, trained on cycles 2-39. The threshold is set at the 98th, 99th, 99.5th and
99.7th percentile of cycles 40-49. Scores are cached in experiments/out/e2b_rows_f2bx.pkl.
- At the strictest threshold (99.7th percentile), LOF and the autoencoder still alarm on 3.98 % and 2.42 % of unedited
  charges in cycles 50-60 (n = 1,155). In cycles 90-100 they alarm on 14.0 % and 14.1 %; in cycles 190-200 on 34.7 % and
  28.5 %. A calibration percentile cannot bring them to the monitor's 0.09 % deviation rate (cycles 50-60), because the
  charges drift away from the calibration cycles.
- At that threshold they still detect almost every fault:
  - LOF and the autoencoder each detect F1a, F1b, F2a, F6 and F8 in 105/105 runs, F2b 102/105, F5 101/105, F3 93/95 and
    F4 98/98;
  - F7: LOF 81/105, autoencoder 50/105.
- The isolation forest reaches 0.43 % alarms but then detects little: F1a 65/105, F2a 3/105, F2b 1/105.
- The AUC of each fault against unedited cycles 50-60 is 0.97-1.00 for LOF and the autoencoder on F1-F8 (F2b 0.98/0.99,
  F5 0.97/0.98, F7 0.97/0.95), and near 0.5 for F9 for every detector.
- Suggested text, Section 7.4: "Moving the own-cell threshold to the 99.7th percentile of cycles 40 to 49 lowers their
  alarm rate on cycles 50 to 60 only to 2.4 % to 4.0 %, against 0.09 % deviations for the monitor, and to 14 % by cycles
  90 to 100, while they still detect almost every fault (AUC 0.97 to 1.00 for F1 to F8)." The claim stays as it is: the
  own-cell detectors detect more, at a higher alarm rate that grows with age. The matched-rate comparison cannot be made
  at 0.3 %.

## #3 Observed-onset rule at 1 / 2 / 3 samples (T7): results/ONSET_SPLIT.md, experiments/rf_onset_split.py
The rule is set with the ONSET_MIN flag in categories.py; the default is 2, so earlier runs are unchanged. At 2 samples
the run reproduces CATEGORIES_dl_pl exactly.
- Cycles 1-100: the rule changes only the one cut-plateau cell (2017-06-30/23, 96 cycles).
  - Taper/insufficient: 96/0 at 1 sample, 79/17 at 2 (paper), 38/58 at 3.
  - Every other row of Table 3 is identical at 1, 2 and 3 samples.
- After cycle 100 (78,639 charges): deviation 5,221 (6.64 %) at every setting. Insufficient evidence is 7,077 (9.00 %),
  7,626 (9.70 %) and 8,460 (10.76 %) for 1, 2 and 3 samples. Taper is 26,045, 25,496 and 24,662.
- Suggested text for rule 1 (#2b, keep rule 1): "The rule decides one cell in cycles 1 to 100. With one, two or three
  samples at the next declared level, its 96 cut cycles split into 96/0, 79/17 and 38/58 tapers and insufficient
  evidence, and after cycle 100 insufficient evidence changes from 9.0 % to 9.7 % and 10.8 % of charges; no deviation
  changes."

## #4 Masking after a step-1 voltage limit (T2): results/AGED_FAULTS.md (masking table), experiments/rf_aged_faults.py
- **Masking is confirmed.** Faults were injected into charges whose first voltage-limit event lies in step 1: F2b, F3
  and the new C2-level faults F10a and F10b (step-2 plateau current x0.92 / x1.08), at cycles 50, 300 and 600.
  - The decision table reports a deviation in 0/72 runs [0, 0.05]. Without the table, the automaton has a new conclusive
    verdict in 62/72 [0.76, 0.92]: F3 20/22, F10a/F10b 14/14 each, F2b 14/22.
  - The table makes 69 of them insufficient evidence and 3 (F2b at cycle 600) protective taper.
  - In the same charges, step-1 level faults F1a and F1b, which lie before the limit, stay deviations in 23/23 runs each.
- **A second masking route.** F9 is one 3.62 V voltage sample in step 1. It changes every unedited deviation at cycles
  50, 300 and 600 into insufficient evidence (11/11: 1, 9 and 1). It also turns every conforming charge into a
  protective taper (180/181). The automaton's verdicts are unchanged (0 new), but the category is not. A single
  spurious or spoofed sample above the limit therefore hides an earlier deviation from the decision table. The cause is
  that rule 2 counts only violations before the first limit event, and F9 places that event first.
- Suggested text: in the threats paragraph and the abstract, "Under this declaration, a fault that follows a
  voltage-limit event is reported as insufficient evidence, never as a deviation: in 72 injected late switches, skipped
  steps and wrong C2 levels after a step-1 limit, the automaton gave a new verdict in 62 and the decision table a
  deviation in none. One voltage sample above 3.6 V in step 1 has the same effect on every earlier deviation (11 of
  11)."
- Possible code fix (not applied): count the first limit event only after two consecutive samples at the limit, or only
  when V stays >= 3.59 V for t_c. This would need a rerun of categories and of this test.

## #5 Faults at cycles 300 and 600 (R2): results/AGED_FAULTS.md, experiments/rf_aged_faults.py
Recorded charges at cycles 50, 300 and 600 cover 105, 104 and 66 cells.
- **Unedited charges.**
  - Decision table: deviation 1/105, 9/104 and 1/66; insufficient evidence 0, 7 and 7.
  - Any automaton verdict: 2, 17 and 12.
  - Throughput-aware checker (3 s allowance) alarms: 0, 7 and 11. Static checker: 0, 2 and 6.
- **Detection by the automaton (conclusive, credited against the unedited charge), cycles 50 / 300 / 600.**
  - F1a, F1b and F4: 1.00 at all three cycles (cycle 600: 66/66).
  - F2a: 104/105, 96/102 and 55/55.
  - F2b: 103/105, 101/104 [0.92, 0.99] and 60/65 [0.83, 0.97].
  - F3: 104/105, 103/104 and 64/65.
  - F5: 1.00 at all three cycles.
  - F6: 105/105, 103/104 and 66/66.
  - F10a/F10b: 104/104, 101/102 and 60/60.
  - F7: 0 at all three cycles.
  - F8 (conclusive): 1/105, 4/104 and 8/66.
  - Median delays are unchanged with age: 8.2-8.3 s for level faults and 25 s for late switches.
- **The throughput-aware checker loses detection with age, through its own unedited alarms.**
  - F1a: 105/105, 97/104 and 55/66.
  - F2b: 102/105, 94/104 and 55/65.
- **In-band switch shifts (<= 2 %), conclusive automaton alarms, cycles 50 / 300 / 600.**
  - Early: 8/347 (0.02), 17/325 (0.05) and 7/181 (0.04).
  - Late: 108/420 (0.26), 100/416 (0.24) and 59/260 (0.23).
  - Throughput-aware checker: 0-5 alarms at every age.
  - Most late in-band alarms come from the edits at 1.75 % and 2 %, where the last C1 sample already lies past the band
    (paper l.765).
- **Detection at a 2.5 % shift, cycles 50 / 300 / 600.** The automaton: early 0.64, 0.61 and 0.74; late 0.98, 0.96
  and 0.92. The checker (3 s): early 0.09, 0.03 and 0.02; late 0.06, 0.04 and 0.00.
- **Category of the edited charge.** At cycle 600 the decision table reports a deviation in only 53/65 F2b and 53/65 F3
  runs, against automaton detection of 60/65 and 64/65. The rest are insufficient evidence (9 and 12), because of
  post-limit masking (#4). At cycle 300: 95/104 for both.
- Suggested text: "At cycles 300 and 600 the automaton still detects every level and order fault and 0.92 to 1.00 of
  the switch faults, with the same delays, but the decision table reports 0.82 of the late switches and skipped steps
  at cycle 600 as deviations, the rest as insufficient evidence after a voltage limit (Supplementary Table SX)."
- STL overlap: the IET paper now owns these automaton aged-cycle numbers. The STL paper's s2a comparator columns
  (AUT 1.9 / 16.3 / 18.2 % unedited alarms) count all automaton verdicts on 105 / 104 / 65 cells. The values here are
  2/105 (1.9 %), 17/104 (16.3 %) and 12/66 (18.2 %), so they agree.

## #6 Detection against in-band alarms (R1, S6): results/SWITCH_CURVE.md, switch_curve.json/.dat, experiments/rf_switch_curve.py
The run is at cycle 50 on 105 cells. Each method's switching tolerance e is varied over 1-3 %. In band means shifts of
0.5-2 %; out of band means 2.5-5 %.
- **QM is a new baseline.** It is the throughput-aware checker plus one-sample memory: a start-band test on the
  throughput interval [last sample at the old level, first sample of the new level]. The new level must hold for the
  run-length allowance of 1 or 3 s, so that the start-up ramp is filtered out. This baseline removes most of the
  monitor's near-band advantage.
- **Early switch at 2.5 %, at e = 2 %.**
  - QM3: 85/105 = 0.81 [0.72, 0.87], against 67/105 = 0.64 [0.54, 0.72] for the automaton (conclusive) and 9/105 for
    the stateless checker.
  - In-band alarms: QM3 24/347 = 0.07 [0.05, 0.10]; automaton 8/347 = 0.02 [0.01, 0.05].
- **Late switch at 2.5 %, at e = 2 %.**
  - QM3: 95/105 = 0.90 [0.83, 0.95]; automaton 103/105 = 0.98; stateless 6/105.
  - In-band alarms: QM3 121/420 = 0.29 [0.25, 0.33]; automaton 108/420 = 0.26 [0.22, 0.30].
- **Matched points on the curve.**
  - Late: automaton at e = 2.5 % detects 392/420 out-of-band runs with 24/420 in-band alarms. QM3 at e = 2.5 % detects
    394/420 with 40/420 in-band alarms.
  - Early: automaton at e = 2 % detects 375/420 with 8/347 in-band alarms. QM3 at e = 2.5 % detects 318/420 with 0/347.
  - The curves cross. Neither method dominates.
- **Unedited charges.** QM and QS raise no alarm on any of the 105 unedited charges at any e. The automaton raises a
  verdict on 2/105 at e >= 1.5 and on 5/105 at e = 1.
- **This contradicts a current paper claim.** "A switch just beyond the band is detected by the protocol monitor and
  rarely by the checker" holds only against the stateless checker. A checker that remembers one sample, and so
  compares the start interval with the band, detects near-band switches as often as the monitor at a similar in-band
  alarm rate. What the monitor still adds:
  - verdicts named by obligation and step;
  - the confirmation-time delay bound;
  - order and extra-step obligations;
  - the decision-table categories.
  Near-band sensitivity is not on this list.
- Suggested text, abstract and Section 7.2: "A per-sample checker that knows the throughput and remembers the last
  sample at the previous level detects switches beyond the band as often as the monitor (0.81 vs 0.64 early, 0.90 vs
  0.98 late, at 2.5 %), at a comparable rate of alarms on in-band shifts (Figure X). The monitor adds named
  obligations, order checks and the categories, not sensitivity." Figure X can be drawn from results/switch_curve.dat
  (in-band alarm on x, detection on y, one curve per method and fault).
