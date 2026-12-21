# Attia batch9: injected faults on recorded charges, cycles 50 and 300 (experiments/attia_stl.py --faults)

Throughput source Q_SRC=int. Data: <repo>/papers/paper_stl_charging/experiments/../../paper_iet_cps_fastcharge/data/processed_attia. Edits (nstep_synth.inject_n) at the first declared step / first declared switch: F1a/F1b level x0.92/x1.08, F2a/F2b switch -5/+5 %, F3 skipped step (step 2 keeps the step-1 level), F5 90 s gap in step 2, F9 one 3.62 V sample. STL = N-step adv monitor. Detection = viol on the edited charge of a charge whose unedited verdict is not viol (column clean = such charges); STL_inc = inconclusive. Delays in s from the onset.

## Verdicts of the unedited charges (shares)

|   cycle |   cells |   viol |   inc |   vac |   sat |
|--------:|--------:|-------:|------:|------:|------:|
|      50 |      45 |      0 |     0 |     0 |     1 |
|     300 |      45 |      0 |     0 |     0 |     1 |

## Faults

|              |   runs |   clean |   STL |   STL_inc |   rho_lev_med |   delay_med_s |
|:-------------|-------:|--------:|------:|----------:|--------------:|--------------:|
| (50, 'F1a')  |     45 |      45 | 1     |     0     |        -1.67  |         4.925 |
| (50, 'F1b')  |     45 |      45 | 1     |     0     |        -1.679 |         6.283 |
| (50, 'F2a')  |     45 |      45 | 1     |     0     |        -7.333 |         5.512 |
| (50, 'F2b')  |     45 |      45 | 1     |     0     |        -6.143 |        25.184 |
| (50, 'F3')   |     45 |      45 | 1     |     0     |       -32.333 |        25.184 |
| (50, 'F5')   |     45 |      45 | 0     |     1     |       -32.333 |       nan     |
| (50, 'F9')   |     45 |      45 | 0.756 |     0     |         0.981 |         0.464 |
| (300, 'F1a') |     45 |      45 | 1     |     0     |        -1.673 |         4.909 |
| (300, 'F1b') |     45 |      45 | 1     |     0     |        -1.678 |         6.305 |
| (300, 'F2a') |     45 |      45 | 1     |     0     |        -7.333 |         5.494 |
| (300, 'F2b') |     45 |      45 | 0.978 |     0.022 |        -6.143 |        25.121 |
| (300, 'F3')  |     45 |      45 | 1     |     0     |       -32.333 |        25.123 |
| (300, 'F5')  |     45 |      45 | 0     |     1     |       -32.333 |       nan     |
| (300, 'F9')  |     45 |      45 | 0.889 |     0     |         0.98  |         0.239 |

## Edits that do not apply (e.g. no declared switch after merging)

none

## First STL clause on detected runs

| fault   | stl_clause   |
|:--------|:-------------|
| F1a     | {'lev': 90}  |
| F1b     | {'lev': 90}  |
| F2a     | {'lev': 90}  |
| F2b     | {'lev': 89}  |
| F3      | {'lev': 90}  |
| F9      | {'volt': 74} |
