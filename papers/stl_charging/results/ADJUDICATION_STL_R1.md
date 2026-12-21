# Round-1 STL adjudication: adv-satisfied charges after a limit contact (experiments/adjudication_stl_r1.py)

Raters: A Claude Opus, B Claude Sonnet (blind, same instructions); disagreements settled by a third LLM. Not a human adjudication.

Charges 60; agreement 57 of 60; Cohen's kappa (5 labels) 0.000; kappa departure vs not nan; departures by consensus 0 (95 % Wilson 0.000-0.060); charges that any rater called a departure 0.

## Consensus label by stratum

| stratum          |   no difference |   protective |   All |
|:-----------------|----------------:|-------------:|------:|
| attia 101-700    |               1 |            6 |     7 |
| attia 701-end    |               0 |            8 |     8 |
| hust 101-1500    |               0 |            7 |     7 |
| hust 1501-end    |               0 |            8 |     8 |
| severson 101-400 |               2 |            8 |    10 |
| severson 401-700 |               0 |           10 |    10 |
| severson 701-end |               0 |           10 |    10 |
| All              |               3 |           57 |    60 |

- severson: n 30, departures 0, Wilson 0.000-0.114, frame 19399
- attia: n 15, departures 0, Wilson 0.000-0.204, frame 6547
- hust: n 15, departures 0, Wilson 0.000-0.204, frame 23390

## Rater labels (A x B)

|   A_label |   2 |
|----------:|----:|
|         0 |   3 |
|         2 |  57 |

## Disagreements and low-confidence ratings

| ID   | stratum          |   A_label | A_confidence   | A_cause                                         |   B_label | B_confidence   | B_cause                                                   |   consensus |
|:-----|:-----------------|----------:|:---------------|:------------------------------------------------|----------:|:---------------|:----------------------------------------------------------|------------:|
| S004 | attia 101-700    |         0 | high           | all steps and switches in band                  |         2 | high           | taper at 3.6 V limit only                                 |           0 |
| S007 | hust 101-1500    |         2 | high           | 5C cut at 3.6 V at 74.4% then 1C                |         2 | low            | drop to 1C after 3.6 V with 31 s gap                      |           2 |
| S008 | hust 101-1500    |         2 | high           | 5C cut at 3.6 V at 69.4% then 1C                |         2 | low            | drop to 1C after 3.6 V with 31 s gap                      |           2 |
| S013 | severson 701-end |         2 | low            | 1 s current dip at 3.599 V then taper at limit  |         2 | low            | brief current dip at 3.599 V then taper at limit          |           2 |
| S014 | hust 101-1500    |         2 | high           | 5C cut at 3.6 V at 72.5% then 1C                |         2 | low            | drop to 1C after 3.6 V with 31 s gap                      |           2 |
| S016 | hust 1501-end    |         2 | high           | 5C cut at 3.6 V at 67.6% then 1C                |         2 | low            | drop to 1C after 3.6 V with 31 s gap                      |           2 |
| S030 | attia 101-700    |         2 | low            | tapers at 3.6 V from 70% and fast end at 83%    |         2 | high           | taper at 3.6 V limit                                      |           2 |
| S034 | severson 101-400 |         2 | low            | 5.9C tapers at 3.6 V and fast end at 82.3%      |         2 | high           | taper at 3.6 V limit                                      |           2 |
| S045 | severson 101-400 |         2 | low            | 5.5C held at 3.6 V from 22 percent. CV to end   |         2 | low            | taper at limit then long rest and truncated at 77 percent |           2 |
| S046 | severson 401-700 |         2 | high           | 6C and 3C taper at 3.6 V limit                  |         2 | low            | taper at limit then 300 s rest before 1C                  |           2 |
| S056 | severson 101-400 |         0 | high           | levels and switches in band. rest at 80 in band |         2 | high           | cut or taper only at 3.6 V limit                          |           0 |
| S060 | severson 101-400 |         0 | high           | levels and switches in band. rest at 80 in band |         2 | high           | cut or taper only at 3.6 V limit                          |           0 |
