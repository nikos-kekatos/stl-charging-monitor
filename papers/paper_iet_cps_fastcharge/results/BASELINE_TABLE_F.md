# Checker baseline through the same decision table (experiments/baseline_table.py)

QMT = throughput-aware checker with one-sample memory (allowance 1 s, hold 1 s, eps 2 %), limit threshold 3.5945 V, gap rule 60 s; automaton = cached paper runs.

## Faults, cycle 50, 105 cells

QMT alarm on unedited charges: 0.000 (those cells cannot be credited)

| fault   |   n |   auto_det |   qmt_det |   det_p |   auto_rc |   qmt_rc |    rc_p | auto_first_mode   | qmt_first_mode   |
|:--------|----:|-----------:|----------:|--------:|----------:|---------:|--------:|:------------------|:-----------------|
| F1a     | 105 |      1     |     1     |       1 |     1     |    0.981 |   0.5   | levelConfirmed@1  | level@1          |
| F1b     | 105 |      1     |     1     |       1 |     1     |    0.981 |   0.5   | levelConfirmed@1  | level@1          |
| F2a     | 105 |      0.99  |     0.981 |       1 |     0.943 |    0.981 |   0.125 | startInBand@2     | switch@2         |
| F2b     | 105 |      0.981 |     0.971 |       1 |     0.971 |    0.971 |   1     | switchDeadline@2  | switch@2         |
| F3      | 105 |      0.99  |     0.99  |       1 |     0.981 |    0.981 |   1     | switchDeadline@2  | switch@2         |
| F4      | 105 |      1     |     1     |       1 |   nan     |  nan     | nan     | levelConfirmed@1  | switch@2         |
| F6      | 105 |      1     |     1     |       1 |   nan     |  nan     | nan     | startInBand@2     | level@1          |

Pooled detection automaton 0.995, QMT 0.992; difference 95 % CI (policy-clustered bootstrap) -0.002 to 0.009
Detection with the right root cause (F1a, F1b, F2a, F2b, F3): automaton 0.979, QMT 0.979; difference 95 % CI -0.016 to 0.016
