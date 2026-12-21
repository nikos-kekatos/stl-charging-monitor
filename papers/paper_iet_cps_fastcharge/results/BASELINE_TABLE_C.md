# Checker baseline through the same decision table (experiments/baseline_table.py)

QMT = throughput-aware checker with one-sample memory (allowance 1 s, hold 1 s, eps 2 %), limit threshold 3.5945 V, gap rule 60 s; automaton = cached paper runs.

## Severson: 90,639 charges; agreement 0.912; kappa 0.849

rows: automaton, columns: QMT

| auto         |   deviation |   insufficient |   none |   taper |   All |
|:-------------|------------:|---------------:|-------:|--------:|------:|
| deviation    |         286 |             43 |      0 |      14 |   343 |
| insufficient |          17 |           5607 |     12 |    6938 | 12574 |
| none         |           1 |              2 |  46646 |       6 | 46655 |
| taper        |           0 |            983 |      0 |   30084 | 31067 |
| All          |         304 |           6635 |  46658 |   37042 | 90639 |

McNemar deviation (auto only / QMT only / p): 57 / 18 / 7.24e-06; finding: 6964 / 986 / 0

Shares after cycle 100:

|              |   automaton |    QMT |
|:-------------|------------:|-------:|
| none         |      0.4712 | 0.4713 |
| taper        |      0.3654 | 0.441  |
| insufficient |      0.159  | 0.0839 |
| deviation    |      0.0044 | 0.0038 |

## Attia: 34,863 charges; agreement 0.966; kappa 0.930

rows: automaton, columns: QMT

| auto         |   none |   taper |   All |
|:-------------|-------:|--------:|------:|
| insufficient |      0 |    1180 |  1180 |
| none         |  21765 |       0 | 21765 |
| taper        |      0 |   11918 | 11918 |
| All          |  21765 |   13098 | 34863 |

McNemar deviation (auto only / QMT only / p): 0 / 0 / 1; finding: 1180 / 0 / 0

Shares after cycle 100:

|              |   automaton |    QMT |
|:-------------|------------:|-------:|
| insufficient |      0.0389 | 0      |
| none         |      0.5686 | 0.5686 |
| taper        |      0.3925 | 0.4314 |

## HUST: 146,122 charges; agreement 0.978; kappa 0.959

rows: automaton, columns: QMT

| auto         |   deviation |   insufficient |   none |   taper |    All |
|:-------------|------------:|---------------:|-------:|--------:|-------:|
| deviation    |           1 |              0 |      0 |       0 |      1 |
| insufficient |           0 |          41666 |      0 |    3218 |  44884 |
| none         |           1 |              0 |  88779 |       0 |  88780 |
| taper        |           0 |              0 |      0 |   12457 |  12457 |
| All          |           2 |          41666 |  88779 |   15675 | 146122 |

McNemar deviation (auto only / QMT only / p): 0 / 1 / 1; finding: 3218 / 1 / 0

Shares after cycle 100:

|              |   automaton |    QMT |
|:-------------|------------:|-------:|
| none         |      0.5858 | 0.5858 |
| insufficient |      0.3242 | 0.301  |
| taper        |      0.0899 | 0.1132 |

