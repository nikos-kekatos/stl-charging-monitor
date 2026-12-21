# Categories of finding, computed by code (experiments/categories.py, red team v4 R1/R6/R7)

## Cycles 1-100

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | level outside band                                   |       4 |      400 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       58 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       4 |       43 |
| taper        | plateau cut by the voltage limit                     |       1 |       38 |
| taper        | voltage-limited fast step                            |      32 |     2253 |

cycles with a verdict, cycles 1-100 (all cells): 539

cells with a plateau cut by the limit in cycles 1-100 (cell, cycles): [('2017-05-12', 20, '5.4C(80%)-5.4C', 54), ('2017-05-12', 21, '5.4C(80%)-5.4C', 33), ('2017-06-30', 23, '4.65C(69%)-6C', 96)]

## Whole life, cells other than [('2018-04-12', 7), ('2018-04-12', 10), ('2018-04-12', 16), ('2018-04-12', 45)]

finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |     120 |     12000 |      19.93 |            0    |               0.93 |          0.93 |                  4.22 |                   0.1  |
| 101-200  |     120 |     11969 |      32.33 |            0.11 |               9.29 |          9.4  |                 28.79 |                   0.14 |
| 201-400  |     119 |     23685 |      45.47 |            0.29 |              17.73 |         18.02 |                 39.55 |                   0.07 |
| 401-700  |     117 |     26646 |      55.69 |            0.95 |              20.35 |         21.31 |                 38.13 |                   0.16 |
| 701-1000 |      65 |     12634 |      75.49 |            0.06 |              18.7  |         18.76 |                 24.71 |                   0.42 |
| 1001-end |      24 |      3705 |      67.88 |            0    |               6.5  |          6.5  |                  9.58 |                   0    |

cycles > 100: voltage-limited charges 41530, with a finding 13629 (32.82 %); other charges 37109, with a finding 52 (0.14 %)

causes after cycle 100: [(('insufficient', 'verdict after the voltage limit'), 10774), (('insufficient', 'plateau cut by the voltage limit before confirmation'), 2187), (('insufficient', 'sampling gap above 60 s'), 360), (('deviation', 'C2 step not delivered (voltage limit at the switch)'), 149), (('deviation', 'start outside band'), 126), (('deviation', 'undeclared derating step before the planned end'), 42), (('deviation', 'level outside band'), 26), (('insufficient', 'start inconclusive'), 17)]

deviation cycles that also carry an insufficient-evidence finding (all cycles, all cells): 3389

## Fault-study cells (R6): share of charges with a finding (deviation or insufficient evidence)

| cycles   |   cells |   charges |   finding_pct |   deviation_pct |
|:---------|--------:|----------:|--------------:|----------------:|
| 50-50    |     105 |       105 |          1.9  |               0 |
| 50-60    |     105 |      1155 |          0.61 |               0 |
| 90-100   |     105 |      1155 |          2.25 |               0 |
| 190-200  |     105 |      1144 |         10.49 |               0 |

