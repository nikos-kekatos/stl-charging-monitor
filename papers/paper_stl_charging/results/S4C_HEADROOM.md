# S4c: headroom baseline, tightness, precision at recall 1 (experiments/s4c_headroom.py; steelman r1 MAJOR 4)

87639 predicted charges (cycles > 25, 120 cells), 31930 limited, 144 first episodes; base rate 0.3643; h missing (fewer than 10 previous cycles with a fast step) 0.

Headroom flag matched to the enclosure's flag rate 0.7697: threshold 3.5609 V, d = 38.6 mV below V_S.

|                  |   flag_rate |   recall_limited |   precision |   first_recall |   first_hits |   nonlimited_flag |
|:-----------------|------------:|-----------------:|------------:|---------------:|-------------:|------------------:|
| reach            |      0.7697 |           1      |      0.4734 |         1      |          144 |            0.6377 |
| headroom_matched |      0.7697 |           1      |      0.4733 |         1      |          144 |            0.6378 |
| persist          |      0.3632 |           0.9718 |      0.975  |         0      |            0 |            0.0143 |
| point            |      0.1203 |           0.2849 |      0.8629 |         0.1736 |           25 |            0.0259 |

## Headroom at fixed d

|       |   flag_rate |   recall_limited |   precision |   first_recall |   first_hits |   nonlimited_flag |
|:------|------------:|-----------------:|------------:|---------------:|-------------:|------------------:|
| 5 mV  |      0.4284 |           0.9998 |      0.8502 |         0.9514 |          137 |            0.101  |
| 10 mV |      0.4714 |           1      |      0.7729 |         1      |          144 |            0.1684 |
| 20 mV |      0.5582 |           1      |      0.6527 |         1      |          144 |            0.3049 |
| 30 mV |      0.6623 |           1      |      0.5501 |         1      |          144 |            0.4688 |
| 50 mV |      0.8855 |           1      |      0.4114 |         1      |          144 |            0.8199 |

## Precision when every first episode is flagged (threshold = smallest score among the first episodes)

|           |   threshold |   flag_rate |   precision |
|:----------|------------:|------------:|------------:|
| s_reach   |        5    |      0.6782 |      0.5372 |
| s_persist |        0    |      1      |      0.3643 |
| s_point   |        0    |      1      |      0.3643 |
| s_head    |        3.59 |      0.4667 |      0.7807 |

## AUROC, limited vs not, 95 % interval from 1,000 bootstrap resamples of cells

|           |   est |    lo |    hi |
|:----------|------:|------:|------:|
| s_reach   | 0.814 | 0.769 | 0.857 |
| s_persist | 0.979 | 0.968 | 0.988 |
| s_point   | 0.63  | 0.597 | 0.666 |
| s_head    | 0.993 | 0.989 | 0.997 |

headroom minus enclosure: {'est': np.float64(0.1792092557924696), 'lo': 0.1367405248271835, 'hi': 0.22352065843742475}

## Tightness: q_lim - q_lo on limited charges, percentage points (neg_share: q_lo above q_lim + 1)

| band     |     n |   median |    p90 |   neg_share |
|:---------|------:|---------:|-------:|------------:|
| 1001-end |  1908 |   11.515 | 26.913 |           0 |
| 101-200  |  2084 |   13.678 | 16.486 |           0 |
| 201-400  |  8489 |   12.943 | 21.559 |           0 |
| 26-100   |  1066 |   14.964 | 17.327 |           0 |
| 401-700  | 10810 |   12.622 | 36.085 |           0 |
| 701-1000 |  7573 |   13.032 | 43.499 |           0 |
| all      | 31930 |   13.014 | 33.679 |           0 |
