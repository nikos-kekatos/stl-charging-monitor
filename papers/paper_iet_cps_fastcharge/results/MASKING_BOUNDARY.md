# Masking boundary of the limit-triggered step-down rule (experiments/masking_boundary.py)

cycle 50; 104 cells; edits on charges whose unedited category is conforming (87 cells); threshold VMAX - DV_TRIG = 3.5945 V; step-down to 0.91 of the declared level

Share of edited charges by category (deviation = reported, insufficient = masked):

|                 |   deviation |   insufficient |   n |
|:----------------|------------:|---------------:|----:|
| (False, 3.5)    |           1 |              0 |  87 |
| (False, 3.55)   |           1 |              0 |  87 |
| (False, 3.58)   |           1 |              0 |  87 |
| (False, 3.59)   |           1 |              0 |  87 |
| (False, 3.592)  |           1 |              0 |  87 |
| (False, 3.594)  |           1 |              0 |  87 |
| (False, 3.5944) |           1 |              0 |  87 |
| (False, 3.5946) |           0 |              1 |  87 |
| (False, 3.595)  |           0 |              1 |  87 |
| (False, 3.597)  |           0 |              1 |  87 |
| (False, 3.599)  |           0 |              1 |  87 |
| (False, 3.6)    |           0 |              1 |  87 |
| (True, 3.5)     |           1 |              0 |  87 |
| (True, 3.55)    |           1 |              0 |  87 |
| (True, 3.58)    |           1 |              0 |  87 |
| (True, 3.59)    |           1 |              0 |  87 |
| (True, 3.592)   |           1 |              0 |  87 |
| (True, 3.594)   |           1 |              0 |  87 |
| (True, 3.5944)  |           1 |              0 |  87 |
| (True, 3.5946)  |           0 |              1 |  87 |
| (True, 3.595)   |           0 |              1 |  87 |
| (True, 3.597)   |           0 |              1 |  87 |
| (True, 3.599)   |           0 |              1 |  87 |
| (True, 3.6)     |           0 |              1 |  87 |

Causes (pause = False):

|      v |   start outside band |   undeclared derating step before the planned end |   verdict after the voltage limit |
|-------:|---------------------:|--------------------------------------------------:|----------------------------------:|
| 3.5    |                    1 |                                                86 |                                 0 |
| 3.55   |                    1 |                                                86 |                                 0 |
| 3.58   |                    1 |                                                86 |                                 0 |
| 3.59   |                    1 |                                                86 |                                 0 |
| 3.592  |                    1 |                                                86 |                                 0 |
| 3.594  |                    1 |                                                86 |                                 0 |
| 3.5944 |                    1 |                                                86 |                                 0 |
| 3.5946 |                    0 |                                                 0 |                                87 |
| 3.595  |                    0 |                                                 0 |                                87 |
| 3.597  |                    0 |                                                 0 |                                87 |
| 3.599  |                    0 |                                                 0 |                                87 |
| 3.6    |                    0 |                                                 0 |                                87 |
