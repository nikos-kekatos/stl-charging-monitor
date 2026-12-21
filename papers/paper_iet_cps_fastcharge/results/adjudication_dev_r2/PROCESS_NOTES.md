# Process notes, deviation sample r2 (2026-11-16)
- Raters: A = Claude Opus (3 batches), B = Claude Sonnet (3 batches), default sampling settings, private scratch directories.
- Agreement 61/61; no disagreements, so no third adjudicator was run; consensus.csv is header-only.
- Because perfect agreement is unusual, the trace helper experiments/dev_r2_trace.py was checked for leakage of the
  monitor verdict: it prints only dataset, cell, cycle, declared policy and raw samples (t, q, I, V, dt). No verdict,
  category or key field is read or printed. SAMPLE.csv holds no category column.
