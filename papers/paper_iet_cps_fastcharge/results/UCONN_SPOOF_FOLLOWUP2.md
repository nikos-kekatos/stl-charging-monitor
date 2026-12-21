# Experiment 4f: conservative synthesis and two time scales

experiments/uconn/spoof_followup2.py

## C. 4d detection with R0 scaled by 0.334 (simulator median R0(0.2 s) / R0(1 s); lower bound)

Attacked test charges per gain: 6997. Thresholds of 4d (SELF).

|      |   at 1 % FA |   at 0.1 % FA |
|-----:|------------:|--------------:|
| 1.02 |       94.95 |         68.6  |
| 1.03 |       96.66 |         96.23 |
| 1.05 |       97.46 |         97.23 |
| 1.08 |       98.14 |         98.04 |

## D. Two time scales (short: previous 10; long: 10 charges ending 200 earlier)

Thresholds: short_V_mV 2.37, short_q_pct 2.96, long_V_mV 38.96, long_q_pct 37.86.
Test cells: false alarms 1.28 %, longest run of consecutive false alarms 194.

Persistent attack (30 charges):

|      |   onsets |   first_charge_pct |   during_pct |
|-----:|---------:|-------------------:|-------------:|
| 1.02 |      311 |               96.1 |         19.7 |
| 1.03 |      310 |               97.7 |         21.4 |
| 1.05 |      309 |               99.7 |         23.6 |
| 1.08 |      308 |               99.7 |         28.2 |

Slow ramp to k = 1.08:

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     110 |       11 |                 1.0112 |              1.0374 |
| 200 |     100 |       71 |                 1.0176 |              1.0568 |

