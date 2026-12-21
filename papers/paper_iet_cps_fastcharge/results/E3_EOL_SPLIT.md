# E3 split by voltage-limited fast step (experiments/e3_eol_split.py)

| cycles   |   charges_vlim |   verdict_pct_vlim |   charges_no_vlim |   verdict_pct_no_vlim |   verdicts_no_vlim |
|:---------|---------------:|-------------------:|------------------:|----------------------:|-------------------:|
| 1-100    |           1577 |               0.82 |             10323 |                  0.29 |                 30 |
| 101-200  |           2702 |              25.94 |              9167 |                  3.32 |                304 |
| 201-400  |           9731 |              39.06 |             13754 |                  1.2  |                165 |
| 401-700  |          13526 |              41.65 |             12959 |                  0.96 |                125 |
| 701-1000 |           8989 |              27.4  |              3645 |                  0.33 |                 12 |
| 1001-end |           2322 |              11.97 |              1383 |                  0    |                  0 |

cycles > 100, other cells: verdict share 34.55 % with a voltage-limited fast step (37270 charges), 1.48 % without (40908 charges)
