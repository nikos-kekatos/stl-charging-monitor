# Declared-protocol categories on the HUST batch (Ma et al. 2022) (experiments/attia_monitor.py)

data: data/processed_hust; features: data/processed_hust/hust_features.csv; cells 3; switch points [()] %, 1C tail from 78 %; flags (non-default env): {'END_FAST': '78', 'FAULT_TAIL': '1', 'VMAX_CV': '3.596'}

Cycles 1..cycle_life of each cell. finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step.

cells with equal adjacent levels (merged into one declared step): 0 []
cells with an unobservable switch (alternatives): 0 []

## Cycles 1-100

| category     | cause                                           |   cells |   cycles |
|:-------------|:------------------------------------------------|--------:|---------:|
| deviation    | undeclared derating step before the planned end |       1 |        1 |
| insufficient | verdict after the voltage limit                 |       2 |        2 |
| taper        | voltage-limited fast step                       |       1 |        7 |

## Whole life, all cells

| cycles    |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:----------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100     |       3 |       300 |       3    |            0.33 |               0.67 |           1   |                 22.22 |                   0.34 |
| 101-500   |       3 |      1200 |       0    |            0    |               0    |           0   |                nan    |                   0    |
| 501-1000  |       3 |      1500 |      23.73 |            0    |               0    |           0   |                  0    |                   0    |
| 1001-1500 |       3 |      1500 |      70    |            0    |              46.4  |          46.4 |                 66.29 |                   0    |
| 1501-2000 |       3 |      1060 |     100    |            0    |             100    |         100   |                100    |                 nan    |
| 2001-end  |       1 |       468 |     100    |            0    |             100    |         100   |                100    |                 nan    |

## Causes of findings by cycle band (charges)

| category     | cause                                           |   1-100 |   101-500 |   501-1000 |   1001-1500 |   1501-2000 |   2001-end |   total |
|:-------------|:------------------------------------------------|--------:|----------:|-----------:|------------:|------------:|-----------:|--------:|
| deviation    | undeclared derating step before the planned end |       1 |         0 |          0 |           0 |           0 |          0 |       1 |
| insufficient | verdict after the voltage limit                 |       2 |         0 |          0 |         696 |        1060 |        468 |    2226 |

## Per cell

|   cell | policy     | flags   |   charges |   vlim_pct |   deviation |   insufficient |   cut_cycles | top_cause                       |
|-------:|:-----------|:--------|----------:|-----------:|------------:|---------------:|-------------:|:--------------------------------|
|     43 | 5C(78%)-1C | no_T    |      2468 |       74.2 |           0 |           1335 |            0 | verdict after the voltage limit |
|     49 | 5C(78%)-1C | no_T    |      1875 |       26.9 |           0 |            401 |            0 | verdict after the voltage limit |
|     51 | 5C(78%)-1C | no_T    |      1685 |       36   |           1 |            490 |            0 | verdict after the voltage limit |

