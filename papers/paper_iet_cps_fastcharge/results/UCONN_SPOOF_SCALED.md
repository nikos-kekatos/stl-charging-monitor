# Experiment 4g: fleet, persistent and ramp results with R0 scaled by 0.334

experiments/uconn/spoof_scaled.py (cached curves in experiments/uconn/out_spoof/).

## F. FLEET detection, thresholds of 4d, 6866 attacked test charges per gain (per cent)

|      |   at 1 % FA |   at 0.1 % FA |
|-----:|------------:|--------------:|
| 1.02 |        2.96 |          2.29 |
| 1.03 |        3.09 |          2.39 |
| 1.05 |        3.38 |          2.59 |
| 1.08 |        3.87 |          2.87 |

## P. rolling reference

false alarms 1.00 %, longest run 10

Persistent attack (30 charges):

|      |   onsets |   first_charge_pct |   during_pct |   min_during_pct |   after_end_pct |
|-----:|---------:|-------------------:|-------------:|-----------------:|----------------:|
| 1.02 |      343 |               96.2 |         17.8 |              0   |             0.5 |
| 1.03 |      343 |               96.8 |         20.1 |              0   |             0.5 |
| 1.05 |      342 |               98.8 |         21.1 |              0   |             0.5 |
| 1.08 |      341 |               99.7 |         21.2 |             16.7 |             0.5 |

Slow ramp to k = 1.08:

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     119 |       53 |                 1.0184 |              1.0632 |
| 200 |     114 |       80 |                 1.0204 |              1.0724 |

## P. gated reference

false alarms 15.43 %, longest run 1129

Persistent attack (30 charges):

|      |   onsets |   first_charge_pct |   during_pct |   min_during_pct |   after_end_pct |
|-----:|---------:|-------------------:|-------------:|-----------------:|----------------:|
| 1.02 |      343 |               96.2 |         90.6 |              0   |            47.7 |
| 1.03 |      343 |               96.8 |         93.4 |              0   |            47.4 |
| 1.05 |      342 |               98.8 |         97.1 |              0   |            47.3 |
| 1.08 |      341 |               99.7 |         99.9 |             76.7 |            47.6 |

Slow ramp to k = 1.08:

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     119 |       53 |                 1.0176 |              1.0632 |
| 200 |     114 |       80 |                 1.0186 |              1.0724 |

