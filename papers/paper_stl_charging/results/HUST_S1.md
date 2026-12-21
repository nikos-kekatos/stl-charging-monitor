# HUST: whole-life monitoring with the STL monitor (experiments/hust_stl.py)

Throughput source Q_SRC=int (integrated current); VL_S = 3.5995 V, VL_P = 3.59 V. Declaration 5C to 78 % of 1.1 Ah, then 1C CC-CV (one fast step). 146122 charges of 77 cells up to cycle_life. Constants frozen on the Severson development split, not re-fitted.

Totals: charges 146,122, cells 77, none_viol 40,048, none_inc 63,529, hold_viol 40,048, hold_inc 63,529, adv_viol 2, adv_inc 81,790

Percentages of charges by cycle band; limit_early_pct = share of charges whose 5C step ends at the voltage limit (V >= 3.5945 V at the last 5C sample) with Qc below 836 mAh.

| cycles    |   cells |   charges |   limit_early_pct |   none_viol |   none_inc |   none_vac |   none_sat |   hold_viol |   hold_inc |   hold_vac |   hold_sat |   adv_viol |   adv_inc |   adv_vac |   adv_sat |
|:----------|--------:|----------:|------------------:|------------:|-----------:|-----------:|-----------:|------------:|-----------:|-----------:|-----------:|-----------:|----------:|----------:|----------:|
| 1-100     |      77 |      7700 |              0.03 |        0.05 |      63.39 |          0 |      36.56 |        0.05 |      63.39 |          0 |      36.56 |       0.03 |     63.4  |         0 |     36.57 |
| 101-500   |      77 |     30800 |              0    |        0    |      66.78 |          0 |      33.22 |        0    |      66.78 |          0 |      33.22 |       0    |     66.78 |         0 |     33.22 |
| 501-1000  |      77 |     38500 |              5.7  |        3.89 |      53.88 |          0 |      42.23 |        3.89 |      53.88 |          0 |      42.23 |       0    |     56.68 |         0 |     43.32 |
| 1001-1500 |      77 |     36633 |             40.67 |       34.29 |      34.77 |          0 |      30.94 |       34.29 |      34.77 |          0 |      30.94 |       0    |     53.11 |         0 |     46.89 |
| 1501-2000 |      62 |     23460 |             77.7  |       72.71 |      19.19 |          0 |       8.1  |       72.71 |      19.19 |          0 |       8.1  |       0    |     48.35 |         0 |     51.65 |
| 2001-end  |      29 |      9029 |             99.98 |       98.89 |       1.11 |          0 |       0    |       98.89 |       1.11 |          0 |       0    |       0    |     41.23 |         0 |     58.77 |

## Verdict (none) by step-down class (from the data)

| cls             |   inc |   sat |   viol |    All |
|:----------------|------:|------:|-------:|-------:|
| early, no limit |     0 |     0 |      1 |      1 |
| limit early     |  2972 |  1331 |  40046 |  44349 |
| limit on time   |  6370 |  6622 |      0 |  12992 |
| on time         | 54187 | 34592 |      1 |  88780 |
| All             | 63529 | 42545 |  40048 | 146122 |

## Verdict (hold) by step-down class (from the data)

| cls             |   inc |   sat |   viol |    All |
|:----------------|------:|------:|-------:|-------:|
| early, no limit |     0 |     0 |      1 |      1 |
| limit early     |  2972 |  1331 |  40046 |  44349 |
| limit on time   |  6370 |  6622 |      0 |  12992 |
| on time         | 54187 | 34592 |      1 |  88780 |
| All             | 63529 | 42545 |  40048 | 146122 |

## Verdict (adv) by step-down class (from the data)

| cls             |   inc |   sat |   viol |    All |
|:----------------|------:|------:|-------:|-------:|
| early, no limit |     0 |     0 |      1 |      1 |
| limit early     | 21233 | 23116 |      0 |  44349 |
| limit on time   |  6370 |  6622 |      0 |  12992 |
| on time         | 54187 | 34592 |      1 |  88780 |
| All             | 81790 | 64330 |      2 | 146122 |

## Regions of the first adv violation

|              |   charges |
|:-------------|----------:|
| mon          |         1 |
| lev: 5C step |         1 |

## adv inconclusive charges (81,790): clauses inconclusive (strict reading fails)

|         |   charges |
|:--------|----------:|
| cl_lev  |     81790 |
| cl_up   |         0 |
| cl_mon  |         0 |
| cl_volt |         0 |
| cl_end  |         0 |

Median voltage per charge of the CV phase (raw samples with V >= 3.59 V and 0.05C < I < 0.9C), quantiles over charges: q1 3.5974, q5 3.598, q50 3.5993, q95 3.6002, q99 3.6002; VL_S = 3.5995 V.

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

