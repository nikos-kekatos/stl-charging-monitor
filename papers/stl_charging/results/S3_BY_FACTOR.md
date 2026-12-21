# S3 by perturbation (experiments/s3_by_factor.py, from results/s3_band.csv.gz)

ds2 = every second sample (two offsets), ds5 = every fifth sample (one offset), noise = three seeds.

|                                |   runs |   conclusive |   flips |   flips_per_conclusive |
|:-------------------------------|-------:|-------------:|--------:|-----------------------:|
| ('band', False, 'ds2')         |    550 |          502 |       0 |                 0      |
| ('band', False, 'ds5')         |    275 |          251 |      62 |                 0.247  |
| ('band', False, 'noise')       |    825 |          753 |       3 |                 0.004  |
| ('band', True, 'ds2')          |   8648 |         2290 |      22 |                 0.0096 |
| ('band', True, 'ds5')          |   4324 |         1145 |     178 |                 0.1555 |
| ('band', True, 'noise')        |  12972 |         3435 |       6 |                 0.0017 |
| ('hyst_only', False, 'ds2')    |    550 |          534 |       6 |                 0.0112 |
| ('hyst_only', False, 'ds5')    |    275 |          267 |      66 |                 0.2472 |
| ('hyst_only', False, 'noise')  |    825 |          801 |      56 |                 0.0699 |
| ('hyst_only', True, 'ds2')     |   8648 |         8524 |     897 |                 0.1052 |
| ('hyst_only', True, 'ds5')     |   4324 |         4262 |    1208 |                 0.2834 |
| ('hyst_only', True, 'noise')   |  12972 |        12786 |    1768 |                 0.1383 |
| ('rules_only', False, 'ds2')   |    550 |          536 |       4 |                 0.0075 |
| ('rules_only', False, 'ds5')   |    275 |          268 |      67 |                 0.25   |
| ('rules_only', False, 'noise') |    825 |          804 |      24 |                 0.0299 |
| ('rules_only', True, 'ds2')    |   8648 |         5538 |     123 |                 0.0222 |
| ('rules_only', True, 'ds5')    |   4324 |         2769 |     516 |                 0.1863 |
| ('rules_only', True, 'noise')  |  12972 |         8307 |     364 |                 0.0438 |
| ('single', False, 'ds2')       |    550 |          536 |       4 |                 0.0075 |
| ('single', False, 'ds5')       |    275 |          268 |      67 |                 0.25   |
| ('single', False, 'noise')     |    825 |          804 |     753 |                 0.9366 |
| ('single', True, 'ds2')        |   8648 |         5538 |     123 |                 0.0222 |
| ('single', True, 'ds5')        |   4324 |         2769 |     516 |                 0.1863 |
| ('single', True, 'noise')      |  12972 |         8307 |    4242 |                 0.5107 |
| ('tau_only', False, 'ds2')     |    550 |          538 |       6 |                 0.0112 |
| ('tau_only', False, 'ds5')     |    275 |          269 |      68 |                 0.2528 |
| ('tau_only', False, 'noise')   |    825 |          807 |      41 |                 0.0508 |
| ('tau_only', True, 'ds2')      |   8648 |         5574 |     775 |                 0.139  |
| ('tau_only', True, 'ds5')      |   4324 |         2787 |     883 |                 0.3168 |
| ('tau_only', True, 'noise')    |  12972 |         8361 |     173 |                 0.0207 |
| ('thr_only', False, 'ds2')     |    550 |          504 |       0 |                 0      |
| ('thr_only', False, 'ds5')     |    275 |          252 |      63 |                 0.25   |
| ('thr_only', False, 'noise')   |    825 |          756 |      12 |                 0.0159 |
| ('thr_only', True, 'ds2')      |   8648 |         8290 |     850 |                 0.1025 |
| ('thr_only', True, 'ds5')      |   4324 |         4145 |    1166 |                 0.2813 |
| ('thr_only', True, 'noise')    |  12972 |        12435 |    1499 |                 0.1205 |
| ('two_valued', False, 'ds2')   |    550 |          538 |       6 |                 0.0112 |
| ('two_valued', False, 'ds5')   |    275 |          269 |      68 |                 0.2528 |
| ('two_valued', False, 'noise') |    825 |          807 |      56 |                 0.0694 |
| ('two_valued', True, 'ds2')    |   8648 |         8560 |     897 |                 0.1048 |
| ('two_valued', True, 'ds5')    |   4324 |         4280 |    1226 |                 0.2864 |
| ('two_valued', True, 'noise')  |  12972 |        12840 |    1768 |                 0.1377 |
