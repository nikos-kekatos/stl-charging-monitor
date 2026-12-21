# Round-3 adjudication: automaton/checker disagreements and missed departures (experiments/r3_analysis.py)

Raters: Claude Opus (A) and Claude Sonnet (B), blind, default settings; disagreements to a third Claude Opus.

Charges 83; agreement 80/83; kappa 0.930; kappa departure 0.903

| stratum | description | frame | n | cells | departure | protective | no difference | data | cannot tell | Wilson | cell bootstrap |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a | automaton deviation, checker not | 57 | 20 | 8 | 4 | 16 | 0 | 0 | 0 | 0.08-0.42 | 0.00-0.57 |
| b | checker deviation, automaton not | 18 | 18 | 13 | 2 | 0 | 5 | 11 | 0 | 0.03-0.33 | 0.00-0.24 |
| c | automaton insufficient, checker taper | 6,908 | 15 | 11 | 0 | 15 | 0 | 0 | 0 | 0.00-0.20 | 0.00-0.00 |
| d1 | insufficient, deviation under rule R2 | 1,339 | 12 | 10 | 0 | 12 | 0 | 0 | 0 | 0.00-0.24 | 0.00-0.00 |
| d2 | insufficient, insufficient under R2 | 11,165 | 12 | 11 | 0 | 9 | 1 | 2 | 0 | 0.00-0.24 | 0.00-0.00 |
| ctrl_taper | control taper | 27,754 | 3 | 3 | 0 | 2 | 1 | 0 | 0 | 0.00-0.56 | n/a (one charge per cell) |
| ctrl_none | control no finding | 37,049 | 3 | 3 | 0 | 0 | 3 | 0 | 0 | 0.00-0.56 | n/a (one charge per cell) |

Missed departures among insufficient-evidence charges after cycle 100 (d1 + d2 frames, 12,504 charges): point estimate 0.000, conservative upper bound 0.243 (frame-weighted upper Wilson bounds), i.e. at most about 3032 charges

## Labels by stratum and rater

|                   |   0 |   1 |   2 |   3 |
|:------------------|----:|----:|----:|----:|
| ('a', 1)          |   0 |   3 |   1 |   0 |
| ('a', 2)          |   0 |   0 |  16 |   0 |
| ('b', 0)          |   5 |   0 |   0 |   0 |
| ('b', 1)          |   0 |   2 |   0 |   0 |
| ('b', 3)          |   0 |   0 |   0 |  11 |
| ('c', 2)          |   0 |   0 |  15 |   0 |
| ('ctrl_none', 0)  |   3 |   0 |   0 |   0 |
| ('ctrl_taper', 0) |   1 |   0 |   0 |   0 |
| ('ctrl_taper', 2) |   0 |   0 |   2 |   0 |
| ('d1', 2)         |   0 |   0 |  12 |   0 |
| ('d2', 0)         |   1 |   0 |   0 |   0 |
| ('d2', 2)         |   0 |   0 |   9 |   0 |
| ('d2', 3)         |   0 |   0 |   2 |   0 |

