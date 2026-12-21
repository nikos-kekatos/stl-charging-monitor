# Mechanisms of the adv violations (experiments/viol_mech.py)

First failing clause of the permissive reading at its first failing grid point j. Columns of the csv files: results/viol_mech_attia.csv, results/viol_mech_severson.csv (held raw sample, its neighbours, band, admitted levels, guard flags, raw samples in [j - T_P, j]).

## Attia batch9, Q_SRC=int (539 violated charges)

| mech                                                         |   charges |
|:-------------------------------------------------------------|----------:|
| partial dip at a switch                                      |       490 |
| partial dip at a switch outside the band (q within 5 % of S) |        37 |
| other in-band                                                |         7 |
| voltage-limit related (lev near a limit episode)             |         4 |
| voltage-limit related: current rise at the limit (mon)       |         1 |

### The same charges with the throughput from the cycler counter (Q_SRC=qc): verdict and median q of the first violation

| mech                                                         |   charges |   qc_viol |   q_int_med |   q_qc_med |
|:-------------------------------------------------------------|----------:|----------:|------------:|-----------:|
| other in-band                                                |         7 |         7 |       60.44 |      60    |
| partial dip at a switch                                      |       490 |       490 |       60.08 |      60    |
| partial dip at a switch outside the band (q within 5 % of S) |        37 |        37 |       43.31 |      40.02 |
| voltage-limit related (lev near a limit episode)             |         4 |         4 |       65.28 |      60    |
| voltage-limit related: current rise at the limit (mon)       |         1 |         1 |       22.71 |      60    |

### lev violations: band and admitted set at j

|                                                                               |   charges |
|:------------------------------------------------------------------------------|----------:|
| ('other in-band', 'S=60')                                                     |         7 |
| ('partial dip at a switch', 'S=20')                                           |        95 |
| ('partial dip at a switch', 'S=40')                                           |       118 |
| ('partial dip at a switch', 'S=60')                                           |       277 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'near S=40') |        20 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'near S=60') |        17 |
| ('voltage-limit related (lev near a limit episode)', 'none')                  |         4 |

### lev violations: why the ramp exemption R does not apply at j (G is false and t >= T_R by construction)

|                                                                                                                             |   charges |
|:----------------------------------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'held raw sample falling (below the previous raw sample)')                                                |         1 |
| ('other in-band', 'other (flat held value)')                                                                                |         6 |
| ('partial dip at a switch', 'held raw sample falling (below the previous raw sample)')                                      |        31 |
| ('partial dip at a switch', 'other (flat held value)')                                                                      |       459 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'held raw sample falling (below the previous raw sample)') |         5 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'other (flat held value)')                                 |        32 |
| ('voltage-limit related (lev near a limit episode)', 'other (flat held value)')                                             |         4 |

### lev violations: precise context at j (rising_raw = the held raw sample is not below its predecessor raw sample and exceeds the smallest raw current of the last T_R s by 0.2C, i.e. R evaluated on raw samples; limit episode in the window = L+ at one of the grid points j - T_P .. j - 1, whose lev margins enter O[0,T_P] although the guard exempted them)

|                                                                                                                                                      |   charges |
|:-----------------------------------------------------------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'not rising on raw samples; window reaches back into a limit episode')                                                             |         1 |
| ('other in-band', 'rising on raw samples, not on the grid; window reaches back into a limit episode')                                                |         6 |
| ('partial dip at a switch', 'not rising on raw samples; window reaches back into a limit episode')                                                   |        31 |
| ('partial dip at a switch', 'rising on raw samples, not on the grid; window reaches back into a limit episode')                                      |       459 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'not rising on raw samples; window reaches back into a limit episode')              |         5 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 'rising on raw samples, not on the grid; window reaches back into a limit episode') |        32 |
| ('voltage-limit related (lev near a limit episode)', 'rising on raw samples, not on the grid; window reaches back into a limit episode')             |         4 |

### lev violations: raw samples inside [j - T_P, j] (two-sample rule: >= 2 needed)

|                                                                     |   charges |
|:--------------------------------------------------------------------|----------:|
| ('other in-band', 3)                                                |         7 |
| ('partial dip at a switch', 2)                                      |        36 |
| ('partial dip at a switch', 3)                                      |       454 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 2) |         5 |
| ('partial dip at a switch outside the band (q within 5 % of S)', 3) |        32 |
| ('voltage-limit related (lev near a limit episode)', 3)             |         4 |

### lev violations: held sample age at j (s) and gap to the next raw sample

|                          |   other in-band |   partial dip at a switch |   partial dip at a switch outside the band (q within 5 % of S) |   voltage-limit related (lev near a limit episode) |
|:-------------------------|----------------:|--------------------------:|---------------------------------------------------------------:|---------------------------------------------------:|
| ('age', 'count')         |            7    |                    490    |                                                          37    |                                               4    |
| ('age', 'mean')          |            0.04 |                      0.09 |                                                           0.09 |                                               0.23 |
| ('age', 'std')           |            0.02 |                      0.11 |                                                           0.12 |                                               0.13 |
| ('age', 'min')           |            0.01 |                      0    |                                                           0    |                                               0.09 |
| ('age', '25%')           |            0.02 |                      0.03 |                                                           0.03 |                                               0.16 |
| ('age', '50%')           |            0.05 |                      0.05 |                                                           0.05 |                                               0.22 |
| ('age', '75%')           |            0.06 |                      0.08 |                                                           0.09 |                                               0.29 |
| ('age', 'max')           |            0.08 |                      0.72 |                                                           0.5  |                                               0.4  |
| ('raw_dt_next', 'count') |            7    |                    490    |                                                          37    |                                               4    |
| ('raw_dt_next', 'mean')  |            0.08 |                      0.82 |                                                           1.29 |                                               3.78 |
| ('raw_dt_next', 'std')   |            0.01 |                      1.71 |                                                           2.14 |                                               2.45 |
| ('raw_dt_next', 'min')   |            0.07 |                      0.04 |                                                           0.05 |                                               0.1  |
| ('raw_dt_next', '25%')   |            0.07 |                      0.08 |                                                           0.08 |                                               3.78 |
| ('raw_dt_next', '50%')   |            0.08 |                      0.09 |                                                           0.09 |                                               5    |
| ('raw_dt_next', '75%')   |            0.08 |                      0.14 |                                                           0.16 |                                               5.01 |
| ('raw_dt_next', 'max')   |            0.09 |                      5.03 |                                                           5.02 |                                               5.01 |
| ('I', 'count')           |            7    |                    490    |                                                          37    |                                               4    |
| ('I', 'mean')            |            2.44 |                      2.86 |                                                           2.17 |                                               2.38 |
| ('I', 'std')             |            0.65 |                      1.32 |                                                           1.02 |                                               0.17 |
| ('I', 'min')             |            1.48 |                      0.07 |                                                           0.09 |                                               2.12 |
| ('I', '25%')             |            1.93 |                      1.93 |                                                           1.49 |                                               2.38 |
| ('I', '50%')             |            2.81 |                      2.81 |                                                           2.08 |                                               2.47 |
| ('I', '75%')             |            2.91 |                      3.79 |                                                           2.38 |                                               2.47 |
| ('I', 'max')             |            3.14 |                      6.65 |                                                           4.52 |                                               2.47 |
| ('q', 'count')           |            7    |                    490    |                                                          37    |                                               4    |
| ('q', 'mean')            |           60.68 |                     47.92 |                                                          52.24 |                                              65.22 |
| ('q', 'std')             |            0.49 |                     15.71 |                                                          10.3  |                                               0.14 |
| ('q', 'min')             |           60.38 |                     20.04 |                                                          42.25 |                                              65.02 |
| ('q', '25%')             |           60.41 |                     40.24 |                                                          42.89 |                                              65.21 |
| ('q', '50%')             |           60.44 |                     60.08 |                                                          43.31 |                                              65.28 |
| ('q', '75%')             |           60.68 |                     60.26 |                                                          63.48 |                                              65.29 |
| ('q', 'max')             |           61.75 |                     61.95 |                                                          64.44 |                                              65.31 |

### Examples (first 12 partial dips)

|   cell |   cycle |      q |     I | band   | admitted   | raw_I_prev2    | raw_I_next3    |   age |   raw_dt_next | trigger                 |
|-------:|--------:|-------:|------:|:-------|:-----------|:---------------|:---------------|------:|--------------:|:------------------------|
|      0 |     814 | 60.195 | 2.627 | S=60   | 5.2/4.16/0 | 1.38,2.00,2.63 | 3.33,3.92,4.16 |  0.08 |          0.09 | other (flat held value) |
|      0 |     815 | 60.206 | 2.252 | S=60   | 5.2/4.16/0 | 0.04,1.50,2.25 | 2.83,3.46,4.04 |  0.06 |          0.08 | other (flat held value) |
|      0 |     816 | 60.205 | 1.294 | S=60   | 5.2/4.16/0 | 4.96,0.03,1.29 | 1.96,2.67,3.33 |  0.08 |          0.09 | other (flat held value) |
|      0 |     825 | 60.256 | 3.584 | S=60   | 5.2/4.16/0 | 2.29,2.96,3.58 | 4.13,4.16,4.16 |  0.04 |          0.09 | other (flat held value) |
|      0 |     826 | 60.239 | 2.835 | S=60   | 5.2/4.16/0 | 1.42,2.13,2.84 | 3.59,4.13,4.16 |  0.02 |          0.1  | other (flat held value) |
|      0 |     827 | 60.257 | 1.377 | S=60   | 5.2/4.16/0 | 4.82,0.02,1.38 | 2.13,2.83,3.58 |  0.03 |          0.1  | other (flat held value) |
|      0 |     833 | 60.297 | 3.419 | S=60   | 5.2/4.16/0 | 2.09,2.79,3.42 | 4.08,4.16,4.16 |  0.07 |          0.09 | other (flat held value) |
|      0 |     834 | 60.294 | 1.835 | S=60   | 5.2/4.16/0 | 0.07,1.17,1.84 | 2.54,3.21,3.92 |  0.09 |          0.1  | other (flat held value) |
|      0 |     835 | 60.312 | 2.087 | S=60   | 5.2/4.16/0 | 0.02,1.33,2.09 | 2.84,3.42,4.04 |  0.02 |          0.1  | other (flat held value) |
|      0 |     840 | 60.41  | 3.084 | S=60   | 5.2/4.16/0 | 1.92,2.50,3.08 | 3.63,4.16,4.16 |  0.03 |          0.07 | other (flat held value) |
|      0 |     841 | 60.381 | 2.167 | S=60   | 5.2/4.16/0 | 4.70,1.42,2.17 | 2.96,3.62,4.14 |  0.01 |          0.11 | other (flat held value) |
|      0 |     846 | 60.426 | 2.085 | S=60   | 5.2/4.16/0 | 0.03,1.38,2.08 | 2.67,3.21,3.92 |  0.05 |          0.08 | other (flat held value) |

### Per cell

|                           |   other in-band |   partial dip at a switch |   partial dip at a switch outside the band (q within 5 % of S) |   voltage-limit related (lev near a limit episode) |   voltage-limit related: current rise at the limit (mon) |
|:--------------------------|----------------:|--------------------------:|---------------------------------------------------------------:|---------------------------------------------------:|---------------------------------------------------------:|
| (0, '4.8-5.2-5.2-4.16')   |               0 |                        14 |                                                              0 |                                                  0 |                                                        0 |
| (1, '3.6-6-5.6-4.755')    |               6 |                        29 |                                                              0 |                                                  0 |                                                        0 |
| (2, '3.6-6-5.6-4.755')    |               0 |                        13 |                                                              0 |                                                  0 |                                                        0 |
| (4, '8-6-4.8-3')          |               0 |                         9 |                                                              0 |                                                  0 |                                                        0 |
| (5, '4.4-5.6-5.2-4.252')  |               0 |                         2 |                                                              0 |                                                  0 |                                                        0 |
| (7, '8-6-4.8-3')          |               0 |                        11 |                                                              1 |                                                  0 |                                                        0 |
| (8, '4.4-5.6-5.2-4.252')  |               0 |                        15 |                                                              0 |                                                  0 |                                                        0 |
| (9, '8-7-5.2-2.68')       |               0 |                        37 |                                                             21 |                                                  4 |                                                        1 |
| (10, '4.8-5.2-5.2-4.16')  |               0 |                         9 |                                                              0 |                                                  0 |                                                        0 |
| (11, '4.8-5.2-5.2-4.16')  |               0 |                         7 |                                                              0 |                                                  0 |                                                        0 |
| (14, '8-4.4-4.4-3.94')    |               0 |                         9 |                                                              0 |                                                  0 |                                                        0 |
| (15, '8-4.4-4.4-3.94')    |               0 |                         5 |                                                              0 |                                                  0 |                                                        0 |
| (16, '7-4.8-4.8-3.652')   |               0 |                         6 |                                                              0 |                                                  0 |                                                        0 |
| (17, '7-4.8-4.8-3.652')   |               0 |                         5 |                                                              0 |                                                  0 |                                                        0 |
| (18, '3.6-6-5.6-4.755')   |               0 |                        17 |                                                              0 |                                                  0 |                                                        0 |
| (20, '3.6-6-5.6-4.755')   |               0 |                        24 |                                                              0 |                                                  0 |                                                        0 |
| (21, '4.8-5.2-5.2-4.16')  |               0 |                        11 |                                                              0 |                                                  0 |                                                        0 |
| (22, '8-6-4.8-3')         |               0 |                        16 |                                                              0 |                                                  0 |                                                        0 |
| (24, '4.4-5.6-5.2-4.252') |               0 |                        12 |                                                              0 |                                                  0 |                                                        0 |
| (25, '8-7-5.2-2.68')      |               0 |                        22 |                                                              1 |                                                  0 |                                                        0 |
| (26, '8-7-5.2-2.68')      |               0 |                        23 |                                                              2 |                                                  0 |                                                        0 |
| (27, '8-6-4.8-3')         |               0 |                        10 |                                                              0 |                                                  0 |                                                        0 |
| (30, '3.6-6-5.6-4.755')   |               1 |                        17 |                                                              0 |                                                  0 |                                                        0 |
| (31, '8-6-4.8-3')         |               0 |                         9 |                                                              0 |                                                  0 |                                                        0 |
| (32, '7-4.8-4.8-3.652')   |               0 |                         9 |                                                              0 |                                                  0 |                                                        0 |
| (33, '8-7-5.2-2.68')      |               0 |                        26 |                                                             12 |                                                  0 |                                                        0 |
| (35, '4.8-5.2-5.2-4.16')  |               0 |                        25 |                                                              0 |                                                  0 |                                                        0 |
| (36, '8-7-5.2-2.68')      |               0 |                        50 |                                                              0 |                                                  0 |                                                        0 |
| (37, '7-4.8-4.8-3.652')   |               0 |                         3 |                                                              0 |                                                  0 |                                                        0 |
| (38, '5.2-5.2-4.8-4.16')  |               0 |                         1 |                                                              0 |                                                  0 |                                                        0 |
| (39, '8-4.4-4.4-3.94')    |               0 |                        16 |                                                              0 |                                                  0 |                                                        0 |
| (40, '4.4-5.6-5.2-4.252') |               0 |                        20 |                                                              0 |                                                  0 |                                                        0 |
| (42, '5.2-5.2-4.8-4.16')  |               0 |                         1 |                                                              0 |                                                  0 |                                                        0 |
| (43, '4.4-5.6-5.2-4.252') |               0 |                         7 |                                                              0 |                                                  0 |                                                        0 |

## Severson, adv violations rated protective (consensus 2) in the adjudication (25 charges)

|                                                        |   charges |
|:-------------------------------------------------------|----------:|
| ('lev', 'other in-band')                               |         4 |
| ('lev', 'partial dip at a switch')                     |        14 |
| ('volt', 'voltage-limit related: over-voltage (volt)') |         7 |

### lev: trigger at j

|                                                                                        |   charges |
|:---------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'other (flat held value)')                                           |         3 |
| ('other in-band', 'rising, but by <= 0.2C over T_R (ramp exemption needs > 0.2C)')     |         1 |
| ('partial dip at a switch', 'held raw sample falling (below the previous raw sample)') |         2 |
| ('partial dip at a switch', 'other (flat held value)')                                 |        12 |

|                                                                                                                 |   charges |
|:----------------------------------------------------------------------------------------------------------------|----------:|
| ('other in-band', 'not rising on raw samples; no limit episode in the window')                                  |         1 |
| ('other in-band', 'rising on raw samples, not on the grid; window reaches back into a limit episode')           |         3 |
| ('partial dip at a switch', 'not rising on raw samples; window reaches back into a limit episode')              |         2 |
| ('partial dip at a switch', 'rising on raw samples, not on the grid; window reaches back into a limit episode') |        12 |

### lev rows

| ID   | batch      |   cell | policy          |   cycle |      q |     I | band   | admitted   | raw_I_prev2     | raw_I_next3    |   age |   raws_in_window | trigger                                                       | context                                                                          | mech                    | A_cause                                            |
|:-----|:-----------|-------:|:----------------|--------:|-------:|------:|:-------|:-----------|:----------------|:---------------|------:|-----------------:|:--------------------------------------------------------------|:---------------------------------------------------------------------------------|:------------------------|:---------------------------------------------------|
| R007 | 2017-06-30 |     29 | 4.9C(69%)-4.25C |     387 | 69.066 | 0.085 | S=69   | 4.9/4.25/0 | 4.42,4.42,0.08  | 1.69,3.14,4.25 |  0.02 |                3 | held raw sample falling (below the previous raw sample)       | not rising on raw samples; window reaches back into a limit episode              | partial dip at a switch | lower plateau after 3.599 V then taper             |
| R019 | 2017-06-30 |     47 | 6C(60%)-3C      |     584 | 60.02  | 2.42  | S=60   | 6/3/0      | 0.00,1.08,2.42  | 3.00,3.00,3.00 |  0.02 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | taper at voltage limit                             |
| R020 | 2018-04-12 |     22 | 5.9C(60%)-3.1C  |     988 | 60.376 | 2.634 | S=60   | 5.9/3.1/0  | 1.30,2.01,2.63  | 3.10,3.10,3.10 |  0.16 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | taper at voltage limit                             |
| R026 | 2017-06-30 |     32 | 5.2C(50%)-4.25C |     476 | 50.176 | 1.743 | S=50   | 5.2/4.25/0 | 0.04,1.02,1.74  | 2.42,4.25,4.25 |  0.08 |                2 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | lower plateau after 3.600 V then taper             |
| R037 | 2017-06-30 |     34 | 5.2C(66%)-3.5C  |     414 | 66.226 | 1.155 | S=66   | 5.2/3.5/0  | 4.55,0.00,1.16  | 3.19,3.50,3.50 |  0.13 |                2 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | lower plateau after 3.599 V                        |
| R045 | 2018-04-12 |     31 | 5.9C(60%)-3.1C  |     706 | 60.924 | 2.941 | S=60   | 5.9/3.1/0  | 1.57,2.23,2.94  | 3.10,3.10,3.10 |  0.75 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | 1C switch late at 83.3% with current near 1.5C     |
| R053 | 2017-06-30 |     29 | 4.9C(69%)-4.25C |     426 | 69.082 | 0.353 | S=69   | 4.9/4.25/0 | 3.89,-0.00,0.35 | 1.78,2.32,2.75 |  0.12 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | other in-band           | slow ramp after switch reaches 3.598 V by band end |
| R060 | 2017-06-30 |     23 | 4.65C(69%)-6C   |     377 | 69.094 | 3.007 | S=69   | 4.65/6/0   | 1.70,2.26,3.01  | 3.42,3.71,4.16 |  0    |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | other in-band           | taper at limit and 6C blocked by limit             |
| R071 | 2017-06-30 |     39 | 5.6C(58%)-3.5C  |     412 | 57.814 | 0.875 | S=58   | 5.6/3.5/0  | 4.48,0.00,0.88  | 2.92,3.50,3.50 |  0.04 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | C1 and C2 tapers at 3.6 V limit                    |
| R107 | 2018-04-12 |      0 | 5C(67%)-4C      |     964 | 67.061 | 1.764 | S=67   | 5/4/0      | 0.06,1.04,1.76  | 2.36,3.05,3.69 |  0.04 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | C1 and C2 tapers at 3.6 V limit                    |
| R121 | 2017-06-30 |     41 | 5.6C(65%)-3C    |     446 | 65.791 | 2.155 | S=65   | 5.6/3/0    | 2.14,2.15,2.15  | 2.16,2.17,2.18 |  0.33 |                3 | rising, but by <= 0.2C over T_R (ramp exemption needs > 0.2C) | not rising on raw samples; no limit episode in the window                        | other in-band           | C2 ramps below 3C at 3.51 V; overshoot 3.624 V     |
| R143 | 2017-06-30 |     46 | 6C(52%)-3.5C    |     364 | 51.998 | 0.91  | S=52   | 6/3.5/0    | 5.35,0.00,0.91  | 1.58,2.17,3.50 |  0.01 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | tapers of both steps only at 3.600 V               |
| R145 | 2018-04-12 |     22 | 5.9C(60%)-3.1C  |     924 | 59.905 | 2.479 | S=60   | 5.9/3.1/0  | 1.15,1.83,2.48  | 3.07,3.10,3.10 |  0.07 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | taper of first step only after reaching 3.600 V    |
| R147 | 2018-04-12 |     22 | 5.9C(60%)-3.1C  |     968 | 60.196 | 0.091 | S=60   | 5.9/3.1/0  | 4.79,4.79,0.09  | 1.05,1.86,2.48 |  0.01 |                3 | held raw sample falling (below the previous raw sample)       | not rising on raw samples; window reaches back into a limit episode              | partial dip at a switch | tapers only while voltage at 3.600 V               |
| R170 | 2017-06-30 |     37 | 5.6C(38%)-4.25C |     459 | 38.015 | 2.125 | S=38   | 5.6/4.25/0 | 1.57,2.13,2.13  | 2.72,4.18,4.24 |  0.04 |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | tapers of both steps only at 3.600 V               |
| R176 | 2018-04-12 |     31 | 5.9C(60%)-3.1C  |     723 | 61.294 | 2.599 | S=60   | 5.9/3.1/0  | 1.26,1.95,2.60  | 3.10,3.10,3.10 |  0.2  |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | tapers at limit and late switch at 85.1% at 3.6 V  |
| R178 | 2017-06-30 |     38 | 5.6C(47%)-4C    |     422 | 46.64  | 0.84  | S=47   | 5.6/4/0    | 5.14,-0.00,0.84 | 1.48,2.12,3.75 |  0.1  |                3 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | partial dip at a switch | tapers of both steps only at 3.600 V               |
| R194 | 2017-06-30 |     19 | 4.4C(55%)-6C    |     456 | 55.011 | 1.956 | S=55   | 4.4/6/0    | 0.01,0.84,1.96  | 2.66,3.32,3.54 |  0    |                2 | other (flat held value)                                       | rising on raw samples, not on the grid; window reaches back into a limit episode | other in-band           | taper from 51.3% at 3.600 V; 6C never reached      |
