# E1 online: prediction at the C1 -> C2 switch (exploratory), experiments/e1_online_eval.py

8802 cycles of 106 cells; JuliaReach 1420 s

| verdict     |   False |   True |
|:------------|--------:|-------:|
| excluded    |    1715 |      0 |
| possible    |    5871 |    778 |
| unavoidable |      89 |    349 |

- excluded but observed: 0 []
- unavoidable precision: 0.7968036529680366
- AUC of the margin (80 % minus first possible throughput): 0.991
- reachability alarm (possible or unavoidable): {'tp': 1127, 'fp': 5960, 'fn': 0}; persistence baseline: {'tp': 1077, 'fp': 51, 'fn': 50}
- first occurrences: 50, flagged at the switch: 50 (unavoidable: 4)
- median throughput between the switch and the observed limit (% SOC): 42.2
- margin threshold (leave-one-policy-out, FA <= 0.01): {'tp': 903, 'fp': 102, 'fn': 224, 'first_occurrences_flagged': 19}
- persistence or margin: {'tp': 1096, 'fp': 136}
