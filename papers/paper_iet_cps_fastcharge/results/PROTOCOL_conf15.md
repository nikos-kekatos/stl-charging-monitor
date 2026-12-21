# Declared-protocol conformance (Phase 2, exploratory), experiments/declared_protocol.py

eps_Q = 2.0 %; level band max(3 %, 0.05C); cells 124; events 1199840; DejaVu agrees with the automaton on n/a cells

| Obligation | Cells | Cycles |
|---|---|---|
| levelDeclared | 7 | 515 |
| levelConfirmed | 7 | 515 |
| startInBand | 5 | 118 |
| startInconclusive | 3 | 3 |
| switchDeadline | 5 | 113 |
| noExtraStep | 1 | 14 |
| tailBeforeCv | 2 | 101 |
| fastStepNotVoltageLimited | 26 | 1677 |
| noDataGap | 10 | 10 |

Cells whose C1 -> C2 switch is not observable at the abstraction tolerance: 1

## Root causes (cells / cycles)

- C2 step not delivered (voltage limit at the switch): 2 / 101
- level outside band: 4 / 400
- start outside band: 3 / 12
- undeclared derating step before the planned end: 1 / 14

## Voltage-limited fast steps

- steps by kind: {'taper to planned endpoint': 1672, 'next step started early': 5}
- cells by kind: {'next step started early': 1, 'taper to planned endpoint': 26}

| Batch | Cell | Policy | Step | Median shortfall to planned end (% SOC) |
|---|---|---|---|---|
| 2017-05-12 | 6 | 4.8C(80%)-4.8C | 1 | 0.0 |
| 2017-05-12 | 20 | 5.4C(80%)-5.4C | 1 | 2.7 |
| 2017-05-12 | 21 | 5.4C(80%)-5.4C | 1 | 2.0 |
| 2017-06-30 | 0 | 1C(4%)-6C | 2 | 18.4 |
| 2017-06-30 | 1 | 2C(10%)-6C | 2 | 33.25 |
| 2017-06-30 | 2 | 2C(2%)-5C | 2 | 0.45 |
| 2017-06-30 | 3 | 2C(7%)-5.5C | 2 | 6.35 |
| 2017-06-30 | 4 | 3.6C(22%)-5.5C | 2 | 4.05 |
| 2017-06-30 | 6 | 3.6C(30%)-6C | 2 | 11.850000000000001 |
| 2017-06-30 | 10 | 3.6C(9%)-5C | 2 | 0.7 |
| 2017-06-30 | 11 | 4C(13%)-5C | 2 | 0.3 |
| 2017-06-30 | 12 | 4C(31%)-5.5C | 2 | 5.699999999999999 |
| 2017-06-30 | 13 | 4C(40%)-6C | 2 | 13.95 |
| 2017-06-30 | 17 | 4.4C(24%)-5C | 2 | 1.0 |
| 2017-06-30 | 18 | 4.4C(47%)-5.5C | 2 | 7.7 |
| 2017-06-30 | 19 | 4.4C(55%)-6C | 1 | -3.8 |
| 2017-06-30 | 19 | 4.4C(55%)-6C | 2 | 18.6 |
| 2017-06-30 | 21 | 4.65C(19%)-4.85C | 2 | 0.0 |
| 2017-06-30 | 22 | 4.65C(44%)-5C | 2 | 0.2 |
| 2017-06-30 | 23 | 4.65C(69%)-6C | 1 | -1.5 |
| 2017-06-30 | 24 | 4.8C(80%)-4.8C | 1 | 0.0 |
| 2017-06-30 | 25 | 4.8C(80%)-4.8C | 1 | 0.25 |
| 2017-06-30 | 26 | 4.8C(80%)-4.8C | 1 | 0.25 |
| 2017-06-30 | 27 | 4.9C(27%)-4.75C | 2 | 0.0 |
| 2018-04-12 | 6 | 3.7C(31%)-5.9C | 2 | 6.4 |
| 2018-04-12 | 21 | 3.7C(31%)-5.9C | 2 | 6.8 |
| 2018-04-12 | 28 | 3.7C(31%)-5.9C | 2 | 7.5 |

## Cells with declared-protocol deviations

| Batch | Cell | Policy | Obligation | Cycles |
|---|---|---|---|---|
| 2017-06-30 | 3 | 2C(7%)-5.5C | startInBand | 1: [72] |
| 2017-06-30 | 3 | 2C(7%)-5.5C | switchDeadline | 6: [1, 5, 19, 72, 74, 82] |
| 2017-06-30 | 6 | 3.6C(30%)-6C | startInBand | 3: [2, 43, 77] |
| 2017-06-30 | 6 | 3.6C(30%)-6C | startInconclusive | 1: [41] |
| 2017-06-30 | 6 | 3.6C(30%)-6C | switchDeadline | 5: [2, 34, 41, 43, 77] |
| 2017-06-30 | 17 | 4.4C(24%)-5C | levelDeclared | 14: [64, 67, 70, 73, 81, 84, 87, 90, 91, 92, 93, 96] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | levelConfirmed | 14: [64, 67, 70, 73, 81, 84, 87, 90, 91, 92, 93, 96] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | startInBand | 13: [64, 67, 70, 73, 81, 84, 87, 90, 92, 93, 96, 99] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | startInconclusive | 1: [91] |
| 2017-06-30 | 17 | 4.4C(24%)-5C | noExtraStep | 14: [64, 67, 70, 73, 81, 84, 87, 90, 91, 92, 93, 96] ... |
| 2017-06-30 | 19 | 4.4C(55%)-6C | levelDeclared | 1: [92] |
| 2017-06-30 | 19 | 4.4C(55%)-6C | levelConfirmed | 1: [92] |
| 2017-06-30 | 19 | 4.4C(55%)-6C | startInBand | 1: [92] |
| 2017-06-30 | 19 | 4.4C(55%)-6C | switchDeadline | 1: [92] |
| 2017-06-30 | 19 | 4.4C(55%)-6C | tailBeforeCv | 1: [92] |
| 2017-06-30 | 23 | 4.65C(69%)-6C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | startInBand | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | switchDeadline | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | tailBeforeCv | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 7 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 7 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 10 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 10 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 16 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 16 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 17 | 5.3C(54%)-4C | startInconclusive | 1: [56] |
| 2018-04-12 | 17 | 5.3C(54%)-4C | switchDeadline | 1: [56] |
| 2018-04-12 | 45 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 45 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
