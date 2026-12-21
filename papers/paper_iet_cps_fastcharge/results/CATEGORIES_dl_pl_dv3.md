# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)

## Cycles 1-100

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | level outside band                                   |       4 |      400 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       17 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       4 |       43 |
| taper        | plateau cut by the voltage limit                     |       1 |       79 |
| taper        | voltage-limited fast step                            |      29 |     1948 |

cycles with a verdict, cycles 1-100 (all cells): 539

cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): [('2017-05-12', 20, '5.4C(80%)-5.4C', 54), ('2017-05-12', 21, '5.4C(80%)-5.4C', 33), ('2017-06-30', 23, '4.65C(69%)-6C', 96)]

## Whole life, cells other than [('2018-04-12', 7), ('2018-04-12', 10), ('2018-04-12', 16), ('2018-04-12', 45)]

finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |     120 |     12000 |      17.39 |            0    |               0.58 |          0.58 |                  2.87 |                   0.1  |
| 101-200  |     120 |     11969 |      30.35 |            0.18 |               9.21 |          9.38 |                 30.61 |                   0.13 |
| 201-400  |     119 |     23685 |      44.45 |            0.47 |              17.38 |         17.85 |                 40.07 |                   0.07 |
| 401-700  |     117 |     26646 |      53.94 |            1.21 |              18.4  |         19.61 |                 36.23 |                   0.15 |
| 701-1000 |      65 |     12634 |      74.04 |            0.06 |              16.56 |         16.61 |                 22.3  |                   0.4  |
| 1001-end |      24 |      3705 |      66.29 |            0    |               4.64 |          4.64 |                  7    |                   0    |

cycles > 100: voltage-limited charges 40342, with a finding 12795 (31.72 %); other charges 38297, with a finding 52 (0.14 %)

causes after cycle 100: [(('insufficient', 'verdict after the voltage limit'), 10655), (('insufficient', 'plateau cut by the voltage limit before confirmation'), 1429), (('insufficient', 'sampling gap above 60 s'), 284), (('deviation', 'start outside band'), 149), (('deviation', 'C2 step not delivered (voltage limit at the switch)'), 149), (('deviation', 'undeclared derating step before the planned end'), 135), (('deviation', 'level outside band'), 27), (('insufficient', 'start inconclusive'), 17), (('deviation', 'extra step'), 2)]

deviation cycles that also carry an insufficient-evidence finding (all cycles, all cells): 3318

## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)

| cycles   |   cells |   charges |   finding_pct |   deviation_pct |
|:---------|--------:|----------:|--------------:|----------------:|
| 50-50    |     105 |       105 |          0.95 |            0    |
| 50-60    |     105 |      1155 |          0.26 |            0    |
| 90-100   |     105 |      1155 |          2.25 |            0    |
| 190-200  |     105 |      1144 |         10.49 |            0.26 |

