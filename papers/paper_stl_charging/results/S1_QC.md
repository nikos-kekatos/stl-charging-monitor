# S1 under the cycler's charge counter (main dataset, variant adv)

Charges: 96984 of 124 cells. Same raw samples; throughput integrated from the current (int) or from the cycler counter Qc (qc).

## Verdict shares (%) by cycle range, all 124 cells

| cycles   |     n |   int violated |   int inconclusive |   qc violated |   qc inconclusive |
|:---------|------:|---------------:|-------------------:|--------------:|------------------:|
| 1-25     |  3100 |           3.23 |               0.77 |          3.23 |              0.77 |
| 26-100   |  9300 |           3.23 |               1.48 |          3.23 |              1.47 |
| 101-200  | 12369 |           3.31 |              10.66 |          3.28 |             10.64 |
| 201-400  | 24485 |           3.56 |              17.26 |          3.56 |             17.24 |
| 401-700  | 27846 |           6.56 |              17.35 |          6.53 |             17.29 |
| 701-1000 | 13834 |           9.09 |              10.13 |          9.05 |              9.61 |
| 1001-end |  6050 |          38.94 |               4.45 |         38.94 |              4.02 |

- after cycle 100, int: 6720 violated of 84584 (7.94 %)
- after cycle 100, qc: 6702 violated of 84584 (7.92 %)

## Verdict shares (%) by cycle range, without the four 4.36C cells

| cycles   |     n |   int violated |   int inconclusive |   qc violated |   qc inconclusive |
|:---------|------:|---------------:|-------------------:|--------------:|------------------:|
| 1-25     |  3000 |           0    |               0.8  |          0    |              0.8  |
| 26-100   |  9000 |           0    |               1.53 |          0    |              1.52 |
| 101-200  | 11969 |           0.08 |              11.01 |          0.05 |             11    |
| 201-400  | 23685 |           0.3  |              17.84 |          0.3  |             17.83 |
| 401-700  | 26646 |           2.35 |              18.13 |          2.32 |             18.07 |
| 701-1000 | 12634 |           0.45 |              11.1  |          0.41 |             10.53 |
| 1001-end |  3705 |           0.3  |               7.26 |          0.3  |              6.56 |

- after cycle 100, int: 775 violated of 78639 (0.99 %)
- after cycle 100, qc: 757 violated of 78639 (0.96 %)

## adv verdict after cycle 100: integrated current (rows) vs counter (columns), all cells

| int_verdict   |   inc |   inc_gap |   sat |   vac |   viol |   All |
|:--------------|------:|----------:|------:|------:|-------:|------:|
| inc           |  9532 |         0 |   111 |    13 |      0 |  9656 |
| inc_gap       |     0 |      2391 |     0 |     0 |      0 |  2391 |
| sat           |     2 |         0 | 64892 |     0 |      1 | 64895 |
| vac           |     0 |         0 |     0 |   922 |      0 |   922 |
| viol          |     0 |         0 |    19 |     0 |   6701 |  6720 |
| All           |  9534 |      2391 | 65022 |   935 |   6702 | 84584 |

## first failing clause of the violations after cycle 100

|      |   int |   qc |
|:-----|------:|-----:|
| lev  |  6307 | 6289 |
| volt |   413 |  413 |
