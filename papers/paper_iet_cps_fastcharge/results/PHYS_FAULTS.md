# P1: command-level faults on physics-simulated charges (experiments/phys/p1_phys_faults.py)

61 policies x 3 simulated cells; 1281 fault runs, 183 nominal charges

False alarms on nominal charges: {'BMS': 0.0, 'STATIC': 0.0, 'PROTO': 0.0}
Nominal PROTO obligations: {}

| fault   |   n |   BMS |   STATIC |   PROTO |   PROTO_expected |   delay_med_s |   delay_max_s |   vlim_new |
|:--------|----:|------:|---------:|--------:|-----------------:|--------------:|--------------:|-----------:|
| F1a     | 183 | 0     |    0.967 |       1 |                1 |           9.8 |         9.8   |  0         |
| F1b     | 183 | 0.705 |    0.967 |       1 |                1 |           9.8 |         9.8   |  0.010929  |
| F2a     | 183 | 0     |    0     |       1 |                1 |          10   |        13     |  0         |
| F2b     | 183 | 0     |    0     |       1 |                1 |          20   |        55     |  0.0218579 |
| F3      | 183 | 0     |    0     |       1 |                1 |          20   |        55     |  0.491803  |
| F4      | 183 | 0     |    0     |       1 |                1 |           9.8 |         9.8   |  0.382514  |
| F6      | 183 | 0     |    0.869 |       1 |                1 |          10.5 |        13.189 |  0         |

Delay <= 8 s + local sampling interval (F1a, F1b, F2a, F4): 1.0
First new obligation by fault: {'F1a': {'levelConfirmed': 183}, 'F1b': {'levelConfirmed': 183}, 'F2a': {'startInBand': 168, 'levelConfirmed': 15}, 'F2b': {'switchDeadline': 183}, 'F3': {'switchDeadline': 183}, 'F4': {'levelConfirmed': 183}, 'F6': {'startInBand': 171, 'levelConfirmed': 12}}
Missed by PROTO: 0
