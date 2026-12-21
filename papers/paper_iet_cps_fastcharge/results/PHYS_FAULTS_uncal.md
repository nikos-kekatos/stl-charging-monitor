# P1: command-level faults on physics-simulated charges (experiments/phys/p1_phys_faults.py)

61 policies x 3 simulated cells; 1281 fault runs, 183 nominal charges

False alarms on nominal charges: {'BMS': 0.0, 'STATIC': 0.0, 'PROTO': 0.41530054644808745}
Nominal PROTO obligations: {'levelConfirmed': 76, 'startInBand': 62, 'noExtraStep': 61, 'levelDeclared': 13, 'switchDeadline': 12, 'startInconclusive': 4, 'tailBeforeCv': 3}

| fault   |   n |   BMS |   STATIC |   PROTO |   PROTO_expected |   delay_med_s |   delay_max_s |   vlim_new |
|:--------|----:|------:|---------:|--------:|-----------------:|--------------:|--------------:|-----------:|
| F1a     | 183 | 0     |    0.967 |   1     |         1        |         9.8   |           9.8 | 0          |
| F1b     | 183 | 0.705 |    0.967 |   1     |         1        |         9.8   |           9.8 | 0          |
| F2a     | 183 | 0     |    0     |   0.94  |         0.923497 |        10     |         335   | 0          |
| F2b     | 183 | 0     |    0     |   0.923 |         0.923497 |        20     |         226   | 0.00546448 |
| F3      | 183 | 0     |    0     |   0.923 |         0.923497 |        20     |         226   | 0.0273224  |
| F4      | 183 | 0     |    0     |   1     |         1        |         9.8   |           9.8 | 0.0273224  |
| F6      | 183 | 0     |    0.869 |   1     |         1        |        10.667 |          42.8 | 0          |

Delay <= 8 s + local sampling interval (F1a, F1b, F2a, F4): 0.9889042995839112
First new obligation by fault: {'F1a': {'levelConfirmed': 183}, 'F1b': {'levelConfirmed': 183}, 'F2a': {'startInBand': 151, 'levelConfirmed': 16, 'switchDeadline': 4, 'startInconclusive': 1}, 'F2b': {'switchDeadline': 166, 'levelConfirmed': 2, 'startInBand': 1}, 'F3': {'switchDeadline': 165, 'levelConfirmed': 2, 'startInBand': 2}, 'F4': {'levelConfirmed': 183}, 'F6': {'startInBand': 169, 'levelConfirmed': 12, 'levelDeclared': 2}}
Missed by PROTO: 39
