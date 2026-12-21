# E2b: own-history detectors, threshold held out (cycles 40-49), false alarms as the cell ages
experiments/phys/e2b_ml_heldout.py; train cycles 2-39; threshold = 98th percentile of the pooled
normalised scores on cycles 40-49 (2 % false alarms on calibration)

## CELL

False alarms on unedited charges:

|         |   IFOREST |   LOF |   AUTOENC |    n |
|:--------|----------:|------:|----------:|-----:|
| 50-60   |     0.068 | 0.057 |     0.068 | 1155 |
| 90-100  |     0.248 | 0.166 |     0.158 | 1155 |
| 190-200 |     0.368 | 0.531 |     0.407 | 1144 |

Detection (cycle 50 faults):

|     |   IFOREST |   LOF |   AUTOENC |   n |
|:----|----------:|------:|----------:|----:|
| F1a |     0.8   | 1     |     1     | 105 |
| F1b |     0.39  | 1     |     1     | 105 |
| F2a |     0.133 | 1     |     1     | 105 |
| F2b |     0.076 | 0.981 |     1     | 105 |
| F3  |     0.347 | 0.979 |     0.979 |  95 |
| F4  |     0.847 | 1     |     1     |  98 |
| F5  |     0.038 | 0.962 |     0.962 | 105 |
| F6  |     0.4   | 1     |     1     | 105 |
| F7  |     0.086 | 0.905 |     0.867 | 105 |
| F8  |     0.619 | 1     |     1     | 105 |
| F9  |     0.038 | 0.038 |     0.048 | 105 |

## POLICY

False alarms on unedited charges:

|         |   IFOREST |   LOF |   AUTOENC |    n |
|:--------|----------:|------:|----------:|-----:|
| 50-60   |     0.074 | 0.07  |     0.066 | 1155 |
| 90-100  |     0.261 | 0.174 |     0.154 | 1155 |
| 190-200 |     0.416 | 0.417 |     0.351 | 1144 |

Detection (cycle 50 faults):

|     |   IFOREST |   LOF |   AUTOENC |   n |
|:----|----------:|------:|----------:|----:|
| F1a |     0.838 | 1     |     1     | 105 |
| F1b |     0.657 | 1     |     1     | 105 |
| F2a |     0.152 | 1     |     1     | 105 |
| F2b |     0.124 | 0.981 |     1     | 105 |
| F3  |     0.537 | 0.979 |     0.979 |  95 |
| F4  |     0.959 | 1     |     1     |  98 |
| F5  |     0.048 | 0.886 |     0.886 | 105 |
| F6  |     0.486 | 1     |     1     | 105 |
| F7  |     0.105 | 0.61  |     0.571 | 105 |
| F8  |     0.924 | 1     |     1     | 105 |
| F9  |     0.038 | 0.057 |     0.086 | 105 |

