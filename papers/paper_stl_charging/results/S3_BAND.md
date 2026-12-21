# S3: stability of conclusive verdicts under noise and downsampling (experiments/s3_band.py)

Configurations (r1 ablation): band = the paper's monitor; single = tau 0, one threshold, no permissive hysteresis (the draft-v1 comparator, keeps DV_S, dq, two-sample, ramp exemption); tau_only / thr_only / hyst_only = the readings differ only by tau / by the two thresholds V_P < V_S / by the hysteresis widths; rules_only = only the permissive rules (dq, two-sample, ramp exemption; VOLT_W = 0, so no volt widening); two_valued = identical readings (no inc).

|                                |   runs |   conclusive_orig |   flips_per_run |   flips_per_conclusive |
|:-------------------------------|-------:|------------------:|----------------:|-----------------------:|
| ('band', False, 'ds')          |    825 |            0.9127 |          0.0752 |                 0.0823 |
| ('band', False, 'noise')       |    825 |            0.9127 |          0.0036 |                 0.004  |
| ('band', True, 'ds')           |  12972 |            0.2648 |          0.0154 |                 0.0582 |
| ('band', True, 'noise')        |  12972 |            0.2648 |          0.0005 |                 0.0017 |
| ('single', False, 'ds')        |    825 |            0.9745 |          0.0861 |                 0.0883 |
| ('single', False, 'noise')     |    825 |            0.9745 |          0.9127 |                 0.9366 |
| ('single', True, 'ds')         |  12972 |            0.6404 |          0.0493 |                 0.0769 |
| ('single', True, 'noise')      |  12972 |            0.6404 |          0.327  |                 0.5107 |
| ('tau_only', False, 'ds')      |    825 |            0.9782 |          0.0897 |                 0.0917 |
| ('tau_only', False, 'noise')   |    825 |            0.9782 |          0.0497 |                 0.0508 |
| ('tau_only', True, 'ds')       |  12972 |            0.6445 |          0.1278 |                 0.1983 |
| ('tau_only', True, 'noise')    |  12972 |            0.6445 |          0.0133 |                 0.0207 |
| ('thr_only', False, 'ds')      |    825 |            0.9164 |          0.0764 |                 0.0833 |
| ('thr_only', False, 'noise')   |    825 |            0.9164 |          0.0145 |                 0.0159 |
| ('thr_only', True, 'ds')       |  12972 |            0.9586 |          0.1554 |                 0.1621 |
| ('thr_only', True, 'noise')    |  12972 |            0.9586 |          0.1156 |                 0.1205 |
| ('hyst_only', False, 'ds')     |    825 |            0.9709 |          0.0873 |                 0.0899 |
| ('hyst_only', False, 'noise')  |    825 |            0.9709 |          0.0679 |                 0.0699 |
| ('hyst_only', True, 'ds')      |  12972 |            0.9857 |          0.1623 |                 0.1646 |
| ('hyst_only', True, 'noise')   |  12972 |            0.9857 |          0.1363 |                 0.1383 |
| ('rules_only', False, 'ds')    |    825 |            0.9745 |          0.0861 |                 0.0883 |
| ('rules_only', False, 'noise') |    825 |            0.9745 |          0.0291 |                 0.0299 |
| ('rules_only', True, 'ds')     |  12972 |            0.6404 |          0.0493 |                 0.0769 |
| ('rules_only', True, 'noise')  |  12972 |            0.6404 |          0.0281 |                 0.0438 |
| ('two_valued', False, 'ds')    |    825 |            0.9782 |          0.0897 |                 0.0917 |
| ('two_valued', False, 'noise') |    825 |            0.9782 |          0.0679 |                 0.0694 |
| ('two_valued', True, 'ds')     |  12972 |            0.9898 |          0.1637 |                 0.1653 |
| ('two_valued', True, 'noise')  |  12972 |            0.9898 |          0.1363 |                 0.1377 |

## by cycle

|                     |   flips |   runs |   conclusive |
|:--------------------|--------:|-------:|-------------:|
| ('band', 50)        |     115 |  10710 |       0.3305 |
| ('band', 300)       |      88 |  10464 |       0.2913 |
| ('band', 600)       |      68 |   6420 |       0.2785 |
| ('single', 50)      |    2425 |  10710 |       0.6633 |
| ('single', 300)     |    2040 |  10464 |       0.6812 |
| ('single', 600)     |    1240 |   6420 |       0.6215 |
| ('tau_only', 50)    |     735 |  10710 |       0.6577 |
| ('tau_only', 300)   |     739 |  10464 |       0.6904 |
| ('tau_only', 600)   |     472 |   6420 |       0.6336 |
| ('thr_only', 50)    |    1441 |  10710 |       0.9927 |
| ('thr_only', 300)   |    1293 |  10464 |       0.9346 |
| ('thr_only', 600)   |     856 |   6420 |       0.9299 |
| ('hyst_only', 50)   |    1565 |  10710 |       1      |
| ('hyst_only', 300)  |    1469 |  10464 |       0.9885 |
| ('hyst_only', 600)  |     967 |   6420 |       0.9533 |
| ('rules_only', 50)  |     439 |  10710 |       0.6633 |
| ('rules_only', 300) |     397 |  10464 |       0.6812 |
| ('rules_only', 600) |     262 |   6420 |       0.6215 |
| ('two_valued', 50)  |    1565 |  10710 |       1      |
| ('two_valued', 300) |    1489 |  10464 |       1      |
| ('two_valued', 600) |     967 |   6420 |       0.9533 |

## verdict shares on unedited charges

|                     |     inc |    ok |    viol |
|:--------------------|--------:|------:|--------:|
| ('band', 50)        |   0.01  | 0.99  | nan     |
| ('band', 300)       |   0.125 | 0.875 | nan     |
| ('band', 600)       |   0.152 | 0.848 | nan     |
| ('single', 50)      | nan     | 0.99  |   0.01  |
| ('single', 300)     |   0.01  | 0.875 |   0.115 |
| ('single', 600)     |   0.091 | 0.848 |   0.061 |
| ('tau_only', 50)    | nan     | 0.99  |   0.01  |
| ('tau_only', 300)   | nan     | 0.875 |   0.125 |
| ('tau_only', 600)   |   0.091 | 0.848 |   0.061 |
| ('thr_only', 50)    |   0.01  | 0.99  | nan     |
| ('thr_only', 300)   |   0.115 | 0.875 |   0.01  |
| ('thr_only', 600)   |   0.152 | 0.848 | nan     |
| ('hyst_only', 50)   | nan     | 0.99  |   0.01  |
| ('hyst_only', 300)  |   0.019 | 0.875 |   0.106 |
| ('hyst_only', 600)  |   0.091 | 0.848 |   0.061 |
| ('rules_only', 50)  | nan     | 0.99  |   0.01  |
| ('rules_only', 300) |   0.01  | 0.875 |   0.115 |
| ('rules_only', 600) |   0.091 | 0.848 |   0.061 |
| ('two_valued', 50)  | nan     | 0.99  |   0.01  |
| ('two_valued', 300) | nan     | 0.875 |   0.125 |
| ('two_valued', 600) |   0.091 | 0.848 |   0.061 |

## Correctness of conclusive verdicts on edited charges (unperturbed)

truth: out = the edit lies outside the declared tolerance (level: |C1 (m - 1)| > delta(C1); early switch: shift > EPS), in = inside; edits at the tolerance are excluded. Only charges whose unedited charge is sat/vac under that configuration. correct = viol for out, sat/vac for in. Late-switch edits (F2b) are reported apart because the edit keeps the old level up to the first sample at or past the shift.

|                                                 |   runs |   conclusive |   conclusive_n |   correct_n |   correct_of_conclusive |
|:------------------------------------------------|-------:|-------------:|---------------:|------------:|------------------------:|
| ('late switch (F2b)', 'in', 'band')             |    251 |       0.2191 |             55 |          55 |                  1      |
| ('late switch (F2b)', 'in', 'single')           |    251 |       0.2191 |             55 |          55 |                  1      |
| ('late switch (F2b)', 'in', 'tau_only')         |    251 |       1      |            251 |         199 |                  0.7928 |
| ('late switch (F2b)', 'in', 'thr_only')         |    251 |       1      |            251 |         199 |                  0.7928 |
| ('late switch (F2b)', 'in', 'hyst_only')        |    251 |       1      |            251 |         199 |                  0.7928 |
| ('late switch (F2b)', 'in', 'rules_only')       |    251 |       0.2191 |             55 |          55 |                  1      |
| ('late switch (F2b)', 'in', 'two_valued')       |    251 |       1      |            251 |         199 |                  0.7928 |
| ('late switch (F2b)', 'out', 'band')            |    502 |       0.0677 |             34 |          30 |                  0.8824 |
| ('late switch (F2b)', 'out', 'single')          |    502 |       0.0677 |             34 |          30 |                  0.8824 |
| ('late switch (F2b)', 'out', 'tau_only')        |    502 |       1      |            502 |         471 |                  0.9382 |
| ('late switch (F2b)', 'out', 'thr_only')        |    502 |       1      |            502 |         471 |                  0.9382 |
| ('late switch (F2b)', 'out', 'hyst_only')       |    502 |       1      |            502 |         471 |                  0.9382 |
| ('late switch (F2b)', 'out', 'rules_only')      |    502 |       0.0677 |             34 |          30 |                  0.8824 |
| ('late switch (F2b)', 'out', 'two_valued')      |    502 |       1      |            502 |         471 |                  0.9382 |
| ('level and early switch', 'in', 'band')        |   1251 |       0.2134 |            267 |         263 |                  0.985  |
| ('level and early switch', 'in', 'single')      |   1251 |       0.9257 |           1158 |        1154 |                  0.9965 |
| ('level and early switch', 'in', 'tau_only')    |   1251 |       0.2262 |            283 |         278 |                  0.9823 |
| ('level and early switch', 'in', 'thr_only')    |   1251 |       0.9984 |           1249 |        1244 |                  0.996  |
| ('level and early switch', 'in', 'hyst_only')   |   1251 |       1      |           1251 |        1246 |                  0.996  |
| ('level and early switch', 'in', 'rules_only')  |   1251 |       0.9257 |           1158 |        1154 |                  0.9965 |
| ('level and early switch', 'in', 'two_valued')  |   1251 |       1      |           1251 |        1246 |                  0.996  |
| ('level and early switch', 'out', 'band')       |    996 |       0.5884 |            586 |         557 |                  0.9505 |
| ('level and early switch', 'out', 'single')     |    996 |       0.6225 |            620 |         591 |                  0.9532 |
| ('level and early switch', 'out', 'tau_only')   |    996 |       0.9769 |            973 |         734 |                  0.7544 |
| ('level and early switch', 'out', 'thr_only')   |    996 |       0.995  |            991 |         752 |                  0.7588 |
| ('level and early switch', 'out', 'hyst_only')  |    996 |       1      |            996 |         757 |                  0.76   |
| ('level and early switch', 'out', 'rules_only') |    996 |       0.6225 |            620 |         591 |                  0.9532 |
| ('level and early switch', 'out', 'two_valued') |    996 |       1      |            996 |         757 |                  0.76   |
