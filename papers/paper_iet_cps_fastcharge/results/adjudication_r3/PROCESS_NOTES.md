# Process notes, round-3 sample (2026-11-16)
- Sample: experiments/r3_sample.py (seed 20261118); 83 Severson charges not in any earlier rated sample. Stratum d needs
  per-charge categories under rule R2, which were not archived per charge; they were recomputed with PAUSE_TRIG=0
  (experiments/out/categories_cache_99999_dl_pl_r2rule.pkl, results/CATEGORIES_dl_pl_r2rule.md); the whole-life R2
  shares match results/RULES_SIDE_BY_SIDE.md (R2 column) exactly.
- Helper experiments/r3_trace.py prints dataset, cell, cycle, declared policy and raw samples only (copy of
  dev_r2_trace.py with the folder changed); SAMPLE.csv has no category column (a batch_no column only).
- Raters: A = Claude Opus, B = Claude Sonnet, three batches each, default settings, private scratch directories;
  agreement 80/83; disagreements T008, T014, T062 settled by a third Claude Opus (consensus.csv).
