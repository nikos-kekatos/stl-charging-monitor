# S2b automaton crediting: any new obligation vs conclusive new obligations (experiments/s2b_aut_crediting.py)

From results/s2b_runs.csv.gz; policies whose fault-free charge has no automaton obligation.

| regime   | fault   |   AUT_n |   any_new |   conclusive_new |   AUT_any |   AUT_conc |
|:---------|:--------|--------:|----------:|-----------------:|----------:|-----------:|
| cal      | F1a     |      61 |        61 |               61 |     1     |      1     |
| cal      | F1b     |      61 |        61 |               61 |     1     |      1     |
| cal      | F2a     |      61 |        61 |               61 |     1     |      1     |
| cal      | F2b     |      61 |        61 |               61 |     1     |      1     |
| cal      | F3      |      61 |        61 |               61 |     1     |      1     |
| cal      | U1      |      61 |         1 |                1 |     0.016 |      0.016 |
| cal      | U2      |      61 |         0 |                0 |     0     |      0     |
| cal      | U3      |      61 |         0 |                0 |     0     |      0     |
| cal      | U4      |      61 |        61 |               61 |     1     |      1     |
| cal      | U6      |      10 |        10 |               10 |     1     |      1     |
| aged     | F1a     |      37 |        37 |               37 |     1     |      1     |
| aged     | F1b     |      37 |        37 |               37 |     1     |      1     |
| aged     | F2a     |      37 |        37 |               37 |     1     |      1     |
| aged     | F2b     |      37 |        37 |               37 |     1     |      1     |
| aged     | F3      |      37 |        37 |               37 |     1     |      1     |
| aged     | U1      |      37 |        36 |               36 |     0.973 |      0.973 |
| aged     | U2      |      37 |         0 |                0 |     0     |      0     |
| aged     | U3      |      37 |        20 |               20 |     0.541 |      0.541 |
| aged     | U4      |      37 |        37 |               37 |     1     |      1     |
| aged     | U6      |      37 |        37 |               37 |     1     |      1     |

Columns AUT_any and AUT_conc identical: True

New obligations (obligation, step) behind the U3 detections, counted over runs:

- cal: []
- aged: [(('levelConfirmed', 3), 20), (('noExtraStep', 4), 20), (('startInBand', 3), 18), (('levelDeclared', 3), 15), (('noExtraStep', 5), 3), (('startInconclusive', 3), 2)]
