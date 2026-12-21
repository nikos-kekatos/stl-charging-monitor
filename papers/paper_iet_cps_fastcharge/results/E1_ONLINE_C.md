# E1 online: prediction at the C1 -> C2 switch (exploratory), experiments/e1_online_eval.py

8802 cycles of 106 cells; JuliaReach 444 s

| verdict     |   False |   True |
|:------------|--------:|-------:|
| excluded    |    4025 |      0 |
| possible    |    3636 |    858 |
| unavoidable |       0 |    283 |

- excluded but observed: 0 []
- unavoidable precision: 1.0
- AUC of the margin (80 % minus first possible throughput): 0.968 [0.9180478168963799, 0.9975518605290137] (cell bootstrap)
- reachability alarm (possible or unavoidable): {'tp': 1141, 'fp': 3636, 'fn': 0}; persistence baseline: {'tp': 1102, 'fp': 36, 'fn': 39}
- first occurrences: 39, flagged at the switch: 39 (unavoidable: 0)
- median throughput between the switch and the observed limit (% SOC): 40.6
- margin threshold (leave-one-policy-out, FA <= 0.01): {'tp': 815, 'fp': 96, 'fn': 326, 'first_occurrences_flagged': 14}
- persistence or margin: {'tp': 1116, 'fp': 118}
