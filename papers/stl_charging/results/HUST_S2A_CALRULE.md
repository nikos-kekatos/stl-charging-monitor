# HUST: injected faults on recorded charges (experiments/hust_stl.py --faults)

Throughput source Q_SRC=int. Regimes: cycle 50, cycle 300, limit = the cell's first charge after 60 % of its life whose 5C step ends early at the voltage limit. Edits: F1a/F1b 5C level x0.92/x1.08, F5 90 s gap in the 5C step, F9 one 3.62 V sample, F2a/F2b step-down 5 % early/late, F2a20 step-down 20 % early (no limit contact in the edited signal at that throughput unless the recorded voltage has one). Detection = adv viol on the edited charge of a charge whose unedited verdict is not viol (clean).

## Verdicts of the unedited charges

| regime   |   cells |   viol |   inc |   sat |
|:---------|--------:|-------:|------:|------:|
| 300      |      77 |      0 | 0.104 | 0.896 |
| 50       |      77 |      0 | 0.052 | 0.948 |
| limit    |      77 |      0 | 0     | 1     |

## Faults

|                    |   runs |   clean |   STL |   STL_inc |   delay_med_s |
|:-------------------|-------:|--------:|------:|----------:|--------------:|
| ('300', 'F1a')     |     77 |      77 | 1     |     0     |             5 |
| ('300', 'F1b')     |     77 |      77 | 1     |     0     |             5 |
| ('300', 'F2a')     |     77 |      77 | 1     |     0     |             5 |
| ('300', 'F2a20')   |     77 |      77 | 1     |     0     |             5 |
| ('300', 'F2b')     |     77 |      77 | 0.974 |     0.026 |             9 |
| ('300', 'F5')      |     77 |      77 | 0     |     1     |           nan |
| ('300', 'F9')      |     77 |      77 | 1     |     0     |             0 |
| ('50', 'F1a')      |     77 |      77 | 1     |     0     |             5 |
| ('50', 'F1b')      |     77 |      77 | 1     |     0     |             5 |
| ('50', 'F2a')      |     77 |      77 | 1     |     0     |             5 |
| ('50', 'F2a20')    |     77 |      77 | 1     |     0     |             5 |
| ('50', 'F2b')      |     77 |      77 | 1     |     0     |             9 |
| ('50', 'F5')       |     77 |      77 | 0     |     1     |           nan |
| ('50', 'F9')       |     77 |      77 | 1     |     0     |             0 |
| ('limit', 'F1a')   |     77 |      77 | 1     |     0     |             5 |
| ('limit', 'F1b')   |     77 |      77 | 1     |     0     |             5 |
| ('limit', 'F2a')   |     75 |      75 | 0.4   |     0.467 |             5 |
| ('limit', 'F2a20') |     77 |      77 | 1     |     0     |             5 |
| ('limit', 'F2b')   |     77 |      77 | 0     |     0     |           nan |
| ('limit', 'F5')    |     77 |      77 | 0     |     1     |           nan |
| ('limit', 'F9')    |     77 |      77 | 1     |     0     |            -0 |

## Edits that do not apply

|                  |   charges |
|:-----------------|----------:|
| ('limit', 'F2a') |         2 |

## First clause on detected runs

| fault   | stl_clause    |
|:--------|:--------------|
| F1a     | {'lev': 231}  |
| F1b     | {'lev': 231}  |
| F2a     | {'lev': 184}  |
| F2a20   | {'lev': 231}  |
| F2b     | {'lev': 152}  |
| F9      | {'volt': 231} |
