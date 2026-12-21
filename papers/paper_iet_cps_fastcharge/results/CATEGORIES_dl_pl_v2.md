# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)

## Cycles 1-100

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | extra step                                           |       2 |        5 |
| deviation    | level outside band                                   |       4 |      400 |
| deviation    | undeclared derating step before the planned end      |       4 |       36 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       17 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       1 |        2 |
| taper        | plateau cut by the voltage limit                     |       1 |       79 |
| taper        | voltage-limited fast step                            |      24 |     1509 |

cycles with a verdict, cycles 1-100 (all cells): 539

cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): [('2017-05-12', 20, '5.4C(80%)-5.4C', 54), ('2017-05-12', 21, '5.4C(80%)-5.4C', 33), ('2017-06-30', 23, '4.65C(69%)-6C', 96)]

## Whole life, cells other than [('2018-04-12', 7), ('2018-04-12', 10), ('2018-04-12', 16), ('2018-04-12', 45)]

finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |     120 |     12000 |      13.39 |            0.34 |               0.24 |          0.58 |                  1.18 |                   0.49 |
| 101-200  |     120 |     11969 |      21.33 |            7.41 |               1.97 |          9.38 |                 27.54 |                   4.46 |
| 201-400  |     119 |     23685 |      39.6  |           13.19 |               4.65 |         17.85 |                 39.99 |                   3.33 |
| 401-700  |     117 |     26646 |      48.88 |           12.59 |               7.04 |         19.62 |                 36.84 |                   3.16 |
| 701-1000 |      65 |     12634 |      69.04 |            4.69 |              11.93 |         16.61 |                 23.91 |                   0.33 |
| 1001-end |      24 |      3705 |      60.78 |            0    |               4.64 |          4.64 |                  7.64 |                   0    |

cycles > 100: voltage-limited charges 35932, with a finding 11510 (32.03 %); other charges 42707, with a finding 1340 (3.14 %)

causes after cycle 100: [(('deviation', 'undeclared derating step before the planned end'), 4054), (('deviation', 'start outside band'), 3262), (('insufficient', 'verdict after the voltage limit'), 3119), (('insufficient', 'plateau cut by the voltage limit before confirmation'), 1424), (('deviation', 'extra step'), 307), (('insufficient', 'sampling gap above 60 s'), 284), (('deviation', 'level outside band'), 186), (('deviation', 'C2 step not delivered (voltage limit at the switch)'), 149), (('insufficient', 'start inconclusive'), 65)]

deviation cycles that also carry an insufficient-evidence finding (all cycles, all cells): 7301

## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)

| cycles   |   cells |   charges |   finding_pct |   deviation_pct |
|:---------|--------:|----------:|--------------:|----------------:|
| 50-50    |     105 |       105 |          0.95 |            0.95 |
| 50-60    |     105 |      1155 |          0.26 |            0.26 |
| 90-100   |     105 |      1155 |          2.25 |            1.39 |
| 190-200  |     105 |      1144 |         10.49 |            8.57 |

