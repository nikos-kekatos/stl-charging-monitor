# Declared-protocol categories on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: data/processed_attia; features: data/processed_attia/attia_features.csv; cells 45; switch points [(20.0, 40.0, 60.0)] %, 1C tail from 80 %; flags (non-default env): {'Q_SRC': 'qc'}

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
| 201-400  |      45 |      9000 |      11.27 |               0 |               0.03 |          0.03 |                  0.3  |                      0 |
| 401-700  |      45 |     11678 |      59.91 |               0 |               1.22 |          1.22 |                  2.03 |                      0 |
| 701-end  |      31 |      5185 |      97.24 |               0 |               3.38 |          3.38 |                  3.47 |                      0 |

## Causes of findings by cycle band (charges)

| category     | cause                                                |   1-100 |   101-200 |   201-400 |   401-700 |   701-end |   total |
|:-------------|:-----------------------------------------------------|--------:|----------:|----------:|----------:|----------:|--------:|
| insufficient | plateau cut by the voltage limit before confirmation |       0 |         0 |         3 |       142 |       175 |     320 |

## Per cell

|   cell | policy            | flags                                                                               |   charges |   vlim_pct |   deviation |   insufficient |   cut_cycles | top_cause                                            |
|-------:|:------------------|:------------------------------------------------------------------------------------|----------:|-----------:|------------:|---------------:|-------------:|:-----------------------------------------------------|
|      0 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       857 |       56.2 |           0 |              2 |           27 | plateau cut by the voltage limit before confirmation |
|      1 | 3.6-6-5.6-4.755   | nan                                                                                 |       761 |       70.7 |           0 |             47 |           64 | plateau cut by the voltage limit before confirmation |
|      2 | 3.6-6-5.6-4.755   | anomalous_prediction                                                                |       743 |       51.8 |           0 |             20 |           28 | plateau cut by the voltage limit before confirmation |
|      3 | 8-4.4-4.4-3.94    | nan                                                                                 |       778 |       27.4 |           0 |              0 |           17 |                                                      |
|      4 | 8-6-4.8-3         | nan                                                                                 |       657 |       13.4 |           0 |              0 |           13 |                                                      |
|      5 | 4.4-5.6-5.2-4.252 | thermocouple_dropout(block_drop=7.5C)                                               |       914 |       35.8 |           0 |              0 |           12 |                                                      |
|      6 | 8-4.4-4.4-3.94    | nan                                                                                 |       707 |       35.5 |           0 |              0 |           19 |                                                      |
|      7 | 8-6-4.8-3         | nan                                                                                 |       530 |       14.5 |           0 |              0 |           11 |                                                      |
|      8 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       678 |       50.1 |           0 |             17 |           26 | plateau cut by the voltage limit before confirmation |
|      9 | 8-7-5.2-2.68      | nan                                                                                 |       443 |       64.8 |           0 |             45 |           63 | plateau cut by the voltage limit before confirmation |
|     10 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       873 |       40.2 |           0 |              8 |           24 | plateau cut by the voltage limit before confirmation |
|     11 | 4.8-5.2-5.2-4.16  | nan                                                                                 |       864 |       45.3 |           0 |              7 |           22 | plateau cut by the voltage limit before confirmation |
|     12 | 6-5.6-4.4-3.834   | nan                                                                                 |       819 |       33.8 |           0 |              0 |           17 |                                                      |
|     13 | 6-5.6-4.4-3.834   | nan                                                                                 |       772 |       31.6 |           0 |              0 |           17 |                                                      |
|     14 | 8-4.4-4.4-3.94    | nan                                                                                 |       608 |       43.3 |           0 |              7 |           23 | plateau cut by the voltage limit before confirmation |
|     15 | 8-4.4-4.4-3.94    | nan                                                                                 |       676 |       36.1 |           0 |              0 |           21 |                                                      |
|     16 | 7-4.8-4.8-3.652   | thermocouple_dropout(block_drop=4.4C)                                               |       910 |       21.5 |           0 |              0 |           19 |                                                      |
|     17 | 7-4.8-4.8-3.652   | nan                                                                                 |       828 |       28.6 |           0 |              0 |           18 |                                                      |
|     18 | 3.6-6-5.6-4.755   | nan                                                                                 |       907 |       59.3 |           0 |             26 |           31 | plateau cut by the voltage limit before confirmation |
|     19 | 7-4.8-4.8-3.652   | nan                                                                                 |       992 |       20.8 |           0 |              0 |           20 |                                                      |
|     20 | 3.6-6-5.6-4.755   | nan                                                                                 |       748 |       68   |           0 |             29 |           39 | plateau cut by the voltage limit before confirmation |
|     21 | 4.8-5.2-5.2-4.16  | thermocouple_flat(median_charge_rise<0.5C)                                          |       774 |       43.8 |           0 |             13 |           21 | plateau cut by the voltage limit before confirmation |
|     22 | 8-6-4.8-3         | nan                                                                                 |       672 |       14   |           0 |              0 |           14 |                                                      |
|     23 | 6-5.6-4.4-3.834   | nan                                                                                 |      1039 |       28.6 |           0 |              0 |           19 |                                                      |
|     24 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       989 |       46.3 |           0 |              0 |           17 |                                                      |
|     25 | 8-7-5.2-2.68      | nan                                                                                 |       454 |       20.9 |           0 |              7 |           18 | plateau cut by the voltage limit before confirmation |
|     26 | 8-7-5.2-2.68      | nan                                                                                 |       477 |       16.4 |           0 |              3 |           17 | plateau cut by the voltage limit before confirmation |
|     27 | 8-6-4.8-3         | nan                                                                                 |       501 |       19.6 |           0 |              1 |           14 | plateau cut by the voltage limit before confirmation |
|     28 | 6-5.6-4.4-3.834   | nan                                                                                 |       829 |       32.6 |           0 |              0 |           19 |                                                      |
|     29 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       888 |       28.3 |           0 |              0 |           21 |                                                      |
|     30 | 3.6-6-5.6-4.755   | nan                                                                                 |       616 |       67   |           0 |             44 |           56 | plateau cut by the voltage limit before confirmation |
|     31 | 8-6-4.8-3         | thermocouple_flat(median_charge_rise<0.5C)                                          |       560 |       15.7 |           0 |              2 |           15 | plateau cut by the voltage limit before confirmation |
|     32 | 7-4.8-4.8-3.652   | nan                                                                                 |       755 |       29.4 |           0 |              0 |           16 |                                                      |
|     33 | 8-7-5.2-2.68      | nan                                                                                 |       506 |       21.5 |           0 |             13 |           21 | plateau cut by the voltage limit before confirmation |
|     34 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       892 |       37.7 |           0 |              0 |           18 |                                                      |
|     35 | 4.8-5.2-5.2-4.16  | nan                                                                                 |      1082 |       43.8 |           0 |              5 |           20 | plateau cut by the voltage limit before confirmation |
|     36 | 8-7-5.2-2.68      | nan                                                                                 |       600 |       15.8 |           0 |              6 |           17 | plateau cut by the voltage limit before confirmation |
|     37 | 7-4.8-4.8-3.652   | nan                                                                                 |       864 |       26.6 |           0 |              0 |           18 |                                                      |
|     38 | 5.2-5.2-4.8-4.16  | arbin_stop;capacity_dip_cycles=1056/1097;thermocouple_flat(median_charge_rise<0.5C) |      1166 |       44.9 |           0 |              0 |           28 |                                                      |
|     39 | 8-4.4-4.4-3.94    | nan                                                                                 |       739 |       42.9 |           0 |              5 |           22 | plateau cut by the voltage limit before confirmation |
|     40 | 4.4-5.6-5.2-4.252 | arbin_stop;capacity_dip_cycles=872/909                                              |      1089 |       46.3 |           0 |              0 |           19 |                                                      |
|     41 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       837 |       38.7 |           0 |              3 |           20 | plateau cut by the voltage limit before confirmation |
|     42 | 5.2-5.2-4.8-4.16  | nan                                                                                 |       775 |       40.4 |           0 |              4 |           20 | plateau cut by the voltage limit before confirmation |
|     43 | 4.4-5.6-5.2-4.252 | nan                                                                                 |       751 |       49.5 |           0 |              6 |           22 | plateau cut by the voltage limit before confirmation |
|     44 | 6-5.6-4.4-3.834   | nan                                                                                 |       943 |       37.4 |           0 |              0 |           18 |                                                      |

