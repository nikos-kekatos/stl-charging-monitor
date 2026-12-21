# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)

## Cycles 1-100

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | extra step                                           |       2 |        5 |
| deviation    | level outside band                                   |       4 |      400 |
| deviation    | undeclared derating step before the planned end      |       4 |       38 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       17 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| taper        | plateau cut by the voltage limit                     |       1 |       79 |
| taper        | voltage-limited fast step                            |      26 |     1568 |

cycles with a verdict, cycles 1-100 (all cells): 539

cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): [('2017-05-12', 20, '5.4C(80%)-5.4C', 54), ('2017-05-12', 21, '5.4C(80%)-5.4C', 33), ('2017-06-30', 23, '4.65C(69%)-6C', 96)]

## Whole life, cells other than [('2018-04-12', 7), ('2018-04-12', 10), ('2018-04-12', 16), ('2018-04-12', 45)]

finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |     120 |     12000 |      13.97 |            0.36 |               0.23 |          0.58 |                  1.79 |                   0.39 |
| 101-200  |     120 |     11969 |      23.41 |            8.17 |               1.21 |          9.38 |                 29.23 |                   3.32 |
| 201-400  |     119 |     23685 |      41.93 |           15.77 |               2.08 |         17.85 |                 40.86 |                   1.23 |
| 401-700  |     117 |     26646 |      51.37 |           17.03 |               2.58 |         19.61 |                 37.26 |                   0.97 |
| 701-1000 |      65 |     12634 |      71.15 |           12.84 |               3.78 |         16.61 |                 23.21 |                   0.36 |
| 1001-end |      24 |      3705 |      62.67 |            0.81 |               3.83 |          4.64 |                  7.41 |                   0    |

cycles > 100: voltage-limited charges 37731, with a finding 12235 (32.43 %); other charges 40908, with a finding 612 (1.50 %)

causes after cycle 100: [(('deviation', 'start outside band'), 5543), (('deviation', 'undeclared derating step before the planned end'), 4628), (('insufficient', 'plateau cut by the voltage limit before confirmation'), 1432), (('deviation', 'extra step'), 350), (('insufficient', 'sampling gap above 60 s'), 284), (('insufficient', 'start inconclusive'), 229), (('deviation', 'level outside band'), 196), (('deviation', 'C2 step not delivered (voltage limit at the switch)'), 185)]

## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)

| cycles   |   cells |   charges |   finding_pct |
|:---------|--------:|----------:|--------------:|
| 50-50    |     105 |       105 |          0.95 |
| 50-60    |     105 |      1155 |          0.26 |
| 90-100   |     105 |      1155 |          2.25 |
| 190-200  |     105 |      1144 |         10.49 |

