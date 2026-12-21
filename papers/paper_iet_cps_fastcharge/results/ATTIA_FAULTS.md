# Fault study on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: data/processed_attia; cycles (50, 300) (when the cell lives that long); switch points per cell from S1..S3 (default [20.0, 40.0, 60.0]) %; flags (non-default env): paper configuration

Faults (fault_injection.inject_n): F1a/F1b@k level of fast step k x0.92 / x1.08; F2a/F2b@k switch k (step k -> k+1) 5 % early / late; F3@k fast step k skipped (step k-1 level held). Equal adjacent levels are merged first, so a step index refers to the merged plan; a fault with no plateau samples is not applicable.
PROTO is credited with new (obligation, step) pairs only; QSTATIC and STATIC only when the unedited charge raises no alarm of the same checker.

## Unedited charges (share with an alarm; vlim = voltage-limited fast step)

|   cycle |   charges |   PROTO |   QSTATIC |   STATIC |      vlim |
|--------:|----------:|--------:|----------:|---------:|----------:|
|      50 |        45 |       0 |         0 |        0 | 0         |
|     300 |        45 |       0 |         0 |        0 | 0.0888889 |

## Detection (share of applicable runs)

|                |   n |   PROTO |   PROTO_expected |   PROTO_conclusive |   PROTO_delay_med_s |   PROTO_delay_max_s |   QSTATIC |   QSTATIC_delay_med_s |   STATIC |
|:---------------|----:|--------:|-----------------:|-------------------:|--------------------:|--------------------:|----------:|----------------------:|---------:|
| (50, 'F1a@1')  |  45 |   1     |         1        |           1        |               8.16  |               8.487 |     1     |                 3.768 |    0.778 |
| (50, 'F1a@2')  |  45 |   1     |         1        |           1        |              10.023 |              35.096 |     1     |                15.026 |    0.556 |
| (50, 'F1b@1')  |  45 |   1     |         1        |           1        |               8.16  |               8.487 |     1     |                 3.768 |    0.889 |
| (50, 'F1b@2')  |  45 |   1     |         1        |           1        |              10.03  |              30.11  |     1     |                15.042 |    0.778 |
| (50, 'F2a@1')  |  45 |   1     |         1        |           1        |              10.023 |              10.05  |     1     |                15.036 |    0     |
| (50, 'F2a@2')  |  45 |   1     |         1        |           1        |              10.027 |              10.045 |     1     |                15.039 |    0     |
| (50, 'F2b@1')  |  45 |   1     |         1        |           1        |              25.09  |              55.181 |     1     |                20.037 |    0     |
| (50, 'F2b@2')  |  45 |   1     |         1        |           1        |              30.048 |              40.129 |     1     |                20.047 |    0     |
| (50, 'F3@2')   |  45 |   1     |         1        |           1        |              25.09  |              60.196 |     1     |                20.037 |    0     |
| (50, 'F3@3')   |  45 |   1     |         1        |           1        |              30.048 |              40.129 |     1     |                20.047 |    0     |
| (300, 'F1a@1') |  45 |   1     |         1        |           1        |               8.259 |               8.581 |     1     |                 3.675 |    0.778 |
| (300, 'F1a@2') |  45 |   1     |         1        |           1        |              10.019 |              35.138 |     1     |                15.025 |    0.556 |
| (300, 'F1b@1') |  45 |   1     |         1        |           1        |               8.259 |               8.581 |     1     |                 3.675 |    0.889 |
| (300, 'F1b@2') |  45 |   1     |         1        |           1        |              10.03  |              30.09  |     1     |                15.043 |    0.778 |
| (300, 'F2a@1') |  45 |   1     |         1        |           1        |              10.028 |              10.052 |     1     |                15.044 |    0     |
| (300, 'F2a@2') |  45 |   0.978 |         0.977778 |           0.977778 |              10.025 |              10.048 |     0.978 |                15.035 |    0     |
| (300, 'F2b@1') |  45 |   1     |         1        |           1        |              25.085 |              55.173 |     1     |                20.039 |    0     |
| (300, 'F2b@2') |  45 |   1     |         1        |           1        |              30.049 |              40.125 |     1     |                20.058 |    0     |
| (300, 'F3@2')  |  45 |   1     |         1        |           1        |              25.085 |              59.558 |     1     |                20.039 |    0     |
| (300, 'F3@3')  |  45 |   1     |         1        |           1        |              30.049 |              40.125 |     1     |                20.058 |    0     |

New obligations by fault (all cycles): {"F1a@1": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInBand", 20], ["switchDeadline", 20], ["tailBeforeCv", 20]], "F1a@2": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInBand", 50], ["switchDeadline", 40], ["tailBeforeCv", 40]], "F1b@1": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInconclusive", 57], ["startInBand", 20], ["switchDeadline", 20], ["tailBeforeCv", 10]], "F1b@2": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInBand", 50], ["switchDeadline", 50], ["startInconclusive", 29], ["tailBeforeCv", 20]], "F2a@1": [["startInBand", 90], ["switchDeadline", 10], ["startInconclusive", 2]], "F2a@2": [["startInBand", 89]], "F2b@1": [["startInBand", 90], ["switchDeadline", 90], ["startInconclusive", 16]], "F2b@2": [["startInBand", 90], ["switchDeadline", 90]], "F3@2": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInBand", 90], ["switchDeadline", 90], ["tailBeforeCv", 90]], "F3@3": [["levelConfirmed", 90], ["levelDeclared", 90], ["startInBand", 90], ["switchDeadline", 90], ["tailBeforeCv", 90]]}

## Runs without a new PROTO finding

|   cell | policy       |   cycle | fault   | base_vlim   | QSTATIC   |
|-------:|:-------------|--------:|:--------|:------------|:----------|
|      9 | 8-7-5.2-2.68 |     300 | F2a@2   | True        | False     |

