# S1: whole-life monitoring (experiments/s1_whole_life.py, s1_summary.py)

96984 charges of 124 cells; table without the four 4.36C cells (6345 charges, adv violation 100.0 %). Cycles 1-25 = development split.
Percentages of charges. none/hold/adv = STL variants (violation); adv_inc includes gaps; comp = companion automaton (deviation, insufficient evidence); qstatic = companion throughput-aware checker (alarm).

| cycles   |   cells |   charges |   fast_vlim_pct |   none_viol |   hold_viol |   adv_viol |   adv_inc |   adv_vac |   adv_sat |   comp_dev |   comp_ins |   qstatic |
|:---------|--------:|----------:|----------------:|------------:|------------:|-----------:|----------:|----------:|----------:|-----------:|-----------:|----------:|
| 1-25     |     120 |      3000 |           10.87 |        8.6  |        0    |       0    |      0.8  |      0.83 |     98.37 |       0.07 |       0.33 |      0.37 |
| 26-100   |     120 |      9000 |           11.84 |       11.82 |        0    |       0    |      1.53 |      0.83 |     97.63 |       0.43 |       0.21 |      0.31 |
| 101-200  |     120 |     11969 |           17.41 |       24.29 |        0.24 |       0.13 |     10.96 |      1.12 |     87.79 |       7.41 |       1.97 |      2.65 |
| 201-400  |     119 |     23685 |           35.84 |       37.15 |        2.86 |       0.73 |     17.41 |      1.38 |     80.48 |      13.19 |       4.65 |      7.52 |
| 401-700  |     117 |     26646 |           40.57 |       37.52 |       11.8  |       3.14 |     17.35 |      1.31 |     78.2  |      12.59 |       7.04 |     12.83 |
| 701-1000 |      65 |     12634 |           59.94 |       57.42 |       15.51 |       1.77 |      9.78 |      0.47 |     87.98 |       4.69 |      11.93 |      8.22 |
| 1001-end |      24 |      3705 |           51.5  |       53.63 |        6.37 |       2.32 |      5.24 |      1.4  |     91.04 |       0    |       4.64 |      1.78 |

## Cycles > 100 (78639 charges): regions of the first adv violation

| region              |   charges |
|:--------------------|----------:|
| lev: Q1 band        |       677 |
| volt                |       395 |
| lev: last fast step |       232 |
| lev: 1C tail        |        19 |
| lev: step 1         |         8 |
| lev: 80 % band      |         4 |

## adv verdict vs companion category (cycles > 100)

| adv_verdict   |   deviation |   insufficient |   none |   taper |   All |
|:--------------|------------:|---------------:|-------:|--------:|------:|
| inc           |        6252 |           1608 |    203 |    1033 |  9096 |
| inc_gap       |         801 |            636 |      2 |     952 |  2391 |
| sat           |         334 |           1894 |  41155 |   21512 | 64895 |
| vac           |           6 |            539 |      0 |     377 |   922 |
| viol          |         565 |            215 |      7 |     548 |  1335 |
| All           |        7958 |           4892 |  41367 |   24422 | 78639 |

## adv verdict vs throughput-aware checker alarm (cycles > 100)

| adv_verdict   |   False |   True |   All |
|:--------------|--------:|-------:|------:|
| inc           |    6126 |   2970 |  9096 |
| inc_gap       |       0 |   2391 |  2391 |
| sat           |   64195 |    700 | 64895 |
| vac           |     921 |      1 |   922 |
| viol          |     776 |    559 |  1335 |
| All           |   72018 |   6621 | 78639 |

## companion cause vs adv verdict (cycles > 100)

| comp_cause                                           |   inc |   inc_gap |   sat |   vac |   viol |
|:-----------------------------------------------------|------:|----------:|------:|------:|-------:|
| C2 step not delivered (voltage limit at the switch)  |     5 |         0 |     0 |     0 |    144 |
| extra step                                           |   301 |         1 |     0 |     0 |      5 |
| level outside band                                   |   118 |         7 |     0 |     0 |     61 |
| none                                                 |   203 |         2 | 41155 |     0 |      7 |
| plateau cut by the voltage limit                     |    42 |       950 |   349 |   280 |     46 |
| plateau cut by the voltage limit before confirmation |   393 |       260 |   167 |   483 |    121 |
| sampling gap above 60 s                              |     0 |       283 |     1 |     0 |      0 |
| start inconclusive                                   |    37 |         0 |    20 |     3 |      5 |
| start outside band                                   |  1847 |       787 |   334 |     6 |    288 |
| undeclared derating step before the planned end      |  3981 |         6 |     0 |     0 |     67 |
| verdict after the voltage limit                      |  1178 |        93 |  1706 |    53 |     89 |
| voltage-limited fast step                            |   991 |         2 | 21163 |    97 |    502 |

Two-step policies, cycles > 100, charges with a fast-step limit: 27649; limit before Q1 - 2 %: 19.3 %

By band (%):

| band     |   limit before switch % |
|:---------|------------------------:|
| 101-200  |                     0.6 |
| 201-400  |                    12   |
| 401-700  |                    29.4 |
| 701-1000 |                    18.1 |
| 1001-end |                    17.2 |
