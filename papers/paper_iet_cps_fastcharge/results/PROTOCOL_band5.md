# Declared-protocol conformance (Phase 2, exploratory), experiments/declared_protocol.py

eps_Q = 2.0 %; level band max(3 %, 0.05C); cells 124; events 1199936; DejaVu agrees with the automaton on n/a cells

| Obligation | Cells | Cycles |
|---|---|---|
| levelDeclared | 9 | 534 |
| levelConfirmed | 9 | 539 |
| startInBand | 2 | 109 |
| startInconclusive | 1 | 2 |
| switchDeadline | 1 | 96 |
| noExtraStep | 4 | 43 |
| tailBeforeCv | 1 | 96 |
| fastStepNotVoltageLimited | 26 | 1677 |
| noDataGap | 10 | 10 |

Cells whose C1 -> C2 switch is not observable at the abstraction tolerance: 1

## Root causes (cells / cycles)

- C2 step not delivered (voltage limit at the switch): 1 / 96
- extra step: 2 / 5
- level outside band: 4 / 400
- undeclared derating step before the planned end: 4 / 38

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
| 2017-06-30 | 19 | 4.4C(55%)-6C | 2 | 18.6 |
| 2017-06-30 | 21 | 4.65C(19%)-4.85C | 2 | 0.0 |
| 2017-06-30 | 22 | 4.65C(44%)-5C | 2 | 0.2 |
| 2017-06-30 | 23 | 4.65C(69%)-6C | 1 | -1.5 |
| 2017-06-30 | 23 | 4.65C(69%)-6C | 2 | 9.1 |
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
| 2017-06-30 | 17 | 4.4C(24%)-5C | levelDeclared | 28: [2, 7, 47, 53, 64, 67, 70, 73, 76, 81, 82, 83] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | levelConfirmed | 31: [2, 7, 47, 50, 53, 58, 64, 67, 70, 73, 76, 79] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | startInBand | 13: [64, 67, 70, 73, 81, 84, 87, 90, 92, 93, 96, 99] ... |
| 2017-06-30 | 17 | 4.4C(24%)-5C | startInconclusive | 2: [47, 91] |
| 2017-06-30 | 17 | 4.4C(24%)-5C | noExtraStep | 31: [2, 7, 47, 50, 53, 58, 64, 67, 70, 73, 76, 79] ... |
| 2017-06-30 | 21 | 4.65C(19%)-4.85C | levelDeclared | 1: [97] |
| 2017-06-30 | 21 | 4.65C(19%)-4.85C | levelConfirmed | 1: [97] |
| 2017-06-30 | 21 | 4.65C(19%)-4.85C | noExtraStep | 1: [97] |
| 2017-06-30 | 22 | 4.65C(44%)-5C | levelDeclared | 4: [97, 98, 99, 100] |
| 2017-06-30 | 22 | 4.65C(44%)-5C | levelConfirmed | 4: [97, 98, 99, 100] |
| 2017-06-30 | 22 | 4.65C(44%)-5C | noExtraStep | 4: [97, 98, 99, 100] |
| 2017-06-30 | 23 | 4.65C(69%)-6C | levelDeclared | 96: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | levelConfirmed | 96: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | startInBand | 96: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | switchDeadline | 96: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13] ... |
| 2017-06-30 | 23 | 4.65C(69%)-6C | tailBeforeCv | 96: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 13] ... |
| 2017-06-30 | 25 | 4.8C(80%)-4.8C | levelDeclared | 5: [87, 95, 98, 99, 100] |
| 2017-06-30 | 25 | 4.8C(80%)-4.8C | levelConfirmed | 7: [87, 95, 96, 97, 98, 99, 100] |
| 2017-06-30 | 25 | 4.8C(80%)-4.8C | noExtraStep | 7: [87, 95, 96, 97, 98, 99, 100] |
| 2018-04-12 | 7 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 7 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 10 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 10 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 16 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 16 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 45 | 4.8C(80%)-4.8C | levelDeclared | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
| 2018-04-12 | 45 | 4.8C(80%)-4.8C | levelConfirmed | 100: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12] ... |
