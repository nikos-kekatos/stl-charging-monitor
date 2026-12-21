# Cell clustering of the deviation evidence (experiments/r3_cluster.py)

Deviation sample (round 2): 37 of 41 departures (0.902); cells 9; cell-cluster bootstrap 95 % interval 0.500-1.000

Without the step-down cells: 5 of 9

| cell_id       |   sum |   size |
|:--------------|------:|-------:|
| 2017-06-30/22 |    23 |     23 |
| 2017-06-30/17 |     7 |      7 |
| 2017-06-30/27 |     3 |      3 |
| 2017-06-30/21 |     2 |      2 |
| 2017-06-30/40 |     0 |      2 |
| 2017-05-12/0  |     1 |      1 |
| 2017-05-12/16 |     0 |      1 |
| 2017-05-12/17 |     0 |      1 |
| 7-7           |     1 |      1 |

Deviations after cycle 100 (paper configuration, 4.36C cells excluded): 343 in 25 cells; top five cells 305; in the four step-down cells 210; without them 133 in 22 cells

| cell_id       |   0 |
|:--------------|----:|
| 2017-06-30/22 | 150 |
| 2017-06-30/27 |  58 |
| 2017-06-30/17 |  42 |
| 2017-06-30/40 |  37 |
| 2017-06-30/21 |  18 |
| 2017-05-12/0  |  11 |
| 2017-05-12/19 |   4 |
| 2017-05-12/6  |   4 |
| 2017-05-12/16 |   2 |
| 2017-05-12/18 |   2 |

Causes in the step-down cells:

|                                                                          |   0 |
|:-------------------------------------------------------------------------|----:|
| ('2017-06-30/17', 'level outside band')                                  |   3 |
| ('2017-06-30/17', 'start outside band')                                  |  39 |
| ('2017-06-30/21', 'start outside band')                                  |  18 |
| ('2017-06-30/22', 'C2 step not delivered (voltage limit at the switch)') | 149 |
| ('2017-06-30/22', 'start outside band')                                  |   1 |

