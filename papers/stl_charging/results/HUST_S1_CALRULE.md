# HUST: whole-life monitoring with the STL monitor (experiments/hust_stl.py)

Throughput source Q_SRC=int (integrated current); VL_S = 3.5976 V, VL_P = 3.59 V. Declaration 5C to 78 % of 1.1 Ah, then 1C CC-CV (one fast step). 146122 charges of 77 cells up to cycle_life. Constants frozen on the Severson development split, not re-fitted.

Totals: charges 146,122, cells 77, none_viol 40,048, none_inc 4,558, hold_viol 40,048, hold_inc 4,558, adv_viol 2, adv_inc 2,907

Percentages of charges by cycle band; limit_early_pct = share of charges whose 5C step ends at the voltage limit (V >= 3.5945 V at the last 5C sample) with Qc below 836 mAh.

| cycles    |   cells |   charges |   limit_early_pct |   none_viol |   none_inc |   none_vac |   none_sat |   hold_viol |   hold_inc |   hold_vac |   hold_sat |   adv_viol |   adv_inc |   adv_vac |   adv_sat |
|:----------|--------:|----------:|------------------:|------------:|-----------:|-----------:|-----------:|------------:|-----------:|-----------:|-----------:|-----------:|----------:|----------:|----------:|
| 1-100     |      77 |      7700 |              0.03 |        0.05 |       3.42 |          0 |      96.53 |        0.05 |       3.42 |          0 |      96.53 |       0.03 |      3.42 |         0 |     96.56 |
| 101-500   |      77 |     30800 |              0    |        0    |       6.55 |          0 |      93.45 |        0    |       6.55 |          0 |      93.45 |       0    |      6.55 |         0 |     93.45 |
| 501-1000  |      77 |     38500 |              5.7  |        3.89 |       1.8  |          0 |      94.31 |        3.89 |       1.8  |          0 |      94.31 |       0    |      1.19 |         0 |     98.81 |
| 1001-1500 |      77 |     36633 |             40.67 |       34.29 |       2.66 |          0 |      63.06 |       34.29 |       2.66 |          0 |      63.06 |       0    |      0.21 |         0 |     99.79 |
| 1501-2000 |      62 |     23460 |             77.7  |       72.71 |       2.38 |          0 |      24.91 |       72.71 |       2.38 |          0 |      24.91 |       0    |      0.4  |         0 |     99.6  |
| 2001-end  |      29 |      9029 |             99.98 |       98.89 |       0.6  |          0 |       0.51 |       98.89 |       0.6  |          0 |       0.51 |       0    |      0    |         0 |    100    |

## Verdict (none) by step-down class (from the data)

| cls             |   inc |    sat |   viol |    All |
|:----------------|------:|-------:|-------:|-------:|
| early, no limit |     0 |      0 |      1 |      1 |
| limit early     |  1667 |   2636 |  40046 |  44349 |
| limit on time   |    17 |  12975 |      0 |  12992 |
| on time         |  2874 |  85905 |      1 |  88780 |
| All             |  4558 | 101516 |  40048 | 146122 |

## Verdict (hold) by step-down class (from the data)

| cls             |   inc |    sat |   viol |    All |
|:----------------|------:|-------:|-------:|-------:|
| early, no limit |     0 |      0 |      1 |      1 |
| limit early     |  1667 |   2636 |  40046 |  44349 |
| limit on time   |    17 |  12975 |      0 |  12992 |
| on time         |  2874 |  85905 |      1 |  88780 |
| All             |  4558 | 101516 |  40048 | 146122 |

## Verdict (adv) by step-down class (from the data)

| cls             |   inc |    sat |   viol |    All |
|:----------------|------:|-------:|-------:|-------:|
| early, no limit |     0 |      0 |      1 |      1 |
| limit early     |    16 |  44333 |      0 |  44349 |
| limit on time   |    17 |  12975 |      0 |  12992 |
| on time         |  2874 |  85905 |      1 |  88780 |
| All             |  2907 | 143213 |      2 | 146122 |

## Regions of the first adv violation

|              |   charges |
|:-------------|----------:|
| mon          |         1 |
| lev: 5C step |         1 |

## adv inconclusive charges (2,907): clauses inconclusive (strict reading fails)

|         |   charges |
|:--------|----------:|
| cl_lev  |      2907 |
| cl_up   |         0 |
| cl_mon  |         0 |
| cl_volt |         0 |
| cl_end  |         0 |

Median voltage per charge of the CV phase (raw samples with V >= 3.59 V and 0.05C < I < 0.9C), quantiles over charges: q1 3.5974, q5 3.598, q50 3.5993, q95 3.6002, q99 3.6002; VL_S = 3.5976 V.

Throughput at the last 5C sample, median by class (per cent of 1.1 Ah, Q_SRC=int):

| cls             |   count |   mean |    std |   min |   25% |   50% |   75% |   max |
|:----------------|--------:|-------:|-------:|------:|------:|------:|------:|------:|
| early, no limit |       1 |  37.35 | nan    | 37.35 | 37.35 | 37.35 | 37.35 | 37.35 |
| limit early     |   44349 |  68.93 |   4.63 |  2.36 | 65.54 | 69.43 | 72.88 | 75.98 |
| limit on time   |   12992 |  77.28 |   0.66 | 75.79 | 76.73 | 77.49 | 77.89 | 78.04 |
| on time         |   88780 |  77.9  |   0.03 | 77.59 | 77.88 | 77.89 | 77.9  | 78.14 |

## Mechanisms of the adv violations (viol_mech.describe, 78 % band)

| mech                                                   |   charges |
|:-------------------------------------------------------|----------:|
| voltage-limit related: current rise at the limit (mon) |         1 |
| level shortfall outside band                           |         1 |

| mech                                                   |       q |     I |     V |
|:-------------------------------------------------------|--------:|------:|------:|
| level shortfall outside band                           |  38.11  | 2.727 | 3.407 |
| voltage-limit related: current rise at the limit (mon) | 105.813 | 0.708 | 3.6   |

Per cell: 7-7 2

## adv verdict, hust_s1_cycles (rows) vs this run (columns)

| adv_verdict_other   |   inc |    sat |   viol |    All |
|:--------------------|------:|-------:|-------:|-------:|
| inc                 |  2907 |  78883 |      0 |  81790 |
| sat                 |     0 |  64330 |      0 |  64330 |
| viol                |     0 |      0 |      2 |      2 |
| All                 |  2907 | 143213 |      2 | 146122 |

## adv verdict, hust_s1_cycles_qc (rows) vs this run (columns)

| adv_verdict_other   |   inc |    sat |   viol |    All |
|:--------------------|------:|-------:|-------:|-------:|
| inc                 |  2907 |  78883 |      0 |  81790 |
| sat                 |     0 |  64330 |      0 |  64330 |
| viol                |     0 |      0 |      2 |      2 |
| All                 |  2907 | 143213 |      2 | 146122 |

