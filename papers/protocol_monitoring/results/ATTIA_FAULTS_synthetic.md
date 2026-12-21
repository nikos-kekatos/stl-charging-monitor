# Fault study on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: <tmp>/attia_synth; cycles (50, 300) (when the cell lives that long); switch points per cell from S1..S3 (default [20.0, 40.0, 60.0]) %; flags (non-default env): {'Q_SRC': 'int'}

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
| (50, 'F1a@1')  |   4 |       1 |                1 |                  1 |              14.935 |              14.935 |         1 |                14.935 |     0.75 |
| (50, 'F1a@2')  |   4 |       1 |                1 |                  1 |              15.04  |              16.04  |         1 |                15.013 |     0.5  |
| (50, 'F1b@1')  |   4 |       1 |                1 |                  1 |              14.935 |              14.935 |         1 |                14.935 |     1    |
| (50, 'F1b@2')  |   4 |       1 |                1 |                  1 |              13.014 |              30.007 |         1 |                15.013 |     0.75 |
| (50, 'F2a@1')  |   4 |       1 |                1 |                  1 |               9.992 |              10.046 |         1 |                14.987 |     0    |
| (50, 'F2a@2')  |   3 |       1 |                1 |                  1 |               9.925 |              10.047 |         1 |                14.923 |     0    |
| (50, 'F2b@1')  |   4 |       1 |                1 |                  1 |              32.514 |              49.874 |         1 |                20.006 |     0    |
| (50, 'F2b@2')  |   3 |       1 |                1 |                  1 |              34.946 |              44.849 |         1 |                20.015 |     0    |
| (50, 'F3@2')   |   4 |       1 |                1 |                  1 |              32.514 |              54.835 |         1 |                20.006 |     0    |
| (50, 'F3@3')   |   3 |       1 |                1 |                  1 |              34.946 |              44.849 |         1 |                20.015 |     0    |
| (300, 'F1a@1') |   4 |       1 |                1 |                  1 |              15.011 |              15.011 |         1 |                15.011 |     0.75 |
| (300, 'F1a@2') |   4 |       1 |                1 |                  1 |              12.993 |              15.988 |         1 |                13.004 |     0.5  |
| (300, 'F1b@1') |   4 |       1 |                1 |                  1 |              15.011 |              15.011 |         1 |                15.011 |     1    |
| (300, 'F1b@2') |   4 |       1 |                1 |                  1 |              10.539 |              30.845 |         1 |                15.024 |     0.75 |
| (300, 'F2a@1') |   4 |       1 |                1 |                  1 |               9.967 |              10.088 |         1 |                14.985 |     0    |
| (300, 'F2a@2') |   3 |       1 |                1 |                  1 |               9.972 |              10.028 |         1 |                14.979 |     0    |
| (300, 'F2b@1') |   4 |       1 |                1 |                  1 |              32.967 |              49.929 |         1 |                20.02  |     0    |
| (300, 'F2b@2') |   3 |       1 |                1 |                  1 |              35.114 |              45.019 |         1 |                20.031 |     0    |
| (300, 'F3@2')  |   4 |       1 |                1 |                  1 |              32.967 |              54.959 |         1 |                20.02  |     0    |
| (300, 'F3@3')  |   3 |       1 |                1 |                  1 |              35.114 |              45.019 |         1 |                20.031 |     0    |

New obligations by fault (all cycles): {"F1a@1": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 5], ["switchDeadline", 2], ["tailBeforeCv", 2], ["startInconclusive", 2]], "F1a@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 4], ["switchDeadline", 4], ["tailBeforeCv", 4], ["startInconclusive", 2]], "F1b@1": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInconclusive", 5], ["startInBand", 4], ["switchDeadline", 2]], "F1b@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 3], ["startInconclusive", 2], ["switchDeadline", 2], ["tailBeforeCv", 2]], "F2a@1": [["startInBand", 8], ["switchDeadline", 1]], "F2a@2": [["startInBand", 6]], "F2b@1": [["startInBand", 8], ["switchDeadline", 8], ["startInconclusive", 2]], "F2b@2": [["startInBand", 6], ["switchDeadline", 6]], "F3@2": [["levelConfirmed", 8], ["levelDeclared", 8], ["startInBand", 8], ["switchDeadline", 8], ["tailBeforeCv", 8]], "F3@3": [["startInBand", 6], ["switchDeadline", 6], ["levelConfirmed", 4], ["levelDeclared", 4], ["tailBeforeCv", 4]]}

## Runs without a new PROTO finding

(none)

Not applicable (no plateau samples for the edit): {(50, 'F2a@2'): 1, (50, 'F2b@2'): 1, (50, 'F3@3'): 1, (300, 'F2a@2'): 1, (300, 'F2b@2'): 1, (300, 'F3@3'): 1}

