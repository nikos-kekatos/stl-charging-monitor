# Fault study on the HUST batch (Ma et al. 2022) (experiments/attia_monitor.py)

data: data/processed_hust; cycles (50, 300, 'life80') (when the cell lives that long); switch points per cell from S1..S3 (default [20.0, 40.0, 60.0]) %; flags (non-default env): {'END_FAST': '78', 'FAULT_TAIL': '1', 'VMAX_CV': '3.596', 'Q_SRC': 'qc'}

Faults (fault_injection.inject_n): F1a/F1b@k level of fast step k x0.92 / x1.08; F2a/F2b@k switch k (step k -> k+1) 5 % early / late; F3@k fast step k skipped (step k-1 level held). Equal adjacent levels are merged first, so a step index refers to the merged plan; a fault with no plateau samples is not applicable.
PROTO is credited with new (obligation, step) pairs only; QSTATIC and STATIC only when the unedited charge raises no alarm of the same checker.

## Unedited charges (share with an alarm; vlim = voltage-limited fast step)

| at     |   charges |    PROTO |   QSTATIC |   STATIC |     vlim |
|:-------|----------:|---------:|----------:|---------:|---------:|
| 50     |        77 | 0        |  0        |        0 | 0        |
| 300    |        77 | 0        |  0        |        0 | 0        |
| life80 |        77 | 0.805195 |  0.779221 |        0 | 0.948052 |

## Detection (share of applicable runs)

|                     |   n |   PROTO |   PROTO_expected |   PROTO_conclusive |   PROTO_delay_med_s |   PROTO_delay_max_s |   QSTATIC |   QSTATIC_delay_med_s |   STATIC |
|:--------------------|----:|--------:|-----------------:|-------------------:|--------------------:|--------------------:|----------:|----------------------:|---------:|
| (50, 'F1a@1')       |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        1 |
| (50, 'F1b@1')       |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        1 |
| (50, 'F2a@1')       |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        0 |
| (50, 'F2b@1')       |  77 |   1     |         0.649351 |           1        |                  20 |                  20 |  1        |                    20 |        0 |
| (300, 'F1a@1')      |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        1 |
| (300, 'F1b@1')      |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        1 |
| (300, 'F2a@1')      |  77 |   1     |         1        |           1        |                  10 |                  10 |  1        |                    15 |        0 |
| (300, 'F2b@1')      |  77 |   1     |         0.727273 |           1        |                  20 |                  20 |  1        |                    20 |        0 |
| ('life80', 'F1a@1') |  77 |   1     |         1        |           1        |                  10 |                  10 |  0.220779 |                    15 |        1 |
| ('life80', 'F1b@1') |  77 |   1     |         1        |           1        |                  10 |                  10 |  0.220779 |                    15 |        1 |
| ('life80', 'F2a@1') |  37 |   0.432 |         0.432432 |           0.432432 |                  10 |                  10 |  0.459459 |                    15 |        0 |
| ('life80', 'F2b@1') |  77 |   1     |         0.038961 |           1        |                  10 |                  20 |  0.220779 |                    20 |        0 |

New obligations by fault (all cycles): {"F1a@1": [["levelConfirmed", 231], ["levelDeclared", 231], ["startInBand", 170]], "F1b@1": [["levelConfirmed", 231], ["levelDeclared", 231], ["switchDeadline", 176], ["startInBand", 170], ["startInconclusive", 1]], "F2a@1": [["startInBand", 170]], "F2b@1": [["noExtraStep", 122], ["startInBand", 109], ["switchDeadline", 109]]}

## Runs without a new PROTO finding

|   cell | policy     |   cycle | fault   | base_vlim   | QSTATIC   |
|-------:|:-----------|--------:|:--------|:------------|:----------|
|      3 | 5C(78%)-1C |    1200 | F2a@1   | True        | False     |
|      2 | 5C(78%)-1C |    1486 | F2a@1   | True        | False     |
|      8 | 5C(78%)-1C |    2121 | F2a@1   | True        | False     |
|     13 | 5C(78%)-1C |    1762 | F2a@1   | True        | False     |
|     18 | 5C(78%)-1C |    1413 | F2a@1   | True        | False     |
|     16 | 5C(78%)-1C |    1826 | F2a@1   | True        | True      |
|     20 | 5C(78%)-1C |    1993 | F2a@1   | True        | False     |
|     21 | 5C(78%)-1C |    1983 | F2a@1   | True        | False     |
|     24 | 5C(78%)-1C |    1426 | F2a@1   | True        | False     |
|     30 | 5C(78%)-1C |    1365 | F2a@1   | True        | False     |
|     32 | 5C(78%)-1C |    1541 | F2a@1   | True        | False     |
|     40 | 5C(78%)-1C |    1443 | F2a@1   | True        | False     |
|     45 | 5C(78%)-1C |    1352 | F2a@1   | True        | False     |
|     49 | 5C(78%)-1C |    1500 | F2a@1   | True        | False     |
|     55 | 5C(78%)-1C |    1832 | F2a@1   | True        | False     |
|     60 | 5C(78%)-1C |    1343 | F2a@1   | True        | False     |
|     62 | 5C(78%)-1C |    1714 | F2a@1   | True        | False     |
|     69 | 5C(78%)-1C |    1362 | F2a@1   | True        | False     |
|     68 | 5C(78%)-1C |    1846 | F2a@1   | True        | False     |
|     72 | 5C(78%)-1C |    1449 | F2a@1   | True        | False     |
|     75 | 5C(78%)-1C |    1426 | F2a@1   | True        | False     |

Not applicable (no plateau samples for the edit): {('life80', 'F2a@1'): 40}

