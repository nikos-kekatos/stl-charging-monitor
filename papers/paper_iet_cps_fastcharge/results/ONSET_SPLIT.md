# Observed-onset rule at 1, 2, 3 samples (experiments/rf_onset_split.py; DEADLINE_FIX=1 POSTLIMIT=1)

## ONSET_MIN = 1

Cycles 1-100:

| category     | cause                            |   cells |   cycles |
|:-------------|:---------------------------------|--------:|---------:|
| deviation    | level outside band               |       4 |      400 |
| insufficient | sampling gap above 60 s          |      10 |       10 |
| insufficient | verdict after the voltage limit  |       4 |       43 |
| taper        | plateau cut by the voltage limit |       1 |       96 |
| taper        | voltage-limited fast step        |      32 |     2253 |

After cycle 100 (cells other than the 4.36C cells): 78639 charges; deviation 343 (0.44 %), insufficient 11955 (15.20 %), taper 29284 (37.24 %)

## ONSET_MIN = 2

Cycles 1-100:

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | level outside band                                   |       4 |      400 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       17 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       4 |       43 |
| taper        | plateau cut by the voltage limit                     |       1 |       79 |
| taper        | voltage-limited fast step                            |      32 |     2253 |

After cycle 100 (cells other than the 4.36C cells): 78639 charges; deviation 343 (0.44 %), insufficient 12504 (15.90 %), taper 28735 (36.54 %)

## ONSET_MIN = 3

Cycles 1-100:

| category     | cause                                                |   cells |   cycles |
|:-------------|:-----------------------------------------------------|--------:|---------:|
| deviation    | level outside band                                   |       4 |      400 |
| insufficient | plateau cut by the voltage limit before confirmation |       1 |       58 |
| insufficient | sampling gap above 60 s                              |      10 |       10 |
| insufficient | verdict after the voltage limit                      |       4 |       43 |
| taper        | plateau cut by the voltage limit                     |       1 |       38 |
| taper        | voltage-limited fast step                            |      32 |     2253 |

After cycle 100 (cells other than the 4.36C cells): 78639 charges; deviation 343 (0.44 %), insufficient 13338 (16.96 %), taper 27901 (35.48 %)

