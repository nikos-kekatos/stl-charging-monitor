# Deadline margin vs level band (readability review M6, 2026-11-17)

experiments/rf_deadline_gap.py over experiments/out/protocol_logs_dl (cycles 1-100, 124 cells; DEADLINE_FIX=1, VLIM_MIN=2, LIMIT_TRIG=1, PAUSE_TRIG=1). Read-only; the monitor code is unchanged.

- cells 124, cycles 12400
- switchDeadline violations (deadline passed before the step started): 192
- of these, the step then starts with a start interval meeting its band: 0
- of these, with the start interval inside its band: 0
- confirmed levels of steps k >= 2: 23004; of these inside a level band: 22865; in-band levels above 1.01 x the band midpoint: 1; largest ratio 1.0133

Examples (file, cycle, step, a, b, bands, deadlines):
