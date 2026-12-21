# Experiment 4a: one-step CCCV monitoring on the UConn-MathWorks LFP/Gr dataset

experiments/uconn/one_step.py; declared CC level per group from cycling 1 of one cell (held out elsewhere).

## Declared levels

| group | from cell | C (A) | C-rate (1.2 Ah) |
|---|---|---|---|
| G1 | G1C1 | 6.647 | 5.54 |
| G2 | G2C1 | 6.884 | 5.74 |
| G3 | G3C1 | 4.898 | 4.08 |
| G5 | G5C1 | 5.722 | 4.77 |
| G4 | G4C1 | 6.144 | 5.12 |
| G6 | G6C1 | 5.099 | 4.25 |
| G7 | G7C1 | 5.811 | 4.84 |
| G8 | G8C1 | 5.494 | 4.58 |
| G16 | G16C1 | 5.099 | 4.25 |
| G17 | G17C1 | 5.810 | 4.84 |
| G19 | G19C1 | 4.897 | 4.08 |
| G23 | G23C1 | 4.898 | 4.08 |

## False alarms on unedited charges (declaration file excluded)

| phase       |   charges |   proto |   static |   bms |
|:------------|----------:|--------:|---------:|------:|
| First life  |     76367 |  0.0705 |    0.069 |     0 |
| Second life |     40294 |  0.0111 |    0     |     0 |

First life by group:

| group   |   cells |   charges |   proto |   static |   bms |
|:--------|--------:|----------:|--------:|---------:|------:|
| G1      |       3 |      3249 |  0.0028 |   0      |     0 |
| G16     |       3 |      4565 |  0.0022 |   0      |     0 |
| G17     |       3 |      6887 |  0.0016 |   0      |     0 |
| G19     |       2 |      7276 |  0.0014 |   0      |     0 |
| G2      |       3 |      6067 |  0.0012 |   0      |     0 |
| G23     |       3 |      7021 |  0.0013 |   0      |     0 |
| G3      |       3 |      7591 |  0.0021 |   0      |     0 |
| G4      |       3 |      8500 |  0.0014 |   0      |     0 |
| G5      |       3 |      8523 |  0.0011 |   0      |     0 |
| G6      |       3 |      4407 |  0.3077 |   0.3057 |     0 |
| G7      |       3 |      6535 |  0.2794 |   0.2788 |     0 |
| G8      |       3 |      5746 |  0.3672 |   0.3662 |     0 |

PROTO alarms by obligation:

|                                 |   charges |
|:--------------------------------|----------:|
| ('First life', 'ccHeld')        |      5273 |
| ('First life', 'cvHeld')        |         2 |
| ('First life', 'cvMonotone')    |         2 |
| ('First life', 'endAtCutoff')   |        39 |
| ('First life', 'endBeforeCv')   |        78 |
| ('First life', 'levelDeclared') |      5273 |
| ('Second life', 'endAtCutoff')  |        31 |
| ('Second life', 'endBeforeCv')  |       418 |

## Fault injection (middle charge of every first-life file without a PROTO alarm)

| fault   |   n |   proto |   expected_first |   static |   bms |   delay_med_s |   delay_max_s |
|:--------|----:|--------:|-----------------:|---------:|------:|--------------:|--------------:|
| F10     | 300 |   0.77  |            0.77  |    0     |     0 |             8 |             8 |
| F1a     | 300 |   1     |            1     |    1     |     0 |             7 |             7 |
| F1b     | 300 |   1     |            1     |    1     |     1 |             7 |             7 |
| F2      | 300 |   0.993 |            0.993 |    1     |     0 |             8 |             8 |
| F3a     | 300 |   1     |            1     |    0     |     0 |             0 |             0 |
| F3b     | 300 |   1     |            1     |    0     |     0 |             9 |             9 |
| F4      | 300 |   1     |            1     |    0     |     0 |             0 |             0 |
| F5      | 300 |   1     |            0.937 |    0.937 |     0 |            90 |            90 |
| F6      | 300 |   1     |            1     |    1     |     0 |             8 |             8 |
| F8      | 300 |   0     |            0     |    0     |     0 |           nan |           nan |
| F9      | 300 |   1     |            0     |    0     |     1 |             9 |             9 |

