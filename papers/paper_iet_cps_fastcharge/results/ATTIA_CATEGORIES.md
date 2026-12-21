# Declared-protocol categories on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: data/processed_attia; features: data/processed_attia/attia_features.csv; cells 45; switch points [(20.0, 40.0, 60.0)] %, 1C tail from 80 %; flags (non-default env): paper configuration

Cycles 1..cycle_life of each cell. finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step.

cells with equal adjacent levels (merged into one declared step): 20 ['4.8-5.2-5.2-4.16', '4.8-5.2-5.2-4.16', '4.8-5.2-5.2-4.16', '4.8-5.2-5.2-4.16', '4.8-5.2-5.2-4.16', '5.2-5.2-4.8-4.16', '5.2-5.2-4.8-4.16', '5.2-5.2-4.8-4.16', '5.2-5.2-4.8-4.16', '5.2-5.2-4.8-4.16', '7-4.8-4.8-3.652', '7-4.8-4.8-3.652', '7-4.8-4.8-3.652', '7-4.8-4.8-3.652', '7-4.8-4.8-3.652', '8-4.4-4.4-3.94', '8-4.4-4.4-3.94', '8-4.4-4.4-3.94', '8-4.4-4.4-3.94', '8-4.4-4.4-3.94']
cells with an unobservable switch (alternatives): 0 []

## Cycles 1-100

(no finding, no voltage limit)

## Whole life, all cells

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |      45 |      4500 |       0    |               0 |               0    |          0    |                nan    |                      0 |
| 101-200  |      45 |      4500 |       1.02 |               0 |               0    |          0    |                  0    |                      0 |
| 201-400  |      45 |      9000 |      11.27 |               0 |               0.08 |          0.08 |                  0.69 |                      0 |
| 401-700  |      45 |     11678 |      59.91 |               0 |               4.04 |          4.04 |                  6.75 |                      0 |
| 701-end  |      31 |      5185 |      97.24 |               0 |              13.52 |         13.52 |                 13.9  |                      0 |

## Causes of findings by cycle band (charges)

| category     | cause                                                |   1-100 |   101-200 |   201-400 |   401-700 |   701-end |   total |
|:-------------|:-----------------------------------------------------|--------:|----------:|----------:|----------:|----------:|--------:|
| insufficient | plateau cut by the voltage limit before confirmation |       0 |         0 |         3 |       222 |       362 |     587 |
| insufficient | verdict after the voltage limit                      |       0 |         0 |         4 |       250 |       339 |     593 |

## Per cell

|   cell | policy            | flags                                                                               |   charges |   vlim_pct |   deviation |   insufficient |   cut_cycles | top_cause                                            |
|-------:|:------------------|:------------------------------------------------------------------------------------|----------:|-----------:|------------:|---------------:|-------------:|:-----------------------------------------------------|
|      0 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       857 |       56.2 |           0 |             17 |           27 | plateau cut by the voltage limit before confirmation |
|      1 | 3.6-6-5.6-4.755   | nan                                                                                 |       761 |       70.7 |           0 |             47 |           64 | plateau cut by the voltage limit before confirmation |
|      2 | 3.6-6-5.6-4.755   | anomalous_prediction                                                                |       743 |       51.8 |           0 |             20 |           28 | plateau cut by the voltage limit before confirmation |
|      3 | 8-4.4-4.4-3.94    | nan                                                                                 |       778 |       27.4 |           0 |             12 |           17 | plateau cut by the voltage limit before confirmation |
|      4 | 8-6-4.8-3         | nan                                                                                 |       657 |       13.4 |           0 |             12 |           13 | plateau cut by the voltage limit before confirmation |
|      5 | 4.4-5.6-5.2-4.252 | thermocouple_dropout(block_drop=7.5C)                                               |       914 |       35.8 |           0 |             16 |           12 | verdict after the voltage limit                      |
|      6 | 8-4.4-4.4-3.94    | nan                                                                                 |       707 |       35.5 |           0 |             20 |           19 | plateau cut by the voltage limit before confirmation |
|      7 | 8-6-4.8-3         | nan                                                                                 |       530 |       14.5 |           0 |             22 |           11 | verdict after the voltage limit                      |
|      8 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       678 |       50.1 |           0 |             64 |           26 | verdict after the voltage limit                      |
|      9 | 8-7-5.2-2.68      | nan                                                                                 |       443 |       64.8 |           0 |             49 |           63 | plateau cut by the voltage limit before confirmation |
|     10 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       873 |       40.2 |           0 |             46 |           24 | verdict after the voltage limit                      |
|     11 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       864 |       45.3 |           0 |             48 |           22 | verdict after the voltage limit                      |
|     12 | 6-5.6-4.4-3.834   | nan                                                                                 |       819 |       33.8 |           0 |             38 |           17 | verdict after the voltage limit                      |
|     13 | 6-5.6-4.4-3.834   | nan                                                                                 |       772 |       31.6 |           0 |             37 |           17 | verdict after the voltage limit                      |
|     14 | 8-4.4-4.4-3.94    | nan                                                                                 |       608 |       43.3 |           0 |             50 |           23 | verdict after the voltage limit                      |
|     15 | 8-4.4-4.4-3.94    | nan                                                                                 |       676 |       36.1 |           0 |             41 |           21 | verdict after the voltage limit                      |
|     16 | 7-4.8-4.8-3.652   | thermocouple_dropout(block_drop=4.4C)                                               |       910 |       21.5 |           0 |             10 |           19 | plateau cut by the voltage limit before confirmation |
|     17 | 7-4.8-4.8-3.652   | nan                                                                                 |       828 |       28.6 |           0 |              1 |           18 | plateau cut by the voltage limit before confirmation |
|     18 | 3.6-6-5.6-4.755   | nan                                                                                 |       907 |       59.3 |           0 |             26 |           31 | plateau cut by the voltage limit before confirmation |
|     19 | 7-4.8-4.8-3.652   | nan                                                                                 |       992 |       20.8 |           0 |              6 |           20 | plateau cut by the voltage limit before confirmation |
|     20 | 3.6-6-5.6-4.755   | nan                                                                                 |       748 |       68   |           0 |             29 |           39 | plateau cut by the voltage limit before confirmation |
|     21 | 4.8-5.2-5.2-4.16  | thermocouple_flat(median_charge_rise<0.5C)                                          |       774 |       43.8 |           0 |             44 |           21 | verdict after the voltage limit                      |
|     22 | 8-6-4.8-3         | nan                                                                                 |       672 |       14   |           0 |              7 |           14 | plateau cut by the voltage limit before confirmation |
|     23 | 6-5.6-4.4-3.834   | nan                                                                                 |      1039 |       28.6 |           0 |             15 |           19 | plateau cut by the voltage limit before confirmation |
|     24 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       989 |       46.3 |           0 |              9 |           17 | plateau cut by the voltage limit before confirmation |
|     25 | 8-7-5.2-2.68      | nan                                                                                 |       454 |       20.9 |           0 |             19 |           18 | verdict after the voltage limit                      |
|     26 | 8-7-5.2-2.68      | nan                                                                                 |       477 |       16.4 |           0 |             15 |           17 | verdict after the voltage limit                      |
|     27 | 8-6-4.8-3         | nan                                                                                 |       501 |       19.6 |           0 |             21 |           14 | plateau cut by the voltage limit before confirmation |
|     28 | 6-5.6-4.4-3.834   | nan                                                                                 |       829 |       32.6 |           0 |             34 |           19 | verdict after the voltage limit                      |
|     29 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       888 |       28.3 |           0 |             56 |           21 | verdict after the voltage limit                      |
|     30 | 3.6-6-5.6-4.755   | nan                                                                                 |       616 |       67   |           0 |            102 |           56 | verdict after the voltage limit                      |
|     31 | 8-6-4.8-3         | thermocouple_flat(median_charge_rise<0.5C)                                          |       560 |       15.7 |           0 |             21 |           15 | plateau cut by the voltage limit before confirmation |
|     32 | 7-4.8-4.8-3.652   | nan                                                                                 |       755 |       29.4 |           0 |             35 |           16 | verdict after the voltage limit                      |
|     33 | 8-7-5.2-2.68      | nan                                                                                 |       506 |       21.5 |           0 |             27 |           21 | verdict after the voltage limit                      |
|     34 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       892 |       37.7 |           0 |              0 |           18 |                                                      |
|     35 | 4.8-5.2-5.2-4.16  | nan                                                                                 |      1082 |       43.8 |           0 |              5 |           20 | plateau cut by the voltage limit before confirmation |
|     36 | 8-7-5.2-2.68      | nan                                                                                 |       600 |       15.8 |           0 |              6 |           17 | plateau cut by the voltage limit before confirmation |
|     37 | 7-4.8-4.8-3.652   | nan                                                                                 |       864 |       26.6 |           0 |              0 |           18 |                                                      |
|     38 | 5.2-5.2-4.8-4.16  | arbin_stop;capacity_dip_cycles=1056/1097;thermocouple_flat(median_charge_rise<0.5C) |      1166 |       44.9 |           0 |              0 |           28 |                                                      |
|     39 | 8-4.4-4.4-3.94    | nan                                                                                 |       739 |       42.9 |           0 |              7 |           22 | plateau cut by the voltage limit before confirmation |
|     40 | 4.4-5.6-5.2-4.252 | arbin_stop;capacity_dip_cycles=872/909                                              |      1089 |       46.3 |           0 |              0 |           19 |                                                      |
|     41 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       837 |       38.7 |           0 |             41 |           20 | verdict after the voltage limit                      |
|     42 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       775 |       40.4 |           0 |             43 |           20 | verdict after the voltage limit                      |
|     43 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       751 |       49.5 |           0 |             46 |           22 | verdict after the voltage limit                      |
|     44 | 6-5.6-4.4-3.834   | nan                                                                                 |       943 |       37.4 |           0 |             16 |           18 | plateau cut by the voltage limit before confirmation |

