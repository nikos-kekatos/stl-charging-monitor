# Online corner and JuliaReach verdicts against the observed limit (variant D, at the switch)

experiments/rf_reach402.py (rf_reach_checks.online('_D'); inputs data/processed/ecm/online_problems_D.json, online_results_D.json; obs = obs_vlim)

cycles: 8802; observed limited cycles: 1141

## Corner verdict x observed limit

| corner      |   False |   True |
|:------------|--------:|-------:|
| excluded    |    4987 |      0 |
| possible    |    2674 |    739 |
| unavoidable |       0 |    402 |

## JuliaReach verdict x observed limit

| julia       |   False |   True |
|:------------|--------:|-------:|
| excluded    |    4787 |      0 |
| possible    |    2874 |    850 |
| unavoidable |       0 |    291 |

## (JuliaReach, corner) x observed limit

|                                |   False |   True |
|:-------------------------------|--------:|-------:|
| ('excluded', 'excluded')       |    4787 |      0 |
| ('possible', 'excluded')       |     200 |      0 |
| ('possible', 'possible')       |    2674 |    739 |
| ('possible', 'unavoidable')    |       0 |    111 |
| ('unavoidable', 'unavoidable') |       0 |    291 |

- corner unavoidable: 402, of which observed: 402
- corner excluded: 4987, of which observed: 0
- JuliaReach possible / corner unavoidable: 111, of which observed: 111
