# Fault study on the HUST batch (Ma et al. 2022) (experiments/attia_monitor.py)

data: data/processed_hust; cycles (50, 300, 'life80') (when the cell lives that long); switch points per cell from S1..S3 (default [20.0, 40.0, 60.0]) %; flags (non-default env): {'END_FAST': '78', 'FAULT_TAIL': '1', 'VMAX_CV': '3.596'}

Faults (fault_injection.inject_n): F1a/F1b@k level of fast step k x0.92 / x1.08; F2a/F2b@k switch k (step k -> k+1) 5 % early / late; F3@k fast step k skipped (step k-1 level held). Equal adjacent levels are merged first, so a step index refers to the merged plan; a fault with no plateau samples is not applicable.
PROTO is credited with new (obligation, step) pairs only; QSTATIC and STATIC only when the unedited charge raises no alarm of the same checker.

## Unedited charges (share with an alarm; vlim = voltage-limited fast step)

| at     |   charges |   PROTO |   QSTATIC |   STATIC |   vlim |
|:-------|----------:|--------:|----------:|---------:|-------:|
| 50     |         3 |       0 |  0        |        0 |      0 |
| 300    |         3 |       0 |  0        |        0 |      0 |
| life80 |         3 |       1 |  0.666667 |        0 |      1 |

## Detection (share of applicable runs)

|                     |   n |   PROTO |   PROTO_expected |   PROTO_conclusive |   PROTO_delay_med_s |   PROTO_delay_max_s |   QSTATIC |   QSTATIC_delay_med_s |   STATIC |
|:--------------------|----:|--------:|-----------------:|-------------------:|--------------------:|--------------------:|----------:|----------------------:|---------:|
| (50, 'F1a@1')       |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        1 |
| (50, 'F1b@1')       |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        1 |
| (50, 'F2a@1')       |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        0 |
| (50, 'F2b@1')       |   3 |       1 |                1 |                  1 |                   0 |                   0 |  1        |                     9 |        0 |
| (300, 'F1a@1')      |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        1 |
| (300, 'F1b@1')      |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        1 |
| (300, 'F2a@1')      |   3 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    15 |        0 |
| (300, 'F2b@1')      |   3 |       1 |                1 |                  1 |                   0 |                   0 |  1        |                     9 |        0 |
| ('life80', 'F1a@1') |   3 |       1 |                1 |                  1 |                  10 |                  10 |  0.333333 |                    15 |        1 |
| ('life80', 'F1b@1') |   3 |       1 |                1 |                  1 |                  10 |                  10 |  0.333333 |                    15 |        1 |
| ('life80', 'F2a@1') |   1 |       1 |                1 |                  1 |                  10 |                  10 |  1        |                    53 |        0 |
| ('life80', 'F2b@1') |   3 |       1 |                0 |                  1 |                  10 |                  10 |  0.333333 |                    20 |        0 |

New obligations by fault (all cycles): {"F1a@1": [["levelConfirmed", 9], ["levelDeclared", 9], ["startInBand", 7]], "F1b@1": [["levelConfirmed", 9], ["levelDeclared", 9], ["startInBand", 7], ["switchDeadline", 7]], "F2a@1": [["startInBand", 7]], "F2b@1": [["startInBand", 6], ["switchDeadline", 6], ["noExtraStep", 3]]}

## Runs without a new PROTO finding

(none)

Not applicable (no plateau samples for the edit): {('life80', 'F2a@1'): 2}

