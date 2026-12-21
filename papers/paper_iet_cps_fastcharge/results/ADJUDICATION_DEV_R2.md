# Deviation sample, steelman round 2 (experiments/dev_r2_analysis.py)

Raters: two LLM raters blind to the key (A: Claude Opus, B: Claude Sonnet; default sampling settings; same
instructions as the held-out sample, adapted to two-step policies). Not a human adjudication.

Charges 61; agreement 61 of 61; Cohen's kappa (5 labels) 1.000; disagreements 0.

- Severson deviations (after cycle 100, 4.36C cells excluded): 40 charges, departures 36 (0.900), Wilson 95 % 0.769-0.960; labels {'departure': 36, 'protective': 4}
- HUST deviation: 1 charges, departures 1 (1.000), Wilson 95 % 0.207-1.000; labels {'departure': 1}
- all deviations: 41 charges, departures 37 (0.902), Wilson 95 % 0.775-0.961; labels {'departure': 37, 'protective': 4}

Monitor category x consensus label:

|                              |   data |   departure |   no difference |   protective |
|:-----------------------------|-------:|------------:|----------------:|-------------:|
| ('HUST', 'deviation')        |      0 |           1 |               0 |            0 |
| ('Severson', 'deviation')    |      0 |          36 |               0 |            4 |
| ('Severson', 'insufficient') |      0 |           0 |               0 |            7 |
| ('Severson', 'none')         |      0 |           0 |               6 |            0 |
| ('Severson', 'taper')        |      1 |           0 |               1 |            5 |

Deviation cause x consensus label:

| cause                                               |   departure |   protective |
|:----------------------------------------------------|------------:|-------------:|
| C2 step not delivered (voltage limit at the switch) |          23 |            0 |
| level outside band                                  |           1 |            0 |
| start outside band                                  |          12 |            2 |
| undeclared derating step before the planned end     |           1 |            2 |

Frame (Severson after cycle 100, 120 cells): results/adjudication_dev_r2/frame_sizes.csv (deviation 333 unseen + 10 in earlier samples).

