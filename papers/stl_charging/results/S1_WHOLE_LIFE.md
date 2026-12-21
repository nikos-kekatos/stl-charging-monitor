# S1: whole-life monitoring (experiments/s1_whole_life.py, s1_summary.py)

96984 charges of 124 cells; table without the four 4.36C cells (6345 charges, adv violation 100.0 %). Cycles 1-25 = development split.
Percentages of charges. none/hold/adv = STL variants (violation); adv_inc includes gaps; comp = companion automaton (deviation, insufficient evidence); qstatic = companion throughput-aware checker (alarm).

| cycles   |   cells |   charges |   fast_vlim_pct |   none_viol |   hold_viol |   adv_viol |   adv_inc |   adv_vac |   adv_sat |   comp_dev |   comp_ins |   qstatic |
|:---------|--------:|----------:|----------------:|------------:|------------:|-----------:|----------:|----------:|----------:|-----------:|-----------:|----------:|
| 1-25     |     120 |      3000 |           10.87 |        8.6  |        0    |       0    |      0.8  |      0.83 |     98.37 |       0    |       0.4  |      0.37 |
| 26-100   |     120 |      9000 |           11.84 |       11.82 |        0    |       0    |      1.53 |      0.83 |     97.63 |       0    |       0.64 |      0.31 |
| 101-200  |     120 |     11969 |           17.41 |       24.19 |        0.19 |       0.08 |     11.01 |      1.12 |     87.79 |       0.11 |       9.27 |      2.65 |
| 201-400  |     119 |     23685 |           35.84 |       36.99 |        2.24 |       0.3  |     17.84 |      1.38 |     80.48 |       0.29 |      17.56 |      7.52 |
| 401-700  |     117 |     26646 |           40.57 |       37.53 |       10.93 |       2.35 |     18.13 |      1.31 |     78.2  |       0.95 |      18.66 |     12.83 |
| 701-1000 |      65 |     12634 |           59.94 |       57.38 |       14.56 |       0.45 |     11.1  |      0.47 |     87.98 |       0.06 |      16.56 |      8.22 |
| 1001-end |      24 |      3705 |           51.5  |       53.63 |        4.59 |       0.3  |      7.26 |      1.4  |     91.04 |       0    |       4.64 |      1.78 |

## Cycles > 100 (78639 charges): regions of the first adv violation

| region              |   charges |
|:--------------------|----------:|
| volt                |       413 |
| lev: last fast step |       228 |
| lev: Q1 band        |       103 |
| lev: 1C tail        |        19 |
| lev: step 1         |         8 |
| lev: 80 % band      |         4 |

## adv verdict vs companion category (cycles > 100)

| adv_verdict   |   deviation |   insufficient |   none |   taper |   All |
|:--------------|------------:|---------------:|-------:|--------:|------:|
| inc           |          50 |           7976 |      4 |    1626 |  9656 |
| inc_gap       |           2 |           1432 |      2 |     955 |  2391 |
| sat           |           1 |           2227 |  37051 |   25616 | 64895 |
| vac           |           0 |            545 |      0 |     377 |   922 |
| viol          |         290 |            324 |      0 |     161 |   775 |
| All           |         343 |          12504 |  37057 |   28735 | 78639 |

## adv verdict vs throughput-aware checker alarm (cycles > 100)

| adv_verdict   |   False |   True |   All |
|:--------------|--------:|-------:|------:|
| inc           |    6622 |   3034 |  9656 |
| inc_gap       |       0 |   2391 |  2391 |
| sat           |   64195 |    700 | 64895 |
| vac           |     921 |      1 |   922 |
| viol          |     280 |    495 |   775 |
| All           |   72018 |   6621 | 78639 |

## companion cause vs adv verdict (cycles > 100)

| comp_cause                                           |   inc |   inc_gap |   sat |   vac |   viol |
|:-----------------------------------------------------|------:|----------:|------:|------:|-------:|
| C2 step not delivered (voltage limit at the switch)  |     5 |         0 |     0 |     0 |    144 |
| level outside band                                   |     0 |         0 |     0 |     0 |     26 |
| none                                                 |     4 |         2 | 37051 |     0 |      0 |
| plateau cut by the voltage limit                     |    69 |       953 |   349 |   280 |     19 |
| plateau cut by the voltage limit before confirmation |   466 |       261 |   167 |   483 |     52 |
| sampling gap above 60 s                              |     0 |       283 |     1 |     0 |      0 |
| start inconclusive                                   |     9 |         0 |     3 |     0 |      5 |
| start outside band                                   |    13 |         2 |     1 |     0 |    110 |
| undeclared derating step before the planned end      |    32 |         0 |     0 |     0 |     10 |
| verdict after the voltage limit                      |  7501 |       888 |  2056 |    62 |    267 |
| voltage-limited fast step                            |  1557 |         2 | 25267 |    97 |    142 |

Two-step policies, cycles > 100, charges with a fast-step limit: 27649; limit before Q1 - 2 %: 19.3 %

By band (%):

| band     |   limit before switch % |
|:---------|------------------------:|
| 101-200  |                     0.6 |
| 201-400  |                    12   |
| 401-700  |                    29.4 |
| 701-1000 |                    18.1 |
| 1001-end |                    17.2 |
