# E1: reachability of the voltage limit before the planned end of each fast step (exploratory)

steps 231; JuliaReach time 22.1 s for all cells

## Verdict against observed voltage-limited steps (cycles 2-5)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     121 |      0 |   121 |
| possible    |      94 |     14 |   108 |
| unavoidable |       0 |      2 |     2 |
| All         |     215 |     16 |   231 |

## Verdict against observed voltage-limited steps (cycles 2-100)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     121 |      0 |   121 |
| possible    |      87 |     21 |   108 |
| unavoidable |       0 |      2 |     2 |
| All         |     208 |     23 |   231 |

- excluded but observed (cycles 2-5): []
- excluded but observed (any): []
- unavoidable but never observed: []
- limit only at the planned end (outside the verdict window): [{'batch': '2017-05-12', 'cell': 6, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-05-12', 'cell': 44, 'policy': '8C(35%)-3.6C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 5, 'policy': '3.6C(2%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 20, 'policy': '4.4C(8%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 24, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 27, 'policy': '4.9C(27%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 30, 'policy': '5.2C(10%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 45, 'policy': '6C(4%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 47, 'policy': '6C(60%)-3C', 'step': 1, 'verdict': 'possible'}]
- AUC of the margin over all steps (observed in cycles 2-100): 0.973453177257525
- observed at a throughput below the first possible one: 0

## Set validity (cycles 2-5, own policy left out of the band)

- coverage median 1.000, mean 1.000; steps below 95 %: 0
- envelope width median 110 mV
- coverage by cycle window (all fast-step samples at the declared current): {'2-5': 1.0, '6-25': 1.0, '26-50': 1.0, '51-75': 1.0, '76-100': 1.0}
- steps with coverage below 95 % by window: {'2-5': 0, '26-50': 0, '51-75': 0, '6-25': 0, '76-100': 0}
- mean fraction below / above the envelope by window: {'below': {'2-5': 0.0, '26-50': 0.0, '51-75': 0.0, '6-25': 0.0, '76-100': 0.0}, 'above': {'2-5': 0.0, '26-50': 0.0, '51-75': 0.0, '6-25': 0.0, '76-100': 0.0}}

- distance from the first possible throughput to the planned end, by observed: {'count': {False: 87.0, True: 21.0}, 'mean': {False: 12.32, True: 31.33}, 'std': {False: 8.15, True: 7.63}, 'min': {False: 1.12, True: 12.71}, '25%': {False: 5.16, True: 27.98}, '50%': {False: 9.86, True: 32.96}, '75%': {False: 18.43, True: 35.28}, 'max': {False: 31.15, True: 50.56}}
