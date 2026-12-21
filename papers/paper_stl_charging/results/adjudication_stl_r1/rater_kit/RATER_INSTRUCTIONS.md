# Rater instructions: aged fast charges from three LFP datasets (STL round-1 sample, 2026-11-16)

Adapted from ../paper_iet_cps_fastcharge/results/adjudication/rater_kit/RATER_INSTRUCTIONS.md (same labels and output).

You rate recorded fast charges of lithium iron phosphate cells (nominal 1.1 Ah, charger voltage limit 3.6 V). Each
charge was declared as a multistep constant-current policy: a current level (C-rate) for each fast step up to a stated
throughput, then 1C up to 3.6 V, then constant voltage at 3.6 V. The declaration of each charge is in its plot title
and in `SAMPLE.csv`. Three forms occur:
- `C1(Q1%)-C2`: C1 from 0 to Q1 % throughput, then C2 up to 80 %, then 1C.
- four steps `L1-L2-L3-L4` over 0-20, 20-40, 40-60 and 60-80 % throughput, then 1C. Adjacent steps with the same
  level form one step.
- `5C up to 78 %`, then 1C.
You decide, for each charge, whether the cycler did something the declaration does not allow that the voltage limit
does not explain.

## Material (use only these)
- Plot: `results/adjudication_stl_r1/plots/<ID>.png`. Top: current (C-rate) vs throughput (% of 1.1 Ah), with the
  declared level bands (blue, +-3 % of the level, at least 0.05C) and the switching bands of +-2 % throughput around
  each switch and the end of the fast steps (orange). Bottom: voltage with the 3.6 V limit (red). Purple dotted
  lines: sampling gaps over 60 s.
- Charge identity: `results/adjudication_stl_r1/SAMPLE.csv` (ID, dataset, cell, cycle, declaration).
- Raw samples (allowed and encouraged when a decision depends on whether the voltage was at the limit; the plot cannot
  separate 3.598 V from 3.600 V). Run from `papers/paper_stl_charging`:
  `../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py <ID> --steps` (samples around
  every current change and gap),
  `../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py <ID> <q_from> <q_to>` (all
  samples in a throughput range),
  `../paper_iet_cps_fastcharge/.venv/bin/python experiments/adjudication_trace_stl.py <ID> --cycle <n>` (same cell,
  another cycle).
Do NOT open anything else under results/ (in particular not `KEY_do_not_open_before_rating.csv`), experiments/out/,
reviews/, STATUS.md, ../paper_iet_cps_fastcharge/results/ or any monitor output, log or cache; do not read the monitor
code. Your rating must be blind to every monitor verdict.

## Labels (exactly one per charge)
1. **Departure**: the cycler did something the declaration does not allow and the voltage limit does not explain.
   Examples: a level outside its band while the voltage is below the limit; a switch outside its band while below the
   limit; an extra or missing step; a lower step that starts before the voltage approaches 3.6 V.
2. **Protective**: every difference from the declaration happens at or after the voltage reaches 3.6 V (within a few mV,
   i.e. about 3.595 V or above). Examples: a taper, a step cut short at the limit, a lower plateau after the limit.
3. **Data**: the difference comes from the log. Examples: a gap, a truncated charge, a duplicated or reordered sample,
   a start from a high state of charge.
4. **Cannot tell**: the trace does not allow a decision; give the reason in the cause field.
0. **No difference**: the charge follows its declaration everywhere.

## Output
One CSV row per charge, columns exactly: `ID,label,q_departure,confidence,cause`
- label: 0, 1, 2, 3 or 4 (a charge with several differences gets the label of the first one that is not
  protective; 1 wins over 3 if both apply)
- q_departure: throughput (%) of the first departure if label 1, else empty
- confidence: high or low
- cause: at most 10 words, no commas
Batches: rating_batch 1, 2, 3 in SAMPLE.csv (20 charges each). Write `ratings_<rater>_b<batch>.csv` into
`results/adjudication_stl_r1/`.
