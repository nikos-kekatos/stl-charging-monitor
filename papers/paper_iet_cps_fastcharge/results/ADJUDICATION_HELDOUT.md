# Held-out adjudication (experiments/adjudication_heldout_analysis.py)

Attia and HUST charges, rules frozen; raters A (Claude Opus) and B (Claude Sonnet) blind to the key; third LLM adjudicator on disagreements. Not a human adjudication.

Charges 121; agreement 113/121 (0.934); kappa (5 labels) 0.870; kappa departure vs not 1.000; disagreements 8; unresolved 0.

## Consensus labels by monitor category

| monitor category | n | no difference | departure | protective | data | cannot tell | departures [95 % CI] |
|---|---|---|---|---|---|---|---|
| deviation | 1 | 0 | 1 | 0 | 0 | 0 | 1/1 [0.21, 1.00] |
| taper | 40 | 28 | 0 | 12 | 0 | 0 | 0/40 [0.00, 0.09] |
| insufficient | 40 | 0 | 0 | 40 | 0 | 0 | 0/40 [0.00, 0.09] |
| none | 40 | 37 | 0 | 0 | 3 | 0 | 0/40 [0.00, 0.09] |

## Sensitivity: close calls flipped to no difference (H052, H067, H021, H027, H039)

| monitor category | n | no difference | departure | protective | data | cannot tell | departures [95 % CI] |
|---|---|---|---|---|---|---|---|
| deviation | 1 | 0 | 1 | 0 | 0 | 0 | 1/1 [0.21, 1.00] |
| taper | 40 | 30 | 0 | 10 | 0 | 0 | 0/40 [0.00, 0.09] |
| insufficient | 40 | 0 | 0 | 40 | 0 | 0 | 0/40 [0.00, 0.09] |
| none | 40 | 40 | 0 | 0 | 0 | 0 | 0/40 [0.00, 0.09] |

## By dataset and age (consensus)

|                                   |   data |   departure |   no difference |   protective |
|:----------------------------------|-------:|------------:|----------------:|-------------:|
| ('Attia', 'insufficient', 'aged') |      0 |           0 |               0 |           20 |
| ('Attia', 'none', 'aged')         |      1 |           0 |               9 |            0 |
| ('Attia', 'none', 'young')        |      2 |           0 |               8 |            0 |
| ('Attia', 'taper', 'aged')        |      0 |           0 |               1 |            9 |
| ('Attia', 'taper', 'young')       |      0 |           0 |               7 |            3 |
| ('HUST', 'deviation', 'young')    |      0 |           1 |               0 |            0 |
| ('HUST', 'insufficient', 'aged')  |      0 |           0 |               0 |           10 |
| ('HUST', 'insufficient', 'young') |      0 |           0 |               0 |           10 |
| ('HUST', 'none', 'aged')          |      0 |           0 |              10 |            0 |
| ('HUST', 'none', 'young')         |      0 |           0 |              10 |            0 |
| ('HUST', 'taper', 'aged')         |      0 |           0 |              10 |            0 |
| ('HUST', 'taper', 'young')        |      0 |           0 |              10 |            0 |

## Departures (consensus)

| ID   | dataset   | cell_id   |   cycle | cat       | cause                                           |   A |   B |
|:-----|:----------|:----------|--------:|:----------|:------------------------------------------------|----:|----:|
| H074 | HUST      | 7-7       |       2 | deviation | undeclared derating step before the planned end |   1 |   1 |

