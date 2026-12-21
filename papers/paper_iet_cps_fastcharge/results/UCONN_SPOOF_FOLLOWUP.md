# Experiment 4e: the caveats of the spoofing study (4d)

experiments/uconn/spoof_followup.py

## A. Synthesised against simulated attack voltage (P3 simulator, PyBaMM)

Simulated cells with a usable window: 183; R0 at 0.2 s median 0.0157, at 1 s 0.0471 (ohm-equivalent per C-rate unit).

Mean voltage shift over the window, median over cells (mV):

|    k |   true |   syn_1s |   syn_02s |   syn_noR0 |
|-----:|-------:|---------:|----------:|-----------:|
| 1.03 |   6.15 |     8.99 |      4.31 |       1.97 |
| 1.05 |  10.26 |    14.98 |      7.22 |       3.33 |
| 1.08 |  16.6  |    22.47 |      9.67 |       3.41 |

Synthesised / simulated shift per cell (10 %, 50 %, 90 % quantiles):

|    k |   ('ratio_dV_syn_1.0s_mV', 0.1) |   ('ratio_dV_syn_1.0s_mV', 0.5) |   ('ratio_dV_syn_1.0s_mV', 0.9) |   ('ratio_dV_syn_0.2s_mV', 0.1) |   ('ratio_dV_syn_0.2s_mV', 0.5) |   ('ratio_dV_syn_0.2s_mV', 0.9) |   ('ratio_dV_syn_noR0_mV', 0.1) |   ('ratio_dV_syn_noR0_mV', 0.5) |   ('ratio_dV_syn_noR0_mV', 0.9) |
|-----:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|--------------------------------:|
| 1.03 |                           1.3   |                           1.466 |                           1.618 |                           0.648 |                           0.698 |                           0.797 |                           0.288 |                           0.328 |                           0.387 |
| 1.05 |                           1.299 |                           1.462 |                           1.624 |                           0.653 |                           0.697 |                           0.785 |                           0.289 |                           0.329 |                           0.372 |
| 1.08 |                           1.213 |                           1.351 |                           1.599 |                           0.537 |                           0.594 |                           0.768 |                           0.177 |                           0.211 |                           0.352 |

SELF voltage feature on the simulator (true shift) above the 4d thresholds (2.12 mV at 1 %, 2.85 mV at 0.1 %):

|    k |   at_1pct |   at_01pct |   n |
|-----:|----------:|-----------:|----:|
| 1.03 |       100 |        100 | 183 |
| 1.05 |       100 |        100 | 183 |
| 1.08 |       100 |        100 | 183 |

## B. Persistent and slow attacks on the UConn charges

### Reference: rolling

Thresholds (calibration cells, 1 %): thV 2.12 mV, thq 2.36 %. Test cells: false alarms 1.00 %, longest run of consecutive false alarms 10.

Persistent attack (30 charges; per cent of onsets / attacked charges):

|      |   onsets |   first_charge_pct |   during_pct |   min_during_pct |   after_end_pct |
|-----:|---------:|-------------------:|-------------:|-----------------:|----------------:|
| 1.02 |      343 |               96.5 |         20.4 |              0   |             0.5 |
| 1.03 |      342 |               98.5 |         21.1 |              0   |             0.5 |
| 1.05 |      341 |               99.7 |         21.3 |             16.7 |             0.5 |
| 1.08 |      340 |               99.7 |         21.9 |             20   |             0.5 |

Slow ramp to k = 1.08 (k at the first alarm):

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     119 |        3 |                 1.0096 |              1.0224 |
| 200 |     114 |       75 |                 1.018  |              1.0714 |

### Reference: gated

Thresholds (calibration cells, 1 %): thV 2.12 mV, thq 2.36 %. Test cells: false alarms 15.43 %, longest run of consecutive false alarms 1129.

Persistent attack (30 charges; per cent of onsets / attacked charges):

|      |   onsets |   first_charge_pct |   during_pct |   min_during_pct |   after_end_pct |
|-----:|---------:|-------------------:|-------------:|-----------------:|----------------:|
| 1.02 |      343 |               96.5 |         93.4 |              0   |            47.1 |
| 1.03 |      342 |               98.5 |         96.5 |              0   |            47.3 |
| 1.05 |      341 |               99.7 |         99.7 |             46.7 |            47.4 |
| 1.08 |      340 |              100   |        100   |            100   |            47.2 |

Slow ramp to k = 1.08 (k at the first alarm):

|     |   ramps |   missed |   k_first_alarm_median |   k_first_alarm_p90 |
|----:|--------:|---------:|-----------------------:|--------------------:|
|  50 |     119 |        3 |                 1.0096 |              1.0224 |
| 200 |     114 |       75 |                 1.018  |              1.0714 |

