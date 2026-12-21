# Fault injection (Phase 4, exploratory), experiments/fault_injection.py

cycle 50 of 105 cells with observable two-step policies; 1155 runs

False alarms on the unedited cycle (fraction of cells): {'BMS': 0.009523809523809525, 'STATIC': 0.0, 'PROTO': 0.01904761904761905}

| fault   |   n |   BMS |   STATIC |   PROTO |   PROTO_expected_obligation |   PROTO_delay_median_s |   PROTO_delay_max_s |   STATIC_delay_median_s |   vlim_observation |
|:--------|----:|------:|---------:|--------:|----------------------------:|-----------------------:|--------------------:|------------------------:|-------------------:|
| F1a     | 105 | 0.01  |    0.981 |   1     |                       1     |                  8.304 |               8.807 |                   0.22  |              0     |
| F1b     | 105 | 0.819 |    0.981 |   1     |                       1     |                  8.304 |               8.807 |                   0.22  |              0     |
| F2a     | 105 | 0.01  |    0     |   0.99  |                       0.99  |                 10.014 |              10.049 |                 nan     |              0     |
| F2b     | 105 | 0.01  |    0     |   0.99  |                       0.99  |                 25.035 |              45.309 |                 nan     |              0     |
| F3      | 105 | 0     |    0     |   0.99  |                       0.99  |                 25.035 |              90.394 |                 nan     |              0     |
| F4      | 105 | 0     |    0     |   1     |                       1     |                  8.304 |               8.807 |                 nan     |              0     |
| F5      | 105 | 0.01  |    1     |   1     |                       1     |                 90.158 |              94.959 |                  90.158 |              0     |
| F6      | 105 | 0.01  |    0.867 |   1     |                       1     |                  9.886 |              40.055 |                   1.402 |              0     |
| F7      | 105 | 0.01  |    0     |   0     |                       1     |                nan     |             nan     |                 nan     |              0     |
| F8      | 105 | 0.01  |    0     |   0.048 |                       0.952 |                474.757 |             629.623 |                 nan     |              0     |
| F9      | 105 | 1     |    0     |   0     |                       1     |                nan     |             nan     |                 nan     |              0.857 |

Switch faults: {'bound_s_median': 9.137775629758835, 'delay_s_max': 45.30900478363037}
Delay <= CONFIRM_S + max sampling interval for F1a, F1b, F2a, F4: 1.000 of runs (max 10.05 s)
Delay <= CONFIRM_S + local sampling interval (within 60 s of the onset): 1.000 of runs
First new obligation by fault: {'F1a': {'levelConfirmed': 105}, 'F1b': {'levelConfirmed': 105}, 'F2a': {'startInBand': 99, 'levelConfirmed': 5}, 'F2b': {'switchDeadline': 93, 'startInBand': 8, 'startInconclusive': 3}, 'F3': {'switchDeadline': 103, 'startInBand': 1}, 'F4': {'levelConfirmed': 105}, 'F5': {'noDataGap': 105}, 'F6': {'startInBand': 103, 'levelConfirmed': 2}, 'F8': {'startInconclusive': 4, 'switchDeadline': 1}}
