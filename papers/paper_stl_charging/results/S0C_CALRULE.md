# S0c: per-cycler calibration rule for V_S and T_R (experiments/s0c_calrule.py; steelman r1 MAJOR 5)

Rule: V_S = floor(q_0.01% of the constant-voltage grid voltage, to 0.1 mV) - 0.1 mV; T_R = round(q_99% of the raw sampling interval in the fast steps) + 1 s (first version with ceil reported in the last column); cycles 1-25 of every cell of the dataset. Frozen constants: V_S = 3.5995 V, T_R = 6 s. Sensitivity analysis only.

|          |   n_vcv |   V_cv_q0.01 |   V_cv_q1 |   V_cv_q50 |   n_dt |   dt_fast_q50 |   dt_fast_q99 |   dt_fast_max |    V_S |   T_R |   T_R_first_version_ceil |
|:---------|--------:|-------------:|----------:|-----------:|-------:|--------------:|--------------:|--------------:|-------:|------:|-------------------------:|
| severson |  944831 |      3.59961 |   3.59978 |    3.60007 | 781969 |         1.111 |         5.028 |         5.045 | 3.5995 |     6 |                        7 |
| attia    |  331117 |      3.59978 |   3.59988 |    3.6     | 230933 |         4.965 |         5.03  |         5.042 | 3.5996 |     6 |                        7 |
| hust     |  464197 |      3.5977  |   3.598   |    3.5993  | 217458 |         5     |         5     |         5     | 3.5976 |     6 |                        6 |

## S1 under the rule's constants (Attia, HUST; integrated throughput)

| dataset   | constants   |   charges |   viol_pct |   inc_pct |   inc_readings_pct |   vac_pct |   sat_pct |   viol_n |
|:----------|:------------|----------:|-----------:|----------:|-------------------:|----------:|----------:|---------:|
| attia     | frozen      |     34863 |      0.115 |     3.56  |              3.56  |     0.703 |    95.623 |       40 |
| attia     | rule        |     34863 |      0.115 |     3.56  |              3.56  |     0.703 |    95.623 |       40 |
| hust      | frozen      |    146122 |      0.001 |    55.974 |             55.974 |     0     |    44.025 |        2 |
| hust      | rule        |    146122 |      0.001 |     1.989 |              1.989 |     0     |    98.009 |        2 |

S2a under the rule (attia): see results/calrule/ATTIA_S2A.md (attia) or results/HUST_S2A_CALRULE.md (hust)

S2a under the rule (hust): see results/calrule/ATTIA_S2A.md (attia) or results/HUST_S2A_CALRULE.md (hust)
