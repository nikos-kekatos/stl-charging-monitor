# Reachability checks (experiments/rf_reach_checks.py, fresh red team #8b)

## (1) Corner evaluation vs JuliaReach, offline, variant D (rows Julia, columns corners)

| julia       |   excluded |   possible |   unavoidable |
|:------------|-----------:|-----------:|--------------:|
| excluded    |        158 |          5 |             0 |
| possible    |          6 |         57 |             2 |
| unavoidable |          0 |          0 |             3 |

agree 218/231; corner minus Julia first possible throughput (pct points): {'median': 1.1951508160453024, 'min': 0.17797977478838334, 'max': 14.087280507363587}

disagreements: [{'batch': '2017-05-12', 'cell': 0, 'step': 1, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 58.59719349927632}, {'batch': '2017-05-12', 'cell': 1, 'step': 1, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 58.139587811780935}, {'batch': '2017-05-12', 'cell': 2, 'step': 1, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 58.545467307909625}, {'batch': '2017-05-12', 'cell': 3, 'step': 1, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 63.015683000249524}, {'batch': '2017-05-12', 'cell': 6, 'step': 1, 'corner': 'possible', 'julia': 'excluded', 'q_possible_corner': 77.02, 'q_possible_julia': nan}, {'batch': '2017-05-12', 'cell': 20, 'step': 1, 'corner': 'possible', 'julia': 'excluded', 'q_possible_corner': 78.02, 'q_possible_julia': nan}, {'batch': '2017-05-12', 'cell': 40, 'step': 2, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 71.22877561745155}, {'batch': '2017-05-12', 'cell': 41, 'step': 2, 'corner': 'excluded', 'julia': 'possible', 'q_possible_corner': nan, 'q_possible_julia': 70.79805641003227}, {'batch': '2017-06-30', 'cell': 0, 'step': 2, 'corner': 'unavoidable', 'julia': 'possible', 'q_possible_corner': 39.01999999999926, 'q_possible_julia': 38.279086824331955}, {'batch': '2017-06-30', 'cell': 13, 'step': 2, 'corner': 'unavoidable', 'julia': 'possible', 'q_possible_corner': 50.06000000000157, 'q_possible_julia': 49.855188615203275}, {'batch': '2017-06-30', 'cell': 27, 'step': 2, 'corner': 'possible', 'julia': 'excluded', 'q_possible_corner': 79.01999999999889, 'q_possible_julia': nan}, {'batch': '2017-06-30', 'cell': 28, 'step': 2, 'corner': 'possible', 'julia': 'excluded', 'q_possible_corner': 79.00000000000281, 'q_possible_julia': nan}, {'batch': '2017-06-30', 'cell': 42, 'step': 2, 'corner': 'possible', 'julia': 'excluded', 'q_possible_corner': 79.01999999999875, 'q_possible_julia': nan}]

## (1) Corner evaluation vs JuliaReach, online at the switch, variant D

| julia       |   excluded |   possible |   unavoidable |
|:------------|-----------:|-----------:|--------------:|
| excluded    |       4787 |          0 |             0 |
| possible    |        200 |       3413 |           111 |
| unavoidable |          0 |          0 |           291 |

agree 8491/8802; corner minus Julia q_possible: {'median': 0.8593930482667105, 'p1': 8.705671045987629e-05, 'p99': 8.82734570974933}; corner exclusions observed: 0

## (2) C-rate threshold baseline at the switch (exclude when C2 < smallest C2 with a limit in other policies)

- julia_excluded: 4787
- julia_excluded_observed: 0
- crate_excluded: 7042
- crate_excluded_observed: 3
- both: 4787
- julia_only: 0
- crate_only: 2255
- not_observed: 7661

## (3) Variant selection on cycles 2-25, scoring on cycles 26-100

| variant   |   width_mV |   cov_2_5 |   cov_6_25 |   cov_26_100_min | selectable   |   excluded |   excluded_obs_26_100 |   excluded_obs_2_25 |   steps_obs_26_100 |   nonexcl_obs_26_100 |
|:----------|-----------:|----------:|-----------:|-----------------:|:-------------|-----------:|----------------------:|--------------------:|-------------------:|---------------------:|
| A         |      110.1 |    1      |     1      |           1      | True         |        121 |                     0 |                   0 |                 23 |                   23 |
| B         |       91.6 |    0.9999 |     0.9999 |           0.9991 | True         |        142 |                     0 |                   0 |                 23 |                   23 |
| C         |       86.4 |    0.999  |     0.9991 |           0.9959 | True         |        155 |                     0 |                   0 |                 23 |                   23 |
| D         |       80.9 |    0.9964 |     0.9966 |           0.9912 | True         |        163 |                     1 |                   1 |                 23 |                   22 |

selected (narrowest with coverage >= 0.99 in 2-5 and 6-25): D

