# Adjudication of charges after cycle 100 (experiments/adjudication_analysis.py)

Raters: two independent LLM raters blind to the key (A: Claude Opus, B: Claude Sonnet; same written instructions); disagreements settled by a third LLM adjudicator. Not a human adjudication.

Charges: 199; agreement 187 of 199 (0.940); Cohen's kappa (5 labels) 0.787; kappa on departure vs not 0.618; disagreements sent to the adjudicator 12, unresolved 0.

| stratum | frame | n | kappa | no difference | departure | protective | data | cannot tell | departure 95 % CI |
|---|---|---|---|---|---|---|---|---|---|
| IET-A | 1,682 | 50 | 1.00 | 0 | 6 | 44 | 0 | 0 | 0.06-0.24 |
| IET-B | 11,165 | 50 | 0.70 | 0 | 0 | 45 | 5 | 0 | 0.00-0.07 |
| STL-C | 1,036 | 25 | 0.25 | 0 | 1 | 24 | 0 | 0 | 0.01-0.20 |
| STL-D | 1,312 | 25 | 1.00 | 0 | 1 | 24 | 0 | 0 | 0.01-0.20 |
| STL-E | 2,157 | 25 | 0.00 | 0 | 0 | 25 | 0 | 0 | 0.00-0.13 |
| STL-F | 2,158 | 25 | 0.84 | 0 | 0 | 10 | 15 | 0 | 0.00-0.13 |

Frame-weighted share of departures among the automaton's findings after cycle 100 (IET-A deviation 1,682 and IET-B insufficient 11,165): 0.016

## Monitor verdict vs consensus label (all 199 charges)

Automaton category:

| comp_cat     |   data |   departure |   protective |   All |
|:-------------|-------:|------------:|-------------:|------:|
| deviation    |      0 |           7 |            3 |    10 |
| insufficient |      5 |           1 |          145 |   151 |
| taper        |     15 |           0 |           23 |    38 |
| All          |     20 |           8 |          171 |   199 |

STL adv verdict:

| adv_verdict   |   data |   departure |   protective |   All |
|:--------------|-------:|------------:|-------------:|------:|
| inc           |      0 |           1 |          104 |   105 |
| inc_gap       |     20 |           0 |            0 |    20 |
| sat           |      0 |           0 |           40 |    40 |
| vac           |      0 |           0 |            2 |     2 |
| viol          |      0 |           7 |           25 |    32 |
| All           |     20 |           8 |          171 |   199 |

### IET-A

| row_0              |   departure |   protective |
|:-------------------|------------:|-------------:|
| deviation / inc    |           0 |            2 |
| deviation / viol   |           6 |            0 |
| insufficient / inc |           0 |           40 |
| insufficient / sat |           0 |            2 |

### IET-B

| row_0                  |   data |   protective |
|:-----------------------|-------:|-------------:|
| insufficient / inc     |      0 |           29 |
| insufficient / inc_gap |      5 |            0 |
| insufficient / sat     |      0 |           13 |
| insufficient / vac     |      0 |            2 |
| insufficient / viol    |      0 |            1 |

### STL-C

| row_0               |   departure |   protective |
|:--------------------|------------:|-------------:|
| insufficient / viol |           1 |           11 |
| taper / viol        |           0 |           13 |

### STL-D

| row_0              |   departure |   protective |
|:-------------------|------------:|-------------:|
| deviation / inc    |           1 |            1 |
| insufficient / inc |           0 |           23 |

### STL-E

| row_0              |   protective |
|:-------------------|-------------:|
| insufficient / sat |           25 |

### STL-F

| row_0           |   data |   protective |
|:----------------|-------:|-------------:|
| taper / inc     |      0 |           10 |
| taper / inc_gap |     15 |            0 |

## Disagreements (A vs B)

| ID   | strata   |   A_label |   B_label |   consensus | A_cause                                            | B_cause                                               |
|:-----|:---------|----------:|----------:|------------:|:---------------------------------------------------|:------------------------------------------------------|
| R025 | STL-E    |         1 |         2 |           2 | 1C switch late at 83.2% with current near 1.9C     | early switch and taper at limit                       |
| R028 | STL-F    |         0 |         2 |           2 | follows declaration with final CV at limit         | step down at limit near 80 percent                    |
| R031 | IET-B    |         1 |         2 |           2 | 1C switch late at 83.2% with current near 2.4C     | taper and late switch at limit                        |
| R035 | STL-E    |         1 |         2 |           2 | 1C switch late at 82.3% with current near 4.3C     | taper and pause at limit                              |
| R038 | STL-E    |         1 |         2 |           2 | 1C switch late at 82.4% with current near 2.8C     | taper and pause at limit                              |
| R043 | IET-B    |         1 |         2 |           2 | 1C switch late at 82.4% with current near 2.4C     | early switch at 3.6 V and taper                       |
| R045 | STL-C    |         1 |         2 |           2 | 1C switch late at 83.3% with current near 1.5C     | taper and switch at limit                             |
| R053 | STL-C    |         2 |         1 |           2 | slow ramp after switch reaches 3.598 V by band end | slow current ramp after pause with V 3.52 below band  |
| R075 | STL-C    |         1 |         2 |           2 | resumed below 1C at 3.55 V then overshoot 3.626 V  | early step-down at limit; truncated end after limit   |
| R089 | IET-B    |         2 |         3 |           3 | 4.55C plateau begins at 3.600 V then taper         | 300 s log pause at 80 percent; earlier step at limit  |
| R121 | STL-C    |         1 |         2 |           2 | C2 ramps below 3C at 3.51 V; overshoot 3.624 V     | taper from limit; slow ramp inside switching band     |
| R140 | STL-F    |         2 |         3 |           3 | taper of 6C step after voltage reaches limit       | 29000 s log gap in rest at 80%; rest taper protective |

