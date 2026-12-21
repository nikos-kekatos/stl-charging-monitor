# Declared-protocol categories on the HUST batch (Ma et al. 2022) (experiments/attia_monitor.py)

data: data/processed_hust; features: data/processed_hust/hust_features.csv; cells 77; switch points [()] %, 1C tail from 78 %; flags (non-default env): {'END_FAST': '78', 'FAULT_TAIL': '1', 'VMAX_CV': '3.596'}

Cycles 1..cycle_life of each cell. finding = deviation or insufficient evidence (gaps included); vlim = charge with a voltage-limited fast step.

cells with equal adjacent levels (merged into one declared step): 0 []
cells with an unobservable switch (alternatives): 0 []

## Cycles 1-100

| category     | cause                                           |   cells |   cycles |
|:-------------|:------------------------------------------------|--------:|---------:|
| deviation    | undeclared derating step before the planned end |       1 |        1 |
| insufficient | verdict after the voltage limit                 |       2 |        2 |
| taper        | voltage-limited fast step                       |       2 |        8 |

## Whole life, all cells

| cycles    |   cells |   charges |   vlim_pct |   deviation_pct |   insufficient_pct |   finding_pct |   finding_pct_in_vlim |   finding_pct_not_vlim |
|:----------|--------:|----------:|-----------:|----------------:|-------------------:|--------------:|----------------------:|-----------------------:|
| 1-100     |      77 |      7700 |       0.13 |            0.01 |               0.03 |          0.04 |                 20    |                   0.01 |
| 101-500   |      77 |     30800 |       0.1  |            0    |               0    |          0    |                  0    |                   0    |
| 501-1000  |      77 |     38500 |      15.89 |            0    |               5.98 |          5.98 |                 37.66 |                   0    |
| 1001-1500 |      77 |     36633 |      57.51 |            0    |              41.46 |         41.46 |                 72.1  |                   0    |
| 1501-2000 |      62 |     23460 |      89.88 |            0    |              78.26 |         78.26 |                 87.07 |                   0    |
| 2001-end  |      29 |      9029 |     100    |            0    |             100    |        100    |                100    |                 nan    |

## Causes of findings by cycle band (charges)

| category     | cause                                           |   1-100 |   101-500 |   501-1000 |   1001-1500 |   1501-2000 |   2001-end |   total |
|:-------------|:------------------------------------------------|--------:|----------:|-----------:|------------:|------------:|-----------:|--------:|
| deviation    | undeclared derating step before the planned end |       1 |         0 |          0 |           0 |           0 |          0 |       1 |
| insufficient | verdict after the voltage limit                 |       2 |         0 |       2304 |       15189 |       18360 |       9029 |   44884 |

## Per cell

|   cell | policy     | flags   |   charges |   vlim_pct |   deviation |   insufficient |   cut_cycles | top_cause                       |
|-------:|:-----------|:--------|----------:|-----------:|------------:|---------------:|-------------:|:--------------------------------|
|      0 | 5C(78%)-1C | no_T    |      1504 |       53   |           0 |            642 |            0 | verdict after the voltage limit |
|      1 | 5C(78%)-1C | no_T    |      2678 |       59.8 |           0 |           1281 |            0 | verdict after the voltage limit |
|      2 | 5C(78%)-1C | no_T    |      1858 |       38.3 |           0 |            516 |            0 | verdict after the voltage limit |
|      3 | 5C(78%)-1C | no_T    |      1500 |       32   |           0 |            356 |            0 | verdict after the voltage limit |
|      4 | 5C(78%)-1C | no_T    |      1971 |       74.7 |           0 |            996 |            0 | verdict after the voltage limit |
|      5 | 5C(78%)-1C | no_T    |      1143 |       58.4 |           0 |            531 |            0 | verdict after the voltage limit |
|      6 | 5C(78%)-1C | no_T    |      1678 |       46.8 |           0 |            632 |            0 | verdict after the voltage limit |
|      7 | 5C(78%)-1C | no_T    |      2285 |       54.3 |           0 |            985 |            0 | verdict after the voltage limit |
|      8 | 5C(78%)-1C | no_T    |      2651 |       37.2 |           0 |            735 |            0 | verdict after the voltage limit |
|      9 | 5C(78%)-1C | no_T    |      1751 |       34.3 |           0 |            466 |            0 | verdict after the voltage limit |
|     10 | 5C(78%)-1C | no_T    |      1499 |       49.6 |           0 |            607 |            0 | verdict after the voltage limit |
|     11 | 5C(78%)-1C | no_T    |      1386 |       62.3 |           0 |            627 |            0 | verdict after the voltage limit |
|     12 | 5C(78%)-1C | no_T    |      1572 |       26.8 |           0 |            306 |            0 | verdict after the voltage limit |
|     13 | 5C(78%)-1C | no_T    |      2202 |       31.1 |           0 |            489 |            0 | verdict after the voltage limit |
|     14 | 5C(78%)-1C | no_T    |      1481 |       27.5 |           0 |            311 |            0 | verdict after the voltage limit |
|     15 | 5C(78%)-1C | no_T    |      1938 |       23.7 |           0 |            345 |            0 | verdict after the voltage limit |
|     16 | 5C(78%)-1C | no_T    |      2283 |       28.4 |           0 |            481 |            0 | verdict after the voltage limit |
|     17 | 5C(78%)-1C | no_T    |      1649 |       20.6 |           0 |            238 |            0 | verdict after the voltage limit |
|     18 | 5C(78%)-1C | no_T    |      1766 |       31.8 |           0 |            428 |            0 | verdict after the voltage limit |
|     19 | 5C(78%)-1C | no_T    |      2657 |       37.3 |           0 |            816 |            0 | verdict after the voltage limit |
|     20 | 5C(78%)-1C | no_T    |      2491 |       27.7 |           0 |            528 |            0 | verdict after the voltage limit |
|     21 | 5C(78%)-1C | no_T    |      2479 |       32.4 |           0 |            629 |            0 | verdict after the voltage limit |
|     22 | 5C(78%)-1C | no_T    |      2342 |       22.3 |           0 |            372 |            0 | verdict after the voltage limit |
|     23 | 5C(78%)-1C | no_T    |      2217 |       14.9 |           0 |            222 |            0 | verdict after the voltage limit |
|     24 | 5C(78%)-1C | no_T    |      1782 |       29   |           0 |            423 |            0 | verdict after the voltage limit |
|     25 | 5C(78%)-1C | no_T    |      1142 |       41   |           0 |            387 |            0 | verdict after the voltage limit |
|     26 | 5C(78%)-1C | no_T    |      1491 |       39.3 |           0 |            479 |            0 | verdict after the voltage limit |
|     27 | 5C(78%)-1C | no_T    |      1561 |       36.3 |           0 |            464 |            0 | verdict after the voltage limit |
|     28 | 5C(78%)-1C | no_T    |      1380 |       36.3 |           0 |            405 |            0 | verdict after the voltage limit |
|     29 | 5C(78%)-1C | no_T    |      2216 |       51   |           0 |            935 |            0 | verdict after the voltage limit |
|     30 | 5C(78%)-1C | no_T    |      1706 |       30.4 |           0 |            408 |            0 | verdict after the voltage limit |
|     31 | 5C(78%)-1C | no_T    |      2507 |       64.9 |           0 |           1317 |            0 | verdict after the voltage limit |
|     32 | 5C(78%)-1C | no_T    |      1926 |       34.4 |           0 |            504 |            0 | verdict after the voltage limit |
|     33 | 5C(78%)-1C | no_T    |      2689 |       61.8 |           0 |           1293 |            0 | verdict after the voltage limit |
|     34 | 5C(78%)-1C | no_T    |      1962 |       60.8 |           0 |            984 |            0 | verdict after the voltage limit |
|     35 | 5C(78%)-1C | no_T    |      1583 |       58.7 |           0 |            717 |            0 | verdict after the voltage limit |
|     36 | 5C(78%)-1C | no_T    |      2460 |       63.5 |           0 |           1256 |            0 | verdict after the voltage limit |
|     37 | 5C(78%)-1C | no_T    |      1448 |       45.2 |           0 |            520 |            0 | verdict after the voltage limit |
|     38 | 5C(78%)-1C | no_T    |      1609 |       59.4 |           0 |            803 |            0 | verdict after the voltage limit |
|     39 | 5C(78%)-1C | no_T    |      1908 |       47   |           0 |            695 |            0 | verdict after the voltage limit |
|     40 | 5C(78%)-1C | no_T    |      1804 |       33.4 |           0 |            463 |            0 | verdict after the voltage limit |
|     41 | 5C(78%)-1C | no_T    |      1717 |       47.4 |           0 |            654 |            0 | verdict after the voltage limit |
|     42 | 5C(78%)-1C | no_T    |      2178 |       68.2 |           0 |           1163 |            0 | verdict after the voltage limit |
|     43 | 5C(78%)-1C | no_T    |      2468 |       74.2 |           0 |           1335 |            0 | verdict after the voltage limit |
|     44 | 5C(78%)-1C | no_T    |      2450 |       46.3 |           0 |            895 |            0 | verdict after the voltage limit |
|     45 | 5C(78%)-1C | no_T    |      1690 |       28.6 |           0 |            386 |            0 | verdict after the voltage limit |
|     46 | 5C(78%)-1C | no_T    |      2030 |       11.3 |           0 |            145 |            0 | verdict after the voltage limit |
|     47 | 5C(78%)-1C | no_T    |      1295 |       44.2 |           0 |            473 |            0 | verdict after the voltage limit |
|     48 | 5C(78%)-1C | no_T    |      1393 |       43.8 |           0 |            511 |            0 | verdict after the voltage limit |
|     49 | 5C(78%)-1C | no_T    |      1875 |       26.9 |           0 |            401 |            0 | verdict after the voltage limit |
|     50 | 5C(78%)-1C | no_T    |      1419 |       37.6 |           0 |            435 |            0 | verdict after the voltage limit |
|     51 | 5C(78%)-1C | no_T    |      1685 |       36   |           1 |            490 |            0 | verdict after the voltage limit |
|     52 | 5C(78%)-1C | no_T    |      1938 |       34.4 |           0 |            539 |            0 | verdict after the voltage limit |
|     53 | 5C(78%)-1C | no_T    |      1308 |       44.1 |           0 |            476 |            0 | verdict after the voltage limit |
|     54 | 5C(78%)-1C | no_T    |      2041 |       48.8 |           0 |            782 |            0 | verdict after the voltage limit |
|     55 | 5C(78%)-1C | no_T    |      2290 |       33.4 |           0 |            591 |            0 | verdict after the voltage limit |
|     56 | 5C(78%)-1C | no_T    |      1885 |       39.9 |           0 |            595 |            0 | verdict after the voltage limit |
|     57 | 5C(78%)-1C | no_T    |      1348 |       46.6 |           0 |            523 |            0 | verdict after the voltage limit |
|     58 | 5C(78%)-1C | no_T    |      2365 |       50.9 |           0 |            985 |            0 | verdict after the voltage limit |
|     59 | 5C(78%)-1C | no_T    |      2047 |       52.5 |           0 |            890 |            0 | verdict after the voltage limit |
|     60 | 5C(78%)-1C | no_T    |      1679 |       30.3 |           0 |            388 |            0 | verdict after the voltage limit |
|     61 | 5C(78%)-1C | no_T    |      2057 |       17.9 |           0 |            262 |            0 | verdict after the voltage limit |
|     62 | 5C(78%)-1C | no_T    |      2143 |       31   |           0 |            541 |            0 | verdict after the voltage limit |
|     63 | 5C(78%)-1C | no_T    |      1905 |       24.9 |           0 |            366 |            0 | verdict after the voltage limit |
|     64 | 5C(78%)-1C | no_T    |      1975 |       22.4 |           0 |            320 |            0 | verdict after the voltage limit |
|     65 | 5C(78%)-1C | no_T    |      2168 |       26.8 |           0 |            429 |            0 | verdict after the voltage limit |
|     66 | 5C(78%)-1C | no_T    |      1742 |       21.9 |           0 |            271 |            0 | verdict after the voltage limit |
|     67 | 5C(78%)-1C | no_T    |      2012 |       24.3 |           0 |            378 |            0 | verdict after the voltage limit |
|     68 | 5C(78%)-1C | no_T    |      2308 |       32.8 |           0 |            599 |            0 | verdict after the voltage limit |
|     69 | 5C(78%)-1C | no_T    |      1702 |       31.8 |           0 |            426 |            0 | verdict after the voltage limit |
|     70 | 5C(78%)-1C | no_T    |      1697 |       16.8 |           0 |            203 |            0 | verdict after the voltage limit |
|     71 | 5C(78%)-1C | no_T    |      1848 |       22   |           0 |            317 |            0 | verdict after the voltage limit |
|     72 | 5C(78%)-1C | no_T    |      1811 |       27.4 |           0 |            393 |            0 | verdict after the voltage limit |
|     73 | 5C(78%)-1C | no_T    |      2030 |       27   |           0 |            416 |            0 | verdict after the voltage limit |
|     74 | 5C(78%)-1C | no_T    |      2285 |       41.5 |           0 |            801 |            0 | verdict after the voltage limit |
|     75 | 5C(78%)-1C | no_T    |      1783 |       32.8 |           0 |            457 |            0 | verdict after the voltage limit |
|     76 | 5C(78%)-1C | no_T    |      1400 |       39.7 |           0 |            456 |            0 | verdict after the voltage limit |

