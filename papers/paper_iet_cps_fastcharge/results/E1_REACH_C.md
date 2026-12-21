# E1: reachability of the voltage limit before the planned end of each fast step (exploratory)

steps 231; JuliaReach time 22.1 s for all cells

## Verdict against observed voltage-limited steps (cycles 2-5)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     155 |      0 |   155 |
| possible    |      60 |     13 |    73 |
| unavoidable |       0 |      3 |     3 |
| All         |     215 |     16 |   231 |

## Verdict against observed voltage-limited steps (cycles 2-100)

| verdict     |   False |   True |   All |
|:------------|--------:|-------:|------:|
| excluded    |     155 |      0 |   155 |
| possible    |      53 |     20 |    73 |
| unavoidable |       0 |      3 |     3 |
| All         |     208 |     23 |   231 |

- excluded but observed (cycles 2-5): []
- excluded but observed (any): []
- unavoidable but never observed: []
- limit only at the planned end (outside the verdict window): [{'batch': '2017-05-12', 'cell': 6, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'excluded'}, {'batch': '2017-05-12', 'cell': 44, 'policy': '8C(35%)-3.6C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 5, 'policy': '3.6C(2%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 20, 'policy': '4.4C(8%)-4.85C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 24, 'policy': '4.8C(80%)-4.8C', 'step': 1, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 27, 'policy': '4.9C(27%)-4.75C', 'step': 2, 'verdict': 'excluded'}, {'batch': '2017-06-30', 'cell': 30, 'policy': '5.2C(10%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 45, 'policy': '6C(4%)-4.75C', 'step': 2, 'verdict': 'possible'}, {'batch': '2017-06-30', 'cell': 47, 'policy': '6C(60%)-3C', 'step': 1, 'verdict': 'possible'}]
- AUC of the margin over all steps (observed in cycles 2-100): 0.9786789297658863
- observed at a throughput below the first possible one: 0

## Set validity (cycles 2-5, own policy left out of the band)

- coverage median 1.000, mean 0.999; steps below 95 %: 1
- envelope width median 86 mV
- coverage by cycle window (all fast-step samples at the declared current): {'2-5': 0.998960200433745, '6-25': 0.9991285940358017, '26-50': 0.998957259081013, '51-75': 0.99836459643619, '76-100': 0.9959231629927345}
- steps with coverage below 95 % by window: {'2-5': 1, '26-50': 1, '51-75': 2, '6-25': 1, '76-100': 5}
- mean fraction below / above the envelope by window: {'below': {'2-5': 0.0001, '26-50': 0.0001, '51-75': 0.0001, '6-25': 0.0001, '76-100': 0.0001}, 'above': {'2-5': 0.0006, '26-50': 0.0006, '51-75': 0.001, '6-25': 0.0005, '76-100': 0.0024}}

- distance from the first possible throughput to the planned end, by observed: {'count': {False: 53.0, True: 20.0}, 'mean': {False: 11.41, True: 26.28}, 'std': {False: 7.01, True: 7.72}, 'min': {False: 1.39, True: 6.55}, '25%': {False: 4.47, True: 24.06}, '50%': {False: 9.25, True: 25.93}, '75%': {False: 19.32, True: 30.91}, 'max': {False: 23.68, True: 42.47}}
