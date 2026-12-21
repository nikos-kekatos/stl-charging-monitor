# E1: reachability of the voltage limit before the planned end of each fast step (exploratory)

steps 231; JuliaReach time 21.4 s for all cells

## Verdict against observed voltage-limited steps (cycles 2-5)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     162 |      1 |   163 |
| possible    |      53 |     12 |    65 |
| unavoidable |       0 |      3 |     3 |
| All         |     215 |     16 |   231 |

## Verdict against observed voltage-limited steps (cycles 2-100)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     162 |      1 |   163 |
| possible    |      46 |     19 |    65 |
| unavoidable |       0 |      3 |     3 |
| All         |     208 |     23 |   231 |

- excluded but observed (cycles 2-5): [{'batch': '2017-05-12', 'cell': 20, 'policy': '5.4C(80%)-5.4C', 'step': 1}]
- excluded but observed (any): [{'batch': '2017-05-12', 'cell': 20, 'policy': '5.4C(80%)-5.4C', 'step': 1, 'q_first_vlim': 77.6}]
- unavoidable but never observed: []
- limit only at the planned end (outside the verdict window): [{'batch': '2017-05-12', 'cell': 6, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'excluded'}, {'batch': '2017-05-12', 'cell': 44, 'policy': '8C(35%)-3.6C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 5, 'policy': '3.6C(2%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 20, 'policy': '4.4C(8%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 24, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 27, 'policy': '4.9C(27%)-4.75C', 'step': 2, 'verdict': 'excluded'}, {'batch': '2017-06-30', 'cell': 30, 'policy': '5.2C(10%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 45, 'policy': '6C(4%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 47, 'policy': '6C(60%)-3C', 'step': 1, 'verdict': 'possible'}]
- AUC of the margin over all steps (observed in cycles 2-100): 0.9588210702341137
- observed at a throughput below the first possible one: 0

## Set validity (cycles 2-5, own policy left out of the band)

- coverage median 1.000, mean 0.997; steps below 95 %: 5
- envelope width median 81 mV
- coverage by cycle window (all fast-step samples at the declared current): {'2-5': 0.996434972915697, '6-25': 0.9966109706722568, '26-50': 0.9958159406767175, '51-75': 0.9939879290846251, '76-100': 0.9911542194603876}
- steps with coverage below 95 % by window: {'2-5': 5, '26-50': 6, '51-75': 5, '6-25': 5, '76-100': 6}
- mean fraction below / above the envelope by window: {'below': {'2-5': 0.0005, '26-50': 0.0004, '51-75': 0.0002, '6-25': 0.0008, '76-100': 0.0002}, 'above': {'2-5': 0.0021, '26-50': 0.0024, '51-75': 0.0035, '6-25': 0.0018, '76-100': 0.0053}}

- distance from the first possible throughput to the planned end, by observed: {'count': {False: 46.0, True: 19.0}, 'mean': {False: 12.0, True: 26.04}, 'std': {False: 6.35, True: 6.48}, 'min': {False: 2.7, True: 15.27}, '25%': {False: 8.84, True: 23.11}, '50%': {False: 9.36, True: 24.68}, '75%': {False: 17.09, True: 31.22}, 'max': {False: 23.68, True: 41.72}}
