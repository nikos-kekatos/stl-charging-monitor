# Declared-protocol categories on the Attia et al. 2020 batch (experiments/attia_monitor.py)

data: <tmp>/attia_synth; features: <tmp>/attia_synth/attia_features.csv; cells 4; switch points [(20.0, 40.0, 60.0)] %, 1C tail from 80 %; flags (non-default env): {'Q_SRC': 'int'}

Cycles 1..cycle_life of each cell. finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step.

cells with equal adjacent levels (merged into one declared step): 1 ['5.2-5.2-5.2-4.16']
cells with an unobservable switch (alternatives): 1 ['6-5.6-4.4-4.36']

## Cycles 1-100

| category   | cause                     |   cells |   cycles |
|:-----------|:--------------------------|--------:|---------:|
| taper      | voltage-limited fast step |       1 |       20 |

## Whole life, all cells

| cycles   |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:---------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100    |       4 |       400 |          5 |            0    |                  0 |          0    |                  0    |                      0 |
| 101-200  |       4 |       400 |         68 |            1.25 |                  0 |          1.25 |                  1.84 |                      0 |
| 201-400  |       4 |       480 |        100 |            0    |                  0 |          0    |                  0    |                    nan |

## Causes of findings by cycle band (charges)

| category   | cause              |   1-100 |   101-200 |   201-400 |   401-700 |   701-end |   total |
|:-----------|:-------------------|--------:|----------:|----------:|----------:|----------:|--------:|
| deviation  | level outside band |       0 |         5 |         0 |         0 |         0 |       5 |

## Per cell

|   cell | policy           | flags     |   charges |   vlim_pct |   deviation |   insufficient |   cut_cycles | top_cause          |
|-------:|:-----------------|:----------|----------:|-----------:|------------:|---------------:|-------------:|:-------------------|
|      0 | 3.6-6-5.6-4.755  | synthetic |       320 |       75   |           5 |              0 |            0 | level outside band |
|      1 | 5.2-5.2-5.2-4.16 | synthetic |       320 |       58.8 |           0 |              0 |            0 |                    |
|      2 | 6-5.6-4.4-4.36   | synthetic |       320 |       66.2 |           0 |              0 |            0 |                    |
|      3 | 8-4.4-4-3.6      | synthetic |       320 |       41.2 |           0 |              0 |            0 |                    |

