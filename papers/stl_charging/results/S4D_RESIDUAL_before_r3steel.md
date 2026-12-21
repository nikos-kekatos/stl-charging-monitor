# S4d: whole-life false alarms of the model clause and a model-free residual baseline (experiments/s4d_residual.py; steelman r2 M5)

Unedited charges with an enclosure: 89,439 (cells 120). Model-clause false alarms: 30 (0.034 %, Wilson 0.023-0.048 %).
Residual baseline evaluated on 89,439 of them; matched margin m = 26.0 mV (false alarms 0.034 %; at m = 0: 59.928 %).

## False alarms on unedited charges by cycle band

| band     |     n |   model_fa_pct |   res_fa_pct |
|:---------|------:|---------------:|-------------:|
| 11-100   | 10800 |          0.019 |        0.028 |
| 101-400  | 35654 |          0.045 |        0.05  |
| 401-700  | 26646 |          0.026 |        0.019 |
| 701-1000 | 12634 |          0.04  |        0.032 |
| >1000    |  3705 |          0     |        0     |

## Detection of a voltage-sensor bias (cycles 50, 300, 600)

model: rho_model < 0; residual: rho_res < -m at the matched m.

|   cycle |   bias_mV |   n |   model_pct | model_ci   |   residual_pct | residual_ci   |
|--------:|----------:|----:|------------:|:-----------|---------------:|:--------------|
|      50 |         0 | 120 |         0   | 0.0-3.1    |            0   | 0.0-3.1       |
|      50 |        10 | 120 |         0.8 | 0.1-4.6    |            0   | 0.0-3.1       |
|      50 |        20 | 120 |         7.5 | 4.0-13.6   |            0   | 0.0-3.1       |
|      50 |        30 | 120 |        52.5 | 43.6-61.2  |          100   | 96.9-100.0    |
|     300 |         0 | 119 |         0   | 0.0-3.1    |            0   | 0.0-3.1       |
|     300 |        10 | 119 |         0   | 0.0-3.1    |            0   | 0.0-3.1       |
|     300 |        20 | 119 |         7.6 | 4.0-13.8   |            0.8 | 0.1-4.6       |
|     300 |        30 | 119 |        52.1 | 43.2-60.9  |           99.2 | 95.4-99.9     |
|     600 |         0 |  74 |         0   | 0.0-4.9    |            0   | 0.0-4.9       |
|     600 |        10 |  74 |         0   | 0.0-4.9    |            0   | 0.0-4.9       |
|     600 |        20 |  74 |         2.7 | 0.7-9.3    |            0   | 0.0-4.9       |
|     600 |        30 |  74 |        40.5 | 30.1-51.9  |          100   | 95.1-100.0    |

