# Held-out adjudication: process notes (2026-11-16)

- Sample drawn by experiments/heldout_sample.py (seed 20261116) after the rules were frozen; 121 charges.
- Raters: A = Claude Opus, B = Claude Sonnet, three batches each (b1 H000-H040, b2 H041-H081, b3 H082-H120), blind to
  the key; disagreements (8) settled by a third Claude Opus adjudicator (consensus.csv).
- Blinding incident: rater B, batch b1, shared a scratch directory with another rater and saw part of that rater's raw
  trace dump for H082-H099 (sample data only: no ratings, no key). It rated a different batch (H000-H040). Blinding of
  the labels to the monitor verdicts is intact.
- Close calls named by the adjudicator: H021, H027, H039 (duplicated log row in the 80 % rest; data, 0 also
  defensible); H052, H067 (tiny tapers; protective, 0 also defensible). Sensitivity in results/ADJUDICATION_HELDOUT.md.
- Human rating of the same kit: AUTHOR TODO.
