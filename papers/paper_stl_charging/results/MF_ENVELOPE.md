# Model-free voltage-envelope lower bound vs the enclosure (experiments/rf_mf_envelope.py)

87639 predicted charges (cycles > 25, 120 cells), 31930 limited, 144 first episodes; envelope missing for 0 (bound set to 78 %). Miss = q_lo above q_lim + 1 %;
first_miss counts first episodes not flagged or missed. d values were chosen on these evaluation data.

| bound | d (mV) | flag rate | precision | recall limited | misses limited (%) | first-episode misses | slack median | slack p90 |
|---|---|---|---|---|---|---|---|---|
| enclosure q_lo | - | 0.7697 | 0.4734 | 1.0000 | 0 (0.00) | 0 | 13.01 | 33.68 |
| model-free | 0 | 0.3874 | 0.9358 | 0.9951 | 446 (1.40) | 144 | 0.69 | 3.90 |
| model-free | 2 | 0.4062 | 0.8965 | 0.9996 | 47 (0.15) | 14 | 1.30 | 5.32 |
| model-free | 5 | 0.4285 | 0.8502 | 0.9998 | 19 (0.06) | 7 | 2.13 | 6.72 |
| model-free | 10 | 0.4714 | 0.7729 | 1.0000 | 5 (0.02) | 2 | 3.76 | 9.54 |
| model-free | 20 | 0.5582 | 0.6527 | 1.0000 | 0 (0.00) | 0 | 7.19 | 16.85 |
| model-free | 30 | 0.6624 | 0.5500 | 1.0000 | 0 (0.00) | 0 | 10.88 | 23.52 |
| model-free | 40 | 0.7876 | 0.4626 | 1.0000 | 0 (0.00) | 0 | 14.75 | 31.86 |
| model-free | 60 | 0.9394 | 0.3879 | 1.0000 | 0 (0.00) | 0 | 22.88 | 41.95 |
| model-free, matched flag rate | 38.6 | 0.7699 | 0.4732 | 1.0000 | 0 (0.00) | 0 | 14.20 | 31.02 |
| model-free, smallest d without misses | 17 | 0.5313 | 0.6857 | 1.0000 | 0 (0.00) | 0 | 6.14 | 14.15 |

## d chosen on cycles 26-100 (smallest d without a miss there): 4 mV; evaluated on cycles > 100

- model-free: {'n': 78639, 'n_limited': 30864, 'n_first': 138, 'flag_rate': 0.45254898968705093, 'precision': 0.8670619309879735, 'miss_limited': 23, 'first_miss': 8, 'slack_median': 1.8250642479339199}
- enclosure: {'n': 78639, 'n_limited': 30864, 'n_first': 138, 'flag_rate': 0.7886163354060962, 'precision': 0.49767801857585137, 'miss_limited': 0, 'first_miss': 0, 'slack_median': 12.914317984882071}
