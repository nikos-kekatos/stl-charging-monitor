# Hand adjudication protocol for charges after cycle 100 (shared by the IET and STL papers)

Written 2026-11-15 for the fresh red team of IET v4 (R3, action #7) and the STL paper's red-team point P1. Both papers
use this one sampling frame, sample and protocol. The IET paper reports strata IET-A and IET-B (its automaton's
findings). The STL paper reports strata STL-C to STL-F (disagreements between the STL monitor and the automaton).
No rating has been done yet. The ratings must come from two people.

## Sample
- Frame: every charge after cycle 100 of the 120 cells other than the four 4.36C cells (78,639 charges), as listed in
  `../paper_stl_charging/results/s1_cycles.csv.gz`.
- Sampler: `experiments/rf_adjudication_sample.py`, seed 20261115, without replacement. In total 198 charges (two charges fall in two strata and are rated once).
  No charge falls in two strata.

| Stratum | Definition | Frame | Sampled |
|---|---|---|---|
| IET-A | decision table: deviation | 7,958 | 50 |
| IET-B | decision table: insufficient evidence | 4,892 | 50 |
| STL-C | STL violation, decision table not deviation | 770 | 25 |
| STL-D | decision table deviation, STL inconclusive | 7,053 | 25 |
| STL-E | decision table insufficient, STL satisfied | 1,894 | 25 |
| STL-F | decision table taper, STL inconclusive | 1,985 | 25 |

- Files: `results/ADJUDICATION_post100_sample.csv` (ID, cell, cycle; no verdicts); plots in
  `results/adjudication/plots/<ID>.png` (only 3 rendered so far; render all with `--plots all`, which takes about 2 min);
  the key with strata and verdicts in `results/adjudication/KEY_do_not_open_before_rating.csv`.

## What the raters see
Each plot shows current and voltage against throughput for one charge. It also shows the declared level bands (blue),
the switching bands of plus or minus 2 % (orange), the 3.6 V limit (red) and the sampling gaps above 60 s (purple,
dotted). The plot shows no monitor verdict and no stratum. Raters may open the raw trace
(`data/processed/<batch>/cell<NNN>.npz`, cycle as listed) and neighbouring cycles of the same cell.

## Labels (one per charge, per rater)
1. **Departure**: the cycler did something the declaration does not allow and the voltage limit does not explain. Examples
   are a level outside its band while below the limit, a switch outside its band while below the limit, an extra
   or missing step, or a lower step that starts before the voltage approaches 3.6 V.
2. **Protective**: every difference from the declaration happens at or after the voltage reaches 3.6 V. Examples are a
   taper, a step cut short, or a lower plateau after the limit.
3. **Data**: the difference comes from the log. Examples are a gap, a truncated charge, a duplicated or reordered
   sample, or a start from a high state of charge.
4. **Cannot tell**: the trace does not allow a decision. Give the reason in one line.

Each rater also gives:
- the throughput of the first departure, if label 1;
- confidence (high / low);
- a free-text cause in at most 10 words.

## Procedure
1. Both raters first label five calibration charges from cycles 1-100. These are chosen by a third person from cells
   outside the sample, and are not reported. The raters then agree on how to read the plots.
2. Each rater labels all 198 charges independently, in ID order, without the key. Ratings go to
   `results/adjudication/ratings_<rater initials>.csv` with the columns ID, label, q_departure, confidence, cause.
3. Agreement: Cohen's kappa on the four labels, overall and per stratum, computed before any discussion.
4. Disagreements are resolved by discussion, and the consensus label is recorded with the reason in
   `results/adjudication/consensus.csv`. Unresolved charges stay "cannot tell".
5. Analysis (a script, written once the ratings exist):
   - share of each label per stratum with Wilson 95 % intervals (k/n);
   - for IET-A and IET-B, a frame-weighted estimate of the real departures among the post-cycle-100 findings
     (weights 7,958 and 4,892);
   - for STL-C to STL-F, the share in which the STL verdict and in which the automaton verdict agrees with the consensus.

## Reporting rules
- Report kappa, the k/n per stratum and the intervals. Do not report a share without its stratum.
- A finding confirmed as a departure is a deviation of the recorded charge from its label. It is not a battery fault.
- Raters are named in the acknowledgements or the author contributions, with their roles.

## Redrawn 2026-11-15 (VLIM_MIN=2 default)
The IET decision table now needs two consecutive samples at the limit for a voltage-limit event. The sample was redrawn
with the same seed on the new categories (companion categories from experiments/out/categories_cache_99999_dl_pl.pkl,
STL verdicts unchanged from ../paper_stl_charging/results/s1_cycles.csv.gz). The previous sample, key, plots and protocol
are in results/adjudication/before_vlim2/. Rating had not started.

## Carried out 2026-11-16 with LLM raters (user decision: "two model raters, disclosed")
- Sample: the LIMIT_TRIG=1 redraw (199 charges; frames IET-A 1,682, IET-B 11,165, STL-C 1,036, STL-D 1,312,
  STL-E 2,157, STL-F 2,158; results/adjudication/strata_sizes.csv). The frame table above is the older draw.
- Raters: A = Claude Opus subagents, B = Claude Sonnet subagents, three batches of 66-67 each, blind (key moved out of
  the repo during rating). Written instructions results/adjudication/rater_kit/RATER_INSTRUCTIONS.md replace the
  calibration round; amendment: label 0 "no difference". Raw samples via experiments/adjudication_trace.py.
- Consensus: 12 disagreements settled by a third LLM (Claude Opus) blind to the key (results/adjudication/consensus.csv).
- Analysis: experiments/adjudication_analysis.py -> results/ADJUDICATION.md. Agreement 187/199, kappa 0.787
  (departure vs not 0.618). This is NOT a human adjudication; a human two-rater pass remains possible on the same kit.
