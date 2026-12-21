# Requirements coverage and vacuity (exploratory), experiments/coverage_table.py

| obligation                                      | activations           | vacuous   |   violating_cells |   violating_cycles | detects_injected (>= 50 % of runs)                                                                  |
|:------------------------------------------------|:----------------------|:----------|------------------:|-------------------:|:----------------------------------------------------------------------------------------------------|
| levelDeclared                                   | 35441                 | False     |                 9 |                534 | {'F1a': 1.0, 'F1b': 1.0, 'F3': 0.99, 'F4': 1.0, 'F6': 1.0}                                          |
| levelConfirmed                                  | 35447                 | False     |                 9 |                539 | {'F1a': 1.0, 'F1b': 1.0, 'F3': 0.99, 'F4': 1.0, 'F6': 1.0}                                          |
| startInBand                                     | 23004                 | False     |                 2 |                109 | {'F1a': 0.73, 'F1b': 0.74, 'F2a': 0.99, 'F2b': 0.99, 'F3': 0.99, 'F4': 0.98, 'F5': 0.99, 'F6': 1.0} |
| startInconclusive                               | 23004                 | False     |                 1 |                  2 | -                                                                                                   |
| switchDeadline                                  | 23100                 | False     |                 1 |                 96 | {'F1b': 0.75, 'F2b': 0.98, 'F3': 0.98, 'F4': 0.58}                                                  |
| noExtraStep                                     | 35447                 | False     |                 4 |                 43 | {'F6': 0.99}                                                                                        |
| tailBeforeCv                                    | 12400                 | False     |                 1 |                 96 | {'F3': 0.98}                                                                                        |
| fastStepNotVoltageLimited                       | 12400                 | False     |                32 |               2392 | -                                                                                                   |
| noDataGap                                       | 12400                 | False     |                10 |                 10 | {'F5': 1.0}                                                                                         |
| PAIR (relational, replicate cells)              | 126 pairs x 75 cycles | False     |                14 |                nan | injected drift 2 s/cycle: 79% (factor 1.5)                                                          |
| E1 reachability of 3.6 V before the planned end | 231 fast steps        | False     |               nan |                nan | -                                                                                                   |

## Obligations not monitored

- Thermal response to current (heating bounded by current): one surface sensor at about 5 s, one chamber temperature; no property and no validated thermal model
- Absolute temperature limit during charge: never approached in the data, so an always-satisfied limit carries no evidence
- State of charge from an independent measurement: charge throughput is integrated from the same current sensor (a current bias moves both)
- Commanded versus delivered current: the cycler command log is not in the data; the declared policy string stands in for the command
- Rest duration after the fast steps: not part of the declared policy; differs by batch (56, 296, 10 s)
- Sensor plausibility (stuck or spoofed sensor): no redundant sensor; a stuck temperature sensor (F7) is not detected
