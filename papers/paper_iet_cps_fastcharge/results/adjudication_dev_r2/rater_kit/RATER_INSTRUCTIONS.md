# Rater instructions: fast charges of LFP cells (Severson et al. 2019 batches and the HUST batch)

You rate recorded fast charges of A123 LFP cells (nominal 1.1 Ah, voltage limit 3.6 V). Each charge has a declared
multistep constant-current policy:
- Severson batches: two fast steps. Step 1 at C1 (C-rate) from 0 % to Q1 % of 1.1 Ah, step 2 at C2 from Q1 % to
  80 %, then 1C from 80 % to the end (constant voltage at 3.6 V may follow). If C1 = C2 the two steps form one step;
  a switch between nearly equal currents may not be visible in the current. The declared policy is written as
  "C1 to Q1% then C2 to 80% then 1C".
- HUST batch: one fast step at 5C from 0 to 78 % of 1.1 Ah, then 1C to the end (constant voltage at 3.6 V follows).
  The cycler pauses about 30 s between the 5C step and the 1C step, without samples.
You decide, for each charge, whether the cycler did something the declaration does not allow that the voltage limit
does not explain.

## Material (use only these)
- Plot: `results/adjudication_dev_r2/plots/<ID>.png`. Top: current (C-rate) vs throughput (% of 1.1 Ah), with the
  declared level bands (blue) and the switching bands of +-2 % throughput around each switch and the end of the fast
  steps (orange). Bottom: voltage with the 3.6 V limit (red). Purple dotted lines: sampling gaps over 60 s.
- Charge identity: `results/adjudication_dev_r2/SAMPLE.csv` (ID, dataset, cell, declared policy, cycle).
- Raw samples (allowed and encouraged when a decision depends on whether the voltage was at the limit; the plot cannot
  separate 3.598 V from 3.600 V):
  `.venv/bin/python experiments/dev_r2_trace.py <ID> --steps` (samples around every current change and gap),
  `.venv/bin/python experiments/dev_r2_trace.py <ID> <q_from> <q_to>` (all samples in a throughput range),
  `.venv/bin/python experiments/dev_r2_trace.py <ID> --cycle <n>` (same cell, another cycle).
  Run these from `papers/paper_iet_cps_fastcharge`.
Do NOT open anything else under results/ (in particular no KEY file), experiments/out/, data/processed_*/ notes,
../paper_stl_charging/, the other results/adjudication*/ folders, reviews/, STATUS.md, the paper .tex/.pdf files or any monitor output, log or cache; do not
read the monitor code. Your rating must be blind to every monitor verdict.

## Labels (exactly one per charge)
1. **Departure**: the cycler did something the declaration does not allow and the voltage limit does not explain.
   Examples: a level outside its band while the voltage is below the limit; a switch outside its band while below the
   limit; an extra or missing step; a lower step that starts before the voltage approaches 3.6 V.
2. **Protective**: every difference from the declaration happens at or after the voltage reaches 3.6 V (within a few mV,
   i.e. about 3.595 V or above). Examples: a taper, a step cut short, a lower step after the limit, an early switch to
   1C right after the voltage reached the limit.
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
