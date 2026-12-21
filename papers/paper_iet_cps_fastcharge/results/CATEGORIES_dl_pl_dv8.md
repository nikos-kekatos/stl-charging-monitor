# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)

## Cycles 1-100

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | level outside band                                   |       4 |      400 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       17 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       4 |       43 |
| taper        | plateau cut by the voltage limit                     |       1 |       79 |
| taper        | voltage-limited fast step                            |      37 |     2696 |

cycles with a verdict, cycles 1-100 (all cells): 539

cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): [('2017-05-12', 20, '5.4C(80%)-5.4C', 54), ('2017-05-12', 21, '5.4C(80%)-5.4C', 33), ('2017-06-30', 23, '4.65C(69%)-6C', 96)]

## Whole life, cells other than [('2018-04-12', 7), ('2018-04-12', 10), ('2018-04-12', 16), ('2018-04-12', 45)]

finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |     120 |     12000 |      23.63 |            0    |               0.58 |          0.58 |                  2.15 |                   0.1  |
| 101-200  |     120 |     11969 |      34.75 |            0.08 |               9.3  |          9.38 |                 26.74 |                   0.14 |
| 201-400  |     119 |     23685 |      47.35 |            0.24 |              17.61 |         17.85 |                 37.61 |                   0.07 |
| 401-700  |     117 |     26646 |      58.7  |            0.9  |              18.72 |         19.61 |                 33.29 |                   0.17 |
| 701-1000 |      65 |     12634 |      77.38 |            0.05 |              16.57 |         16.61 |                 21.34 |                   0.45 |
| 1001-end |      24 |      3705 |      70.04 |            0    |               4.64 |          4.64 |                  6.63 |                   0    |

cycles > 100: voltage-limited charges 43385, with a finding 12795 (29.49 %); other charges 35254, with a finding 52 (0.15 %)

causes after cycle 100: [(('insufficient', 'verdict after the voltage limit'), 10806), (('insufficient', 'plateau cut by the voltage limit before confirmation'), 1429), (('insufficient', 'sampling gap above 60 s'), 284), (('deviation', 'C2 step not delivered (voltage limit at the switch)'), 149), (('deviation', 'start outside band'), 125), (('deviation', 'level outside band'), 26), (('insufficient', 'start inconclusive'), 17), (('deviation', 'undeclared derating step before the planned end'), 11)]

deviation cycles that also carry an insufficient-evidence finding (all cycles, all cells): 3532

## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)

| cycles   |   cells |   charges |   finding_pct |   deviation_pct |
|:---------|--------:|----------:|--------------:|----------------:|
| 50-50    |     105 |       105 |          0.95 |               0 |
| 50-60    |     105 |      1155 |          0.26 |               0 |
| 90-100   |     105 |      1155 |          2.25 |               0 |
| 190-200  |     105 |      1144 |         10.49 |               0 |

