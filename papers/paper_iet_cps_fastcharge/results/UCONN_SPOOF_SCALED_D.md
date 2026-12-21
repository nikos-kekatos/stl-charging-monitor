# Experiment 4g D: two time scales with R0 scaled by 0.334

experiments/uconn/spoof_scaled_d.py

Thresholds: short_V_mV 2.37, short_q_pct 2.96, long_V_mV 38.96, long_q_pct 37.86.
Test cells: false alarms 1.28 %, longest run 194.

Persistent attack (30 charges):

|      |   onsets |   first_charge_pct |   during_pct |
|-----:|---------:|-------------------:|-------------:|
| 1.02 |      311 |               93.2 |         16.8 |
| 1.03 |      311 |               96.5 |         19.3 |
| 1.05 |      310 |               98.7 |         21.4 |
| 1.08 |      309 |               99.7 |         22.6 |

Slow ramp to k = 1.08:

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     110 |       64 |                 1.0168 |              1.0544 |
| 200 |     100 |       73 |                 1.0264 |              1.0611 |

