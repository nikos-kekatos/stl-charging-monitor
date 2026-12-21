# Rater instructions: charges after cycle 100 (Severson et al. LFP fast-charging data)

You rate recorded fast charges of A123 LFP cells (nominal 1.1 Ah, voltage limit 3.6 V). Each charge was declared as a
multistep constant-current policy "C1(Q1%)-C2": current C1 (C-rate) from 0 to Q1 % throughput, then C2 up to 80 %,
then 1C to the end (constant voltage at 3.6 V may follow at the end). You decide, for each charge, whether the cycler
did something the declaration does not allow that the voltage limit does not explain.

## Material (use only these)
- Plot: `results/adjudication/plots/<ID>.png`. Top: current (C-rate) vs throughput (% of 1.1 Ah), with the declared
  level bands (blue) and the switching bands of +-2 % throughput around Q1 and 80 % (orange). Bottom: voltage with the
  3.6 V limit (red). Purple dotted lines: sampling gaps over 60 s.
- Charge identity: `results/ADJUDICATION_post100_sample.csv` (ID, batch, cell, declared policy, cycle).
- Raw samples (allowed and encouraged when a decision depends on whether the voltage was at the limit; the plot cannot
  separate 3.598 V from 3.600 V):
  `.venv/bin/python experiments/adjudication_trace.py <ID> --steps` (samples around every current change and gap),
  `.venv/bin/python experiments/adjudication_trace.py <ID> <q_from> <q_to>` (all samples in a throughput range),
  `.venv/bin/python experiments/adjudication_trace.py <ID> --cycle <n>` (same cell, a neighbouring cycle).
  Run these from `papers/paper_iet_cps_fastcharge`.
Do NOT open anything else under results/, experiments/out/, ../paper_stl_charging/, reviews/ or any monitor output,
log or cache; do not read the monitor code. Your rating must be blind to every monitor verdict.

## Labels (exactly one per charge)
1. **Departure**: the cycler did something the declaration does not allow and the voltage limit does not explain.
   Examples: a level outside its band while the voltage is below the limit; a switch outside its band while below the
   limit; an extra or missing step; a lower step that starts before the voltage approaches 3.6 V.
2. **Protective**: every difference from the declaration happens at or after the voltage reaches 3.6 V (within a few mV,
   i.e. about 3.595 V or above). Examples: a taper, a step cut short, a lower plateau after the limit.
3. **Data**: the difference comes from the log. Examples: a gap, a truncated charge, a duplicated or reordered sample,
   a start from a high state of charge.
4. **Cannot tell**: the trace does not allow a decision; give the reason in the cause field.
0. **No difference**: the charge follows its declaration everywhere (protocol amendment of 2026-11-16: the four
   labels above have no slot for a fully conforming charge).

## Output
One CSV row per charge, columns exactly: `ID,label,q_departure,confidence,cause`
- label: 0, 1, 2, 3 or 4 (a charge with several differences gets the label of the first one that is not
  protective; 1 wins over 3 if both apply)
- q_departure: throughput (%) of the first departure if label 1, else empty
- confidence: high or low
- cause: at most 10 words, no commas
