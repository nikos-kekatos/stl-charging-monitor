# Fault study on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: <tmp>/attia_synth; cycles (50, 300) (when the cell lives that long); switch points per cell from S1..S3 (default [20.0, 40.0, 60.0]) %; flags (non-default env): {'Q_SRC': 'qc'}

Faults (fault_injection.inject_n): F1a/F1b@k level of fast step k x0.92 / x1.08; F2a/F2b@k switch k (step k -> k+1) 5 % early / late; F3@k fast step k skipped (step k-1 level held). Equal adjacent levels are merged first, so a step index refers to the merged plan; a fault with no plateau samples is not applicable.
PROTO is credited with new (obligation, step) pairs only; QSTATIC and STATIC only when the unedited charge raises no alarm of the same checker.

## Unedited charges (share with an alarm; vlim = voltage-limited fast step)

|   at |   charges |   PROTO |   QSTATIC |   STATIC |   vlim |
|-----:|----------:|--------:|----------:|---------:|-------:|
|   50 |         4 |       0 |         0 |        0 |      0 |
|  300 |         4 |       0 |         0 |        0 |      1 |

## Detection (share of applicable runs)

|                |   n |   PROTO |   PROTO_expected |   PROTO_conclusive |   PROTO_delay_med_s |   PROTO_delay_max_s |   QSTATIC |   QSTATIC_delay_med_s |   STATIC |
|:---------------|----:|--------:|-----------------:|-------------------:|--------------------:|--------------------:|----------:|----------------------:|---------:|
| (50, 'F1a@1')  |   4 |       1 |                1 |                  1 |               9.93  |               9.93  |         1 |                14.92  |     0.75 |
| (50, 'F1a@2')  |   4 |       1 |                1 |                  1 |              10.004 |              16.04  |         1 |                14.994 |     0.5  |
| (50, 'F1b@1')  |   4 |       1 |                1 |                  1 |               9.93  |               9.93  |         1 |                14.92  |     1    |
| (50, 'F1b@2')  |   4 |       1 |                1 |                  1 |              10.481 |              24.971 |         1 |                15     |     0.75 |
| (50, 'F2a@1')  |   4 |       1 |                1 |                  1 |               9.989 |              10.04  |         1 |                14.959 |     0    |
| (50, 'F2a@2')  |   3 |       1 |                1 |                  1 |               9.946 |              10.047 |         1 |                14.933 |     0    |
| (50, 'F2b@1')  |   4 |       1 |                1 |                  1 |              27.478 |              54.835 |         1 |                20.514 |     0    |
| (50, 'F2b@2')  |   3 |       1 |                1 |                  1 |              29.935 |              34.813 |         1 |                19.964 |     0    |
| (50, 'F3@2')   |   4 |       1 |                1 |                  1 |              27.478 |              54.835 |         1 |                20.514 |     0    |
| (50, 'F3@3')   |   3 |       1 |                1 |                  1 |              29.935 |              34.813 |         1 |                19.964 |     0    |
| (300, 'F1a@1') |   4 |       1 |                1 |                  1 |              10.023 |              10.023 |         1 |                15.025 |     0.75 |
| (300, 'F1a@2') |   4 |       1 |                1 |                  1 |               9.997 |              15.988 |         1 |                14.944 |     0.5  |
| (300, 'F1b@1') |   4 |       1 |                1 |                  1 |              10.023 |              10.023 |         1 |                15.025 |     1    |
| (300, 'F1b@2') |   4 |       1 |                1 |                  1 |              10.48  |              24.859 |         1 |                15.021 |     0.75 |
| (300, 'F2a@1') |   4 |       1 |                1 |                  1 |               9.982 |              10.033 |         1 |                14.983 |     0    |
| (300, 'F2a@2') |   3 |       1 |                1 |                  1 |               9.965 |              10.028 |         1 |                14.998 |     0    |
| (300, 'F2b@1') |   4 |       1 |                1 |                  1 |              27.461 |              54.959 |         1 |                20.526 |     0    |
| (300, 'F2b@2') |   3 |       1 |                1 |                  1 |              30.084 |              35.049 |         1 |                20.053 |     0    |
| (300, 'F3@2')  |   4 |       1 |                1 |                  1 |              27.461 |              54.959 |         1 |                20.526 |     0    |
| (300, 'F3@3')  |   3 |       1 |                1 |                  1 |              30.084 |              35.049 |         1 |                20.053 |     0    |

New obligations by fault (all cycles): {"F1a@1": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 6], ["switchDeadline", 2], ["tailBeforeCv", 2], ["startInconclusive", 2]], "F1a@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 4], ["switchDeadline", 4], ["tailBeforeCv", 4], ["startInconclusive", 3]], "F1b@1": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 6], ["startInconclusive", 4], ["switchDeadline", 2]], "F1b@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 3], ["startInconclusive", 2], ["switchDeadline", 2], ["tailBeforeCv", 2]], "F2a@1": [["startInBand", 8], ["switchDeadline", 1]], "F2a@2": [["startInBand", 6]], "F2b@1": [["startInBand", 8], ["switchDeadline", 8], ["startInconclusive", 2]], "F2b@2": [["startInBand", 6], ["switchDeadline", 6]], "F3@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 8], ["switchDeadline", 8], ["tailBeforeCv", 8]], "F3@3": [["startInBand", 6], ["switchDeadline", 6], ["levelConfirmed", 4], ["levelDeclared", 4], ["tailBeforeCv", 4]]}

## Runs without a new PROTO finding

(none)

Not applicable (no plateau samples for the edit): {(50, 'F2a@2'): 1, (50, 'F2b@2'): 1, (50, 'F3@3'): 1, (300, 'F2a@2'): 1, (300, 'F2b@2'): 1, (300, 'F3@3'): 1}

