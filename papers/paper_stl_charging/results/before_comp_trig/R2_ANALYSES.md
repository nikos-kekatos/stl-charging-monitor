# Review r2 analyses (experiments/r2_analyses.py, 2026-11-15)

## A. S3 matched subset (band vs two-valued on the same edited charges, noise0)

| family      | truth   |   runs |   band_conclusive |   band_correct |   tv_correct_on_band_conclusive |   band_inconclusive |   tv_correct_on_band_inconclusive |   tv_conclusive_all |   tv_correct_all |
|:------------|:--------|-------:|------------------:|---------------:|--------------------------------:|--------------------:|----------------------------------:|--------------------:|-----------------:|
| late        | in      |    251 |                55 |             55 |                              55 |                 196 |                               144 |                 251 |              199 |
| late        | out     |    502 |                34 |             30 |                              30 |                 468 |                               441 |                 502 |              471 |
| level_early | in      |   1251 |               267 |            263 |                             263 |                 984 |                               983 |                1251 |             1246 |
| level_early | out     |    996 |               583 |            554 |                             554 |                 413 |                               203 |                 996 |              757 |

## B. S5 on limited charges

{
 "n": 87639,
 "n_limited": 31930,
 "base_rate_limited": 0.3643355127283515,
 "limited_uncalibrated_miss": {
  "REACH": [
   369,
   31930,
   1.2
  ],
  "PERSIST": [
   5268,
   31930,
   16.5
  ],
  "POINT": [
   27894,
   31930,
   87.4
  ]
 },
 "flag_reach": {
  "flags": 67455,
  "tp": 31930,
  "precision_pct": 47.3,
  "always_flag_precision_pct": 36.4,
  "flag_share_pct": 77.0
 },
 "auroc_limited": {
  "reach_78_minus_qlo": 0.814,
  "persist_78_minus_q": 0.979,
  "point_78_minus_q": 0.63
 }
}

Split calibration (five splits, same seed as s5_calibrate.py), miscoverage on the limited test charges:

| method   | calset   | band     |        k |   miss |     n |   mis_pct |
|:---------|:---------|:---------|---------:|-------:|------:|----------:|
| PERSIST  | pooled   | 1001-end |  0       |    254 |  4410 |       5.8 |
| PERSIST  | pooled   | 101-200  |  0       |   1258 |  5398 |      23.3 |
| PERSIST  | pooled   | 201-400  |  0       |   4157 | 21087 |      19.7 |
| PERSIST  | pooled   | 26-100   |  0       |    592 |  2789 |      21.2 |
| PERSIST  | pooled   | 401-700  |  0       |   5344 | 27534 |      19.4 |
| PERSIST  | pooled   | 701-1000 |  0       |   1371 | 19067 |       7.2 |
| PERSIST  | pooled   | all      |  0       |  12976 | 80285 |      16.2 |
| PERSIST  | young    | 1001-end |  0       |    219 |  5472 |       4   |
| PERSIST  | young    | 101-200  |  0       |   1111 |  4536 |      24.5 |
| PERSIST  | young    | 201-400  |  0       |   3891 | 20201 |      19.3 |
| PERSIST  | young    | 26-100   |  0       |    623 |  2274 |      27.4 |
| PERSIST  | young    | 401-700  |  0       |   4900 | 25934 |      18.9 |
| PERSIST  | young    | 701-1000 |  0       |   1578 | 19638 |       8   |
| PERSIST  | young    | all      |  0       |  12322 | 78055 |      15.8 |
| POINT    | pooled   | 1001-end | 14.8927  |    683 |  5416 |      12.6 |
| POINT    | pooled   | 101-200  | 14.8927  |    809 |  4984 |      16.2 |
| POINT    | pooled   | 201-400  | 14.8927  |   4269 | 20359 |      21   |
| POINT    | pooled   | 26-100   | 14.8927  |    338 |  2413 |      14   |
| POINT    | pooled   | 401-700  | 14.8927  |   9602 | 26121 |      36.8 |
| POINT    | pooled   | 701-1000 | 14.8927  |   3684 | 19905 |      18.5 |
| POINT    | pooled   | all      | 14.8927  |  19385 | 79198 |      24.5 |
| POINT    | young    | 1001-end |  1.59785 |   3042 |  4316 |      70.5 |
| POINT    | young    | 101-200  |  1.59785 |   3594 |  4692 |      76.6 |
| POINT    | young    | 201-400  |  1.59785 |  15137 | 19958 |      75.8 |
| POINT    | young    | 26-100   |  1.59785 |   2203 |  2501 |      88.1 |
| POINT    | young    | 401-700  |  1.59785 |  18798 | 26795 |      70.2 |
| POINT    | young    | 701-1000 |  1.59785 |  13609 | 18377 |      74.1 |
| POINT    | young    | all      |  1.59785 |  56383 | 76639 |      73.6 |
| REACH    | pooled   | 1001-end |  0       |      0 |  5258 |       0   |
| REACH    | pooled   | 101-200  |  0       |     65 |  4637 |       1.4 |
| REACH    | pooled   | 201-400  |  0       |    293 | 20694 |       1.4 |
| REACH    | pooled   | 26-100   |  0       |      0 |  2399 |       0   |
| REACH    | pooled   | 401-700  |  0       |    583 | 27176 |       2.1 |
| REACH    | pooled   | 701-1000 |  0       |    182 | 19245 |       0.9 |
| REACH    | pooled   | all      |  0       |   1123 | 79409 |       1.4 |
| REACH    | young    | 1001-end |  0       |      0 |  3957 |       0   |
| REACH    | young    | 101-200  |  0       |     39 |  5452 |       0.7 |
| REACH    | young    | 201-400  |  0       |    211 | 21418 |       1   |
| REACH    | young    | 26-100   |  0       |      0 |  2824 |       0   |
| REACH    | young    | 401-700  |  0       |    458 | 28229 |       1.6 |
| REACH    | young    | 701-1000 |  0       |    185 | 19200 |       1   |
| REACH    | young    | all      |  0       |    893 | 81080 |       1.1 |

## C. S2a BMS baseline (uniform crediting) and STL inconclusive on unedited charges

| fault   |   cycle |   BMS_n |   BMS_k |   BMS |
|:--------|--------:|--------:|--------:|------:|
| F1a     |      50 |     104 |       0 | 0     |
| F1a     |     300 |     104 |       0 | 0     |
| F1a     |     600 |      66 |       0 | 0     |
| F1b     |      50 |     104 |      85 | 0.817 |
| F1b     |     300 |     104 |      85 | 0.817 |
| F1b     |     600 |      66 |      64 | 0.97  |
| F2a     |      50 |     104 |       0 | 0     |
| F2a     |     300 |     102 |       0 | 0     |
| F2a     |     600 |      55 |       0 | 0     |
| F2b     |      50 |     104 |       0 | 0     |
| F2b     |     300 |     104 |       0 | 0     |
| F2b     |     600 |      65 |       0 | 0     |
| F3      |      50 |     104 |       0 | 0     |
| F3      |     300 |     104 |       0 | 0     |
| F3      |     600 |      65 |       0 | 0     |
| F4      |      50 |     104 |       0 | 0     |
| F4      |     300 |     104 |       0 | 0     |
| F4      |     600 |      66 |       0 | 0     |
| F5      |      50 |     104 |       0 | 0     |
| F5      |     300 |     104 |       0 | 0     |
| F5      |     600 |      65 |       0 | 0     |
| F6      |      50 |     104 |       0 | 0     |
| F6      |     300 |     104 |       0 | 0     |
| F6      |     600 |      66 |       0 | 0     |
| F8      |      50 |     104 |       0 | 0     |
| F8      |     300 |     104 |       0 | 0     |
| F8      |     600 |      66 |       0 | 0     |
| F9      |      50 |     104 |     104 | 1     |
| F9      |     300 |     104 |     104 | 1     |
| F9      |     600 |      66 |      66 | 1     |

|   cycle |   cells |   stl_inc |   stl_inc_k |   bms_alarm |
|--------:|--------:|----------:|------------:|------------:|
|      50 |     105 |     0.01  |           1 |        0.01 |
|     300 |     104 |     0.125 |          13 |        0    |
|     600 |      66 |     0.152 |          10 |        0    |

## D. S2b aged U4: A1 (permissive) at the rest onset, and the verdict without advance (hold)

| stl   | A1_at_rest   | hold_verdict   |   n |
|:------|:-------------|:---------------|----:|
| inc   | True         | viol           |   6 |
| sat   | True         | viol           |   7 |
| vac   | True         | viol           |   6 |
| viol  | False        | viol           |  41 |
| viol  | True         | viol           |   1 |

