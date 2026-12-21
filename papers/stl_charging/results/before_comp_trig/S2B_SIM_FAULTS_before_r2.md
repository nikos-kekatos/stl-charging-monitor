# S2b: simulated faults under the voltage limit (experiments/s2b_sim_faults.py)

Nominal charges (share of policies with a fast-step limit, alarms):

| regime   |   fast_vlim_nominal |   nominal_alarm_STL |   nominal_inc_STL |   nominal_alarm_AUT |   nominal_alarm_CHECKER |
|:---------|--------------------:|--------------------:|------------------:|--------------------:|------------------------:|
| aged     |               1     |                   0 |             0.18  |               0.393 |                       0 |
| cal      |               0.148 |                   0 |             0.066 |               0     |                       0 |

Detection (credited against the nominal charge of the same policy and regime; runs whose fault never activated, e.g. U6 when no fast step reaches the limit, are left out):

|                 |   n |   STL |   STL_inc |   AUT |   CHECKER |   BMS |   STL_delay |   AUT_delay |
|:----------------|----:|------:|----------:|------:|----------:|------:|------------:|------------:|
| ('aged', 'F1a') |  61 | 1     |     0     | 1     |     1     | 0     |       6     |       9.8   |
| ('aged', 'F1b') |  61 | 1     |     0     | 1     |     1     | 0.705 |       6     |       9.8   |
| ('aged', 'F2a') |  61 | 0.82  |     0.049 | 0.902 |     0.918 | 0     |       3.2   |      10     |
| ('aged', 'F2b') |  61 | 0.738 |     0.164 | 0.934 |     0.721 | 0     |      30.2   |      30     |
| ('aged', 'F3')  |  61 | 0.836 |     0.066 | 0.934 |     0.721 | 0     |      30.2   |      30     |
| ('aged', 'U1')  |  61 | 1     |     0     | 0.984 |     1     | 0     |      10.2   |      85     |
| ('aged', 'U2')  |  61 | 1     |     0     | 0.098 |     0     | 1     |       0.2   |     181     |
| ('aged', 'U3')  |  61 | 0     |     0.098 | 0.443 |     0     | 0     |     nan     |     125     |
| ('aged', 'U4')  |  61 | 0.689 |     0.098 | 0.754 |     1     | 0     |       2.486 |      70.852 |
| ('aged', 'U6')  |  61 | 1     |     0     | 0.967 |     1     | 0     |       2.2   |      12     |
| ('cal', 'F1a')  |  61 | 1     |     0     | 1     |     1     | 0     |       6     |       9.8   |
| ('cal', 'F1b')  |  61 | 1     |     0     | 1     |     1     | 0.705 |       6     |       9.8   |
| ('cal', 'F2a')  |  61 | 0.967 |     0     | 1     |     0.967 | 0     |       3.2   |      10     |
| ('cal', 'F2b')  |  61 | 0.902 |     0.098 | 1     |     1     | 0     |      30.2   |      25     |
| ('cal', 'F3')   |  61 | 1     |     0     | 1     |     1     | 0     |      30.2   |      25     |
| ('cal', 'U1')   |  61 | 1     |     0     | 0.016 |     1     | 0     |       2.929 |      88.184 |
| ('cal', 'U2')   |  61 | 1     |     0     | 0     |     0     | 1     |       0.2   |     nan     |
| ('cal', 'U3')   |  61 | 0     |     0.016 | 0     |     0     | 0     |     nan     |     nan     |
| ('cal', 'U4')   |  61 | 1     |     0     | 1     |     1     | 0     |       2.486 |      70.636 |
| ('cal', 'U6')   |  10 | 1     |     0     | 1     |     1     | 0     |       2.2   |      12.189 |

First STL clause:

|                 | STL_clause           |
|:----------------|:---------------------|
| ('aged', 'F1a') | {'lev': 61}          |
| ('aged', 'F1b') | {'lev': 61}          |
| ('aged', 'F2a') | {'lev': 50}          |
| ('aged', 'F2b') | {'lev': 37, 'up': 8} |
| ('aged', 'F3')  | {'lev': 43, 'up': 8} |
| ('aged', 'U1')  | {'lev': 61}          |
| ('aged', 'U2')  | {'volt': 61}         |
| ('aged', 'U4')  | {'lev': 42}          |
| ('aged', 'U6')  | {'lev': 61}          |
| ('cal', 'F1a')  | {'lev': 61}          |
| ('cal', 'F1b')  | {'lev': 61}          |
| ('cal', 'F2a')  | {'lev': 59}          |
| ('cal', 'F2b')  | {'lev': 55}          |
| ('cal', 'F3')   | {'lev': 61}          |
| ('cal', 'U1')   | {'lev': 61}          |
| ('cal', 'U2')   | {'volt': 61}         |
| ('cal', 'U4')   | {'lev': 61}          |
| ('cal', 'U6')   | {'lev': 10}          |
