# Threshold sweep, Severson after cycle 100, 120 cells (experiments/threshold_sweep_table.py)

One threshold changed at a time from the paper configuration; outputs of experiments/run_threshold_sweep.sh.

| variant                                                                  |   charges |   deviation % |   insufficient % |   taper % |   none % |
|:-------------------------------------------------------------------------|----------:|--------------:|-----------------:|----------:|---------:|
| paper configuration (DV_TRIG 5 mV, two samples, onset 2, CV at 3.5995 V) |     78639 |          0.44 |            15.9  |     36.54 |    47.12 |
| step-down window 3 mV                                                    |     78639 |          0.59 |            15.75 |     35.03 |    48.63 |
| step-down window 8 mV                                                    |     78639 |          0.4  |            15.94 |     38.9  |    44.76 |
| limit event after one sample                                             |     78639 |          0.4  |            15.93 |     36.54 |    47.12 |
| limit event after three samples                                          |     78639 |          0.45 |            15.89 |     36.54 |    47.12 |
| observed onset with one sample                                           |     78639 |          0.44 |            15.2  |     37.24 |    47.12 |
| observed onset with three samples                                        |     78639 |          0.44 |            16.96 |     35.48 |    47.12 |
| constant voltage from 3.596 V                                            |     78639 |          0.44 |            15.9  |     36.54 |    47.12 |
| constant voltage from 3.598 V                                            |     78639 |          0.44 |            15.9  |     36.54 |    47.12 |

