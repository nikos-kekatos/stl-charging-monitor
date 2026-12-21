# Knee early-warning pilot (Phase 3, exploratory), experiments/knee_warning.py

cells 124; thresholds leave-one-policy-out with early alarms (before half the knee) <= 0.1

|          |   cells |   warned_before_knee |   early |   late |   no_alarm |   lead_median_cycles |   lead_median_frac_of_knee |   alarm_frac_of_life_median |   theta_median |   theta_at_grid_floor |   theta_at_grid_end |   no_threshold_folds |
|:---------|--------:|---------------------:|--------:|-------:|-----------:|---------------------:|---------------------------:|----------------------------:|---------------:|----------------------:|--------------------:|---------------------:|
| STL      |     124 |                0.492 |   0.105 |  0.298 |      0.105 |                133   |                      0.209 |                       0.661 |            1   |                     0 |                   0 |                    0 |
| SLOPE    |     124 |                0.46  |   0.113 |  0.105 |      0.323 |                132   |                      0.321 |                       0.505 |            1.1 |                     0 |                   0 |                    0 |
| CUSUM    |     124 |                0.185 |   0.097 |  0.129 |      0.589 |                117   |                      0.296 |                       0.533 |            5.4 |                     0 |                   0 |                    0 |
| EWMA     |     124 |                0.04  |   0.081 |  0.185 |      0.694 |                 20   |                      0.056 |                       0.811 |           14   |                     0 |                   0 |                    0 |
| CAPSLOPE |     124 |                0.726 |   0.105 |  0.145 |      0.024 |                 46.5 |                      0.092 |                       0.692 |            0   |                     0 |                   0 |                    0 |

McNemar (warned before the knee, paired over cells): {'STL_vs_SLOPE': {'stl_only': 29, 'other_only': 25, 'p': 0.6834892282353371}, 'STL_vs_CUSUM': {'stl_only': 49, 'other_only': 11, 'p': 7.561280982396751e-07}, 'STL_vs_EWMA': {'stl_only': 57, 'other_only': 1, 'p': 4.0939474033052647e-16}, 'STL_vs_CAPSLOPE': {'stl_only': 10, 'other_only': 39, 'p': 3.845911694355664e-05}}
