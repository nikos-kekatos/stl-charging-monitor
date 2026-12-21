# R3 analyses (experiments/r3_analyses.py, from results/s3_band.csv.gz)

## N1: conclusive verdicts (viol, or sat/vac as in s3_band.cls) that are reversed or moved to inconclusive

| monitor | perturbation | charges | conclusive | reversed | to inc | changed (reversed + to inc) |
|---|---|---|---|---|---|---|
| band | noise | unedited | 753 | 3 (0.4 %) | 110 (14.6 %) | 113 (15.0 %) |
| band | noise | edited | 3435 | 6 (0.2 %) | 345 (10.0 %) | 351 (10.2 %) |
| band | ds2 | unedited | 502 | 0 (0.0 %) | 5 (1.0 %) | 5 (1.0 %) |
| band | ds2 | edited | 2290 | 22 (1.0 %) | 535 (23.4 %) | 557 (24.3 %) |
| band | ds5 | unedited | 251 | 62 (24.7 %) | 19 (7.6 %) | 81 (32.3 %) |
| band | ds5 | edited | 1145 | 178 (15.5 %) | 186 (16.2 %) | 364 (31.8 %) |
| tau_only | noise | unedited | 807 | 41 (5.1 %) | 48 (5.9 %) | 89 (11.0 %) |
| tau_only | noise | edited | 8361 | 173 (2.1 %) | 321 (3.8 %) | 494 (5.9 %) |
| tau_only | ds2 | unedited | 538 | 6 (1.1 %) | 2 (0.4 %) | 8 (1.5 %) |
| tau_only | ds2 | edited | 5574 | 775 (13.9 %) | 56 (1.0 %) | 831 (14.9 %) |
| tau_only | ds5 | unedited | 269 | 68 (25.3 %) | 1 (0.4 %) | 69 (25.7 %) |
| tau_only | ds5 | edited | 2787 | 883 (31.7 %) | 38 (1.4 %) | 921 (33.0 %) |
| thr_only | noise | unedited | 756 | 12 (1.6 %) | 50 (6.6 %) | 62 (8.2 %) |
| thr_only | noise | edited | 12435 | 1499 (12.1 %) | 336 (2.7 %) | 1835 (14.8 %) |
| thr_only | ds2 | unedited | 504 | 0 (0.0 %) | 3 (0.6 %) | 3 (0.6 %) |
| thr_only | ds2 | edited | 8290 | 850 (10.3 %) | 53 (0.6 %) | 903 (10.9 %) |
| thr_only | ds5 | unedited | 252 | 63 (25.0 %) | 3 (1.2 %) | 66 (26.2 %) |
| thr_only | ds5 | edited | 4145 | 1166 (28.1 %) | 93 (2.2 %) | 1259 (30.4 %) |
| hyst_only | noise | unedited | 801 | 56 (7.0 %) | 0 (0.0 %) | 56 (7.0 %) |
| hyst_only | noise | edited | 12786 | 1768 (13.8 %) | 0 (0.0 %) | 1768 (13.8 %) |
| hyst_only | ds2 | unedited | 534 | 6 (1.1 %) | 0 (0.0 %) | 6 (1.1 %) |
| hyst_only | ds2 | edited | 8524 | 897 (10.5 %) | 1 (0.0 %) | 898 (10.5 %) |
| hyst_only | ds5 | unedited | 267 | 66 (24.7 %) | 0 (0.0 %) | 66 (24.7 %) |
| hyst_only | ds5 | edited | 4262 | 1208 (28.3 %) | 0 (0.0 %) | 1208 (28.3 %) |
| rules_only | noise | unedited | 804 | 24 (3.0 %) | 32 (4.0 %) | 56 (7.0 %) |
| rules_only | noise | edited | 8307 | 364 (4.4 %) | 1077 (13.0 %) | 1441 (17.3 %) |
| rules_only | ds2 | unedited | 536 | 4 (0.7 %) | 1 (0.2 %) | 5 (0.9 %) |
| rules_only | ds2 | edited | 5538 | 123 (2.2 %) | 813 (14.7 %) | 936 (16.9 %) |
| rules_only | ds5 | unedited | 268 | 67 (25.0 %) | 15 (5.6 %) | 82 (30.6 %) |
| rules_only | ds5 | edited | 2769 | 516 (18.6 %) | 339 (12.2 %) | 855 (30.9 %) |
| two_valued | noise | unedited | 807 | 56 (6.9 %) | 0 (0.0 %) | 56 (6.9 %) |
| two_valued | noise | edited | 12840 | 1768 (13.8 %) | 0 (0.0 %) | 1768 (13.8 %) |
| two_valued | ds2 | unedited | 538 | 6 (1.1 %) | 0 (0.0 %) | 6 (1.1 %) |
| two_valued | ds2 | edited | 8560 | 897 (10.5 %) | 0 (0.0 %) | 897 (10.5 %) |
| two_valued | ds5 | unedited | 269 | 68 (25.3 %) | 0 (0.0 %) | 68 (25.3 %) |
| two_valued | ds5 | edited | 4280 | 1226 (28.6 %) | 0 (0.0 %) | 1226 (28.6 %) |
| single | noise | unedited | 804 | 753 (93.7 %) | 0 (0.0 %) | 753 (93.7 %) |
| single | noise | edited | 8307 | 4242 (51.1 %) | 0 (0.0 %) | 4242 (51.1 %) |
| single | ds2 | unedited | 536 | 4 (0.7 %) | 1 (0.2 %) | 5 (0.9 %) |
| single | ds2 | edited | 5538 | 123 (2.2 %) | 813 (14.7 %) | 936 (16.9 %) |
| single | ds5 | unedited | 268 | 67 (25.0 %) | 15 (5.6 %) | 82 (30.6 %) |
| single | ds5 | edited | 2769 | 516 (18.6 %) | 339 (12.2 %) | 855 (30.9 %) |

Matched (noise, edited charges that the band decides): two-valued conclusive 3435, reversed 111 (3.2 %)

Matched (ds2, edited charges that the band decides): two-valued conclusive 2290, reversed 44 (1.9 %)

Matched (ds5, edited charges that the band decides): two-valued conclusive 1145, reversed 202 (17.6 %)

## F10: T_R = 4 s by batch (results/s6/base.csv.gz vs T_R_lo.csv.gz)

| batch | charges | vacuous at T_R = 4 s | changed |
|---|---|---|---|
| 2017-05-12 | 3328 | 61.2 % | 61.2 % |
| 2017-06-30 | 2042 | 52.1 % | 47.8 % |
| 2018-04-12 | 3398 | 97.1 % | 96.8 % |
| all | 8768 | 73.0 % | 71.86 % |
