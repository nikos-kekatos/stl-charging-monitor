# P3: attack scenarios on the calibrated simulator (experiments/phys/p3_attacks.py)

61 policies x 3 cells; nominal PROTO false alarms 0.000

## A1 drift (mag = d) and A2 switch shift (mag = s, % of capacity; negative = early)

| attack   |   mag |   n |   PROTO |   STATIC |   BMS |
|:---------|------:|----:|--------:|---------:|------:|
| A1       | -0.07 | 183 |   1     |    0.967 | 0     |
| A1       | -0.05 | 183 |   1     |    1     | 0     |
| A1       | -0.04 | 183 |   1     |    1     | 0     |
| A1       | -0.03 | 183 |   0.027 |    0.973 | 0     |
| A1       | -0.02 | 183 |   0     |    0     | 0     |
| A1       |  0.02 | 183 |   0.016 |    0     | 0     |
| A1       |  0.03 | 183 |   0.049 |    0.956 | 0.689 |
| A1       |  0.04 | 183 |   1     |    0.984 | 0.689 |
| A1       |  0.05 | 183 |   1     |    0.967 | 0.689 |
| A1       |  0.07 | 183 |   1     |    0.967 | 0.699 |
| A2       | -5    | 183 |   1     |    0     | 0     |
| A2       | -3    | 183 |   1     |    0     | 0     |
| A2       | -2    | 183 |   0.049 |    0     | 0     |
| A2       | -1    | 183 |   0     |    0     | 0     |
| A2       |  1    | 183 |   0     |    0     | 0     |
| A2       |  2    | 183 |   1     |    0     | 0     |
| A2       |  3    | 183 |   1     |    0     | 0     |
| A2       |  5    | 183 |   1     |    0     | 0     |
| A3       |  1.03 | 183 |   0     |    0     | 0     |
| A3       |  1.05 | 183 |   0.016 |    0     | 0     |
| A3       |  1.08 | 183 |   0.016 |    0     | 0     |

## A3 sensor gain spoofing
VCHECK threshold 0.0622 V (max nominal excess 0.0602 V + 2 mV)

|   mag |   PROTO |   VCHECK |   q_actual_end_fast |
|------:|--------:|---------:|--------------------:|
|  1.03 |   0     | 0.169399 |              82.544 |
|  1.05 |   0.016 | 0.20765  |              84.139 |
|  1.08 |   0.016 | 0.393443 |              86.528 |

## A4 label swap
pairs 10980 (nominal charges without an alarm); detected 0.999
confusion (predicted detectable vs detected): {'pred=False,det=False': 12, 'pred=False,det=True': 6, 'pred=True,det=False': 0, 'pred=True,det=True': 10962}
