# E1 online: prediction at the C1 -> C2 switch (exploratory), experiments/e1_online_eval.py

8802 cycles of 106 cells; JuliaReach 462 s

| verdict     |   False |   True |
|:------------|--------:|-------:|
| excluded    |    4787 |      0 |
| possible    |    2874 |    850 |
| unavoidable |       0 |    291 |

- excluded but observed: 0 []
- unavoidable precision: 1.0
- AUC of the margin (80 % minus first possible throughput): 0.975 [0.9340849635355419, 0.9981632542632065] (cell bootstrap)
- reachability alarm (possible or unavoidable): {'tp': 1141, 'fp': 2874, 'fn': 0}; persistence baseline: {'tp': 1102, 'fp': 36, 'fn': 39}
- first occurrences: 39, flagged at the switch: 39 (unavoidable: 0)
- median throughput between the switch and the observed limit (% SOC): 40.6
- margin threshold (leave-one-policy-out, FA <= 0.01): {'tp': 793, 'fp': 130, 'fn': 348, 'first_occurrences_flagged': 15}
- persistence or margin: {'tp': 1117, 'fp': 152}
