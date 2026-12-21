# Mechanisms of the adv violations (experiments/viol_mech.py)

First failing clause of the permissive reading at its first failing grid point j. Columns of the csv files: results/viol_mech_attia.csv, results/viol_mech_severson.csv (held raw sample, its neighbours, band, admitted levels, guard flags, raw samples in [j - T_P, j]).

## Attia batch9, Q_SRC=int (40 violated charges)

| mech                                                         |   charges |
|:-------------------------------------------------------------|----------:|
| partial dip at a switch                                      |        31 |
| partial dip at a switch outside the band (q within 5 % of S) |         7 |
| other in-band                                                |         1 |
| voltage-limit related: current rise at the limit (mon)       |         1 |

### The same charges with the throughput from the cycler counter (Q_SRC=qc): verdict and median q of the first violation

| mech                                                         |   charges |   qc_viol |   q_int_med |   q_qc_med |
|:-------------------------------------------------------------|----------:|----------:|------------:|-----------:|
| other in-band                                                |         1 |         1 |       60.68 |      60.01 |
| partial dip at a switch                                      |        31 |        31 |       60.06 |      60    |
| partial dip at a switch outside the band (q within 5 % of S) |         7 |         7 |       62.02 |      60    |
| voltage-limit related: current rise at the limit (mon)       |         1 |         0 |       22.71 |     nan    |

### lev violations: band and admitted set at j

|                                                                               |   charges |
|:------------------------------------------------------------------------------|----------:|
| ('other in-band', 'S=60')                                                     |         1 |
| ('partial dip at a switch', 'S=20')                                           |         9 |
| ('partial dip at a switch', 'S=40')                                           |         6 |
| ('partial dip at a switch', 'S=60')                                           |        16 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'near S=40') |         3 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'near S=60') |         4 |

### lev violations: why the ramp exemption R does not apply at j (G is false and t >= T_R by construction)

|                                                                                                                             |   charges |
|:----------------------------------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'held raw sample falling (below the previous raw sample)')                                                |         1 |
| ('partial dip at a switch', 'held raw sample falling (below the previous raw sample)')                                      |        31 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'held raw sample falling (below the previous raw sample)') |         7 |

### lev violations: precise context at j (rising_raw = the held raw sample is not below its predecessor raw sample and exceeds the smallest raw current of the last T_R s by 0.2C, i.e. R evaluated on raw samples; limit episode in the window = L+ at one of the grid points j - T_P .. j - 1, whose lev margins enter O[0,T_P] although the guard exempted them)

|                                                                                                                                         |   charges |
|:----------------------------------------------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'not rising on raw samples; window reaches back into a limit episode')                                                |         1 |
| ('partial dip at a switch', 'not rising on raw samples; window reaches back into a limit episode')                                      |        31 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'not rising on raw samples; window reaches back into a limit episode') |         7 |

### lev violations: raw samples inside [j - T_P, j] (two-sample rule: >= 2 needed)

|                                                                     |   charges |
|:--------------------------------------------------------------------|----------:|
| ('other in-band', 3)                                                |         1 |
| ('partial dip at a switch', 2)                                      |         3 |
| ('partial dip at a switch', 3)                                      |        28 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 3) |         7 |

### lev violations: held sample age at j (s) and gap to the next raw sample

|                          |   other in-band |   partial dip at a switch |   partial dip at a switch outside the band (q within 5 % of S) |
|:-------------------------|----------------:|--------------------------:|---------------------------------------------------------------:|
| ('age', 'count')         |            1    |                     31    |                                                           7    |
| ('age', 'mean')          |            0.08 |                      0.06 |                                                           0.09 |
| ('age', 'std')           |          nan    |                      0.04 |                                                           0.06 |
| ('age', 'min')           |            0.08 |                      0    |                                                           0.02 |
| ('age', '25%')           |            0.08 |                      0.03 |                                                           0.05 |
| ('age', '50%')           |            0.08 |                      0.05 |                                                           0.09 |
| ('age', '75%')           |            0.08 |                      0.08 |                                                           0.14 |
| ('age', 'max')           |            0.08 |                      0.15 |                                                           0.16 |
| ('raw_dt_next', 'count') |            1    |                     31    |                                                           7    |
| ('raw_dt_next', 'mean')  |            0.08 |                      0.11 |                                                           0.13 |
| ('raw_dt_next', 'std')   |          nan    |                      0.04 |                                                           0.04 |
| ('raw_dt_next', 'min')   |            0.08 |                      0.06 |                                                           0.08 |
| ('raw_dt_next', '25%')   |            0.08 |                      0.09 |                                                           0.1  |
| ('raw_dt_next', '50%')   |            0.08 |                      0.1  |                                                           0.13 |
| ('raw_dt_next', '75%')   |            0.08 |                      0.14 |                                                           0.16 |
| ('raw_dt_next', 'max')   |            0.08 |                      0.23 |                                                           0.18 |
| ('I', 'count')           |            1    |                     31    |                                                           7    |
| ('I', 'mean')            |            1.48 |                      0.78 |                                                           0.81 |
| ('I', 'std')             |          nan    |                      0.73 |                                                           0.69 |
| ('I', 'min')             |            1.48 |                      0.07 |                                                           0.06 |
| ('I', '25%')             |            1.48 |                      0.12 |                                                           0.09 |
| ('I', '50%')             |            1.48 |                      0.2  |                                                           1.2  |
| ('I', '75%')             |            1.48 |                      1.52 |                                                           1.38 |
| ('I', 'max')             |            1.48 |                      1.92 |                                                           1.49 |
| ('q', 'count')           |            1    |                     31    |                                                           7    |
| ('q', 'mean')            |           60.68 |                     44.91 |                                                          54.01 |
| ('q', 'std')             |          nan    |                     17.75 |                                                          10.52 |
| ('q', 'min')             |           60.68 |                     20.04 |                                                          42.5  |
| ('q', '25%')             |           60.68 |                     20.74 |                                                          42.9  |
| ('q', '50%')             |           60.68 |                     60.06 |                                                          62.02 |
| ('q', '75%')             |           60.68 |                     60.26 |                                                          62.22 |
| ('q', 'max')             |           60.68 |                     61.72 |                                                          63.28 |

### Examples (first 12 partial dips)

|   cell |   cycle |      q |     I | band   | admitted    | raw_I_prev2    | raw_I_next3    |   age |   raw_dt_next | trigger                                                 |
|-------:|--------:|-------:|------:|:-------|:------------|:---------------|:---------------|------:|--------------:|:--------------------------------------------------------|
|      1 |     675 | 60.167 | 1.573 | S=60   | 5.6/4.755/0 | 5.17,5.16,1.57 | 2.29,3.00,3.67 |  0.01 |          0.08 | held raw sample falling (below the previous raw sample) |
|      1 |     741 | 60.316 | 1.525 | S=60   | 5.6/4.755/0 | 4.48,4.47,1.52 | 2.38,3.14,4.00 |  0.04 |          0.1  | held raw sample falling (below the previous raw sample) |
|      2 |     712 | 60.273 | 1.52  | S=60   | 5.6/4.755/0 | 5.17,5.17,1.52 | 2.28,2.90,3.52 |  0.05 |          0.09 | held raw sample falling (below the previous raw sample) |
|      7 |     519 | 20.735 | 1.925 | S=20   | 8/6/0       | 7.52,7.52,1.92 | 2.53,3.12,3.78 |  0.03 |          0.06 | held raw sample falling (below the previous raw sample) |
|     10 |     853 | 60.58  | 0.073 | S=60   | 5.2/4.16/0  | 4.79,4.79,0.07 | 1.13,1.87,2.54 |  0.02 |          0.14 | held raw sample falling (below the previous raw sample) |
|     15 |     671 | 20.394 | 0.092 | S=20   | 8/4.4/0     | 7.58,7.58,0.09 | 1.41,2.12,2.87 |  0.11 |          0.16 | held raw sample falling (below the previous raw sample) |
|     20 |     690 | 60.166 | 0.136 | S=60   | 5.6/4.755/0 | 5.19,5.18,0.14 | 1.00,1.95,2.56 |  0.09 |          0.1  | held raw sample falling (below the previous raw sample) |
|     20 |     710 | 60.225 | 1.424 | S=60   | 5.6/4.755/0 | 5.01,5.00,1.42 | 2.14,2.90,3.47 |  0.07 |          0.08 | held raw sample falling (below the previous raw sample) |
|     20 |     712 | 60.233 | 0.092 | S=60   | 5.6/4.755/0 | 4.98,4.97,0.09 | 1.05,1.81,2.57 |  0.07 |          0.11 | held raw sample falling (below the previous raw sample) |
|     22 |     658 | 20.217 | 0.234 | S=20   | 8/6/0       | 7.56,7.55,0.23 | 1.32,2.04,2.76 |  0.01 |          0.11 | held raw sample falling (below the previous raw sample) |
|     25 |     446 | 20.43  | 0.126 | S=20   | 8/7/0       | 7.64,7.63,0.13 | 1.33,2.03,2.80 |  0.08 |          0.1  | held raw sample falling (below the previous raw sample) |
|     26 |     453 | 40.843 | 0.203 | S=40   | 7/5.2/0     | 6.53,6.53,0.20 | 1.09,1.98,2.97 |  0.03 |          0.09 | held raw sample falling (below the previous raw sample) |

### Per cell

|                           |   other in-band |   partial dip at a switch |   partial dip at a switch outside the band (q within 5 % of S) |   voltage-limit related: current rise at the limit (mon) |
|:--------------------------|----------------:|--------------------------:|---------------------------------------------------------------:|---------------------------------------------------------:|
| (1, '3.6-6-5.6-4.755')    |               1 |                         2 |                                                              0 |                                                        0 |
| (2, '3.6-6-5.6-4.755')    |               0 |                         1 |                                                              0 |                                                        0 |
| (7, '8-6-4.8-3')          |               0 |                         1 |                                                              2 |                                                        0 |
| (9, '8-7-5.2-2.68')       |               0 |                         0 |                                                              2 |                                                        1 |
| (10, '4.8-5.2-5.2-4.16')  |               0 |                         1 |                                                              0 |                                                        0 |
| (15, '8-4.4-4.4-3.94')    |               0 |                         1 |                                                              0 |                                                        0 |
| (20, '3.6-6-5.6-4.755')   |               0 |                         3 |                                                              0 |                                                        0 |
| (22, '8-6-4.8-3')         |               0 |                         1 |                                                              0 |                                                        0 |
| (25, '8-7-5.2-2.68')      |               0 |                         1 |                                                              0 |                                                        0 |
| (26, '8-7-5.2-2.68')      |               0 |                         2 |                                                              0 |                                                        0 |
| (30, '3.6-6-5.6-4.755')   |               0 |                         1 |                                                              0 |                                                        0 |
| (31, '8-6-4.8-3')         |               0 |                         1 |                                                              0 |                                                        0 |
| (32, '7-4.8-4.8-3.652')   |               0 |                         1 |                                                              0 |                                                        0 |
| (33, '8-7-5.2-2.68')      |               0 |                         1 |                                                              3 |                                                        0 |
| (35, '4.8-5.2-5.2-4.16')  |               0 |                         2 |                                                              0 |                                                        0 |
| (36, '8-7-5.2-2.68')      |               0 |                         7 |                                                              0 |                                                        0 |
| (39, '8-4.4-4.4-3.94')    |               0 |                         3 |                                                              0 |                                                        0 |
| (40, '4.4-5.6-5.2-4.252') |               0 |                         1 |                                                              0 |                                                        0 |
| (43, '4.4-5.6-5.2-4.252') |               0 |                         1 |                                                              0 |                                                        0 |

## Severson, adv violations rated protective (consensus 2) in the adjudication (25 charges)

|                                                        |   charges |
|:-------------------------------------------------------|----------:|
| ('lev', 'not violated on rerun')                       |        14 |
| ('lev', 'other in-band')                               |         1 |
| ('lev', 'partial dip at a switch')                     |         2 |
| ('lev', 'voltage-limit related: over-voltage (volt)')  |         1 |
| ('volt', 'voltage-limit related: over-voltage (volt)') |         7 |

### lev: trigger at j

|                                                                                        |   charges |
|:---------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'other (flat held value)')                                           |         1 |
| ('partial dip at a switch', 'held raw sample falling (below the previous raw sample)') |         2 |

|                                                                                                    |   charges |
|:---------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'not rising on raw samples; no limit episode in the window')                     |         1 |
| ('partial dip at a switch', 'not rising on raw samples; window reaches back into a limit episode') |         2 |

### lev rows

| ID   | batch      |   cell | policy          |   cycle |      q |     I | band   | admitted   | raw_I_prev2    | raw_I_next3    |   age |   raws_in_window | trigger                                                 | context                                                             | mech                    | A_cause                                        |
|:-----|:-----------|-------:|:----------------|--------:|-------:|------:|:-------|:-----------|:---------------|:---------------|------:|-----------------:|:--------------------------------------------------------|:--------------------------------------------------------------------|:------------------------|:-----------------------------------------------|
| R007 | 2017-06-30 |     29 | 4.9C(69%)-4.25C |     387 | 69.066 | 0.085 | S=69   | 4.9/4.25/0 | 4.42,4.42,0.08 | 1.69,3.14,4.25 |  0.02 |                3 | held raw sample falling (below the previous raw sample) | not rising on raw samples; window reaches back into a limit episode | partial dip at a switch | lower plateau after 3.599 V then taper         |
| R121 | 2017-06-30 |     41 | 5.6C(65%)-3C    |     446 | 64.682 | 0.558 | S=65   | 5.6/3/0    | 0.17,0.56,0.56 | 0.71,0.71,0.72 |  1    |                2 | other (flat held value)                                 | not rising on raw samples; no limit episode in the window           | other in-band           | C2 ramps below 3C at 3.51 V; overshoot 3.624 V |
| R147 | 2018-04-12 |     22 | 5.9C(60%)-3.1C  |     968 | 60.196 | 0.091 | S=60   | 5.9/3.1/0  | 4.79,4.79,0.09 | 1.05,1.86,2.48 |  0.01 |                3 | held raw sample falling (below the previous raw sample) | not rising on raw samples; window reaches back into a limit episode | partial dip at a switch | tapers only while voltage at 3.600 V           |
