# Experiment 4d: current-sensor gain spoofing on recorded UConn charges

experiments/uconn/spoof.py; groups G1, G2, G3, G4, G5, G16, G17, G23; reference N = 10 previous charges (SELF) or the other cells of the group in the same file (FLEET).

Charges: 53656 first-life charges, 24 cells; calibration cells: G1C1, G2C1, G3C1, G4C1, G5C1, G16C1, G17C1, G23C1.
R0 (instantaneous, ohm): median 0.0208, IQR 0.0203-0.0228.

Natural spread on unattacked charges (calibration cells), per cent quantiles:

|       |   self_V |   self_q |   fleet_V |   fleet_q |
|------:|---------:|---------:|----------:|----------:|
| 0.005 | -0.00631 | -0.02363 |  -0.03206 |  -0.42427 |
| 0.05  | -0.00036 | -0.0135  |  -0.01532 |  -0.19601 |
| 0.5   |  0.00038 | -0.00294 |   0.00034 |   5e-05   |
| 0.95  |  0.00139 |  0.00144 |   0.02386 |   0.52032 |
| 0.995 |  0.00212 |  0.05232 |   0.04759 |   1.17428 |

## Target false-alarm rate 1 % (thresholds from calibration cells)

SELF thV 2.12 mV, thq 2.36 %; FLEET thV 47.59 mV, thq 42.43 %.

Rate of alarms on the test cells ('none' = false alarms):

| case       |   self_V |   self_q |   self_any |   fleet_V |   fleet_q |   fleet_any |     n |
|:-----------|---------:|---------:|-----------:|----------:|----------:|------------:|------:|
| k1.02      |    96.61 |    78.68 |      96.61 |      1.7  |      3.06 |        3.06 |  6997 |
| k1.02_noR0 |    61.87 |    44.9  |      73.03 |      1.31 |      2.87 |        2.87 |  6997 |
| k1.03      |    97.27 |    96.5  |      97.3  |      1.96 |      3.32 |        3.32 |  6997 |
| k1.03_noR0 |    92.84 |    96.2  |      96.28 |      1.33 |      2.99 |        2.99 |  6997 |
| k1.05      |    97.87 |    97.38 |      97.91 |      2.56 |      3.77 |        3.8  |  6997 |
| k1.05_noR0 |    96.9  |    97.31 |      97.31 |      1.5  |      3.14 |        3.14 |  6997 |
| k1.08      |    97.71 |    97.7  |      97.71 |      3.43 |      4.63 |        4.76 |  6997 |
| k1.08_noR0 |    97.57 |    98.11 |      98.11 |      1.72 |      3.52 |        3.52 |  6997 |
| none       |     0.61 |     0.68 |       0.98 |      1.23 |      2.67 |        2.67 | 34943 |

## Target false-alarm rate 0.1 % (thresholds from calibration cells)

SELF thV 2.85 mV, thq 3.63 %; FLEET thV 52.63 mV, thq 47.23 %.

Rate of alarms on the test cells ('none' = false alarms):

| case       |   self_V |   self_q |   self_any |   fleet_V |   fleet_q |   fleet_any |     n |
|:-----------|---------:|---------:|-----------:|----------:|----------:|------------:|------:|
| k1.02      |    96.4  |    22.67 |      96.4  |      1.01 |      2.36 |        2.36 |  6997 |
| k1.02_noR0 |    11.59 |     3.64 |      13.68 |      0.8  |      2.2  |        2.2  |  6997 |
| k1.03      |    97.07 |    72.22 |      97.07 |      1.16 |      2.5  |        2.5  |  6997 |
| k1.03_noR0 |    67.17 |    22.77 |      72.8  |      0.87 |      2.32 |        2.32 |  6997 |
| k1.05      |    97.84 |    96.73 |      97.86 |      1.61 |      2.82 |        2.84 |  6997 |
| k1.05_noR0 |    95.53 |    96.47 |      96.64 |      0.9  |      2.39 |        2.39 |  6997 |
| k1.08      |    97.71 |    97.67 |      97.71 |      2.33 |      3.46 |        3.53 |  6997 |
| k1.08_noR0 |    97.33 |    97.63 |      97.63 |      0.99 |      2.6  |        2.6  |  6997 |
| none       |     0.08 |     0.09 |       0.15 |      0.79 |      2.08 |        2.08 | 34943 |

