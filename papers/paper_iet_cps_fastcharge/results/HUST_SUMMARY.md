# HUST summary (experiments/hust_summary.py)

Share of charges (%) by category. taper = voltage-limited fast step with no verdict (protective); clean = no category. Caches: experiments/out/hust_categories{,_qc}/.

## int (integrated current): 77 cells, 146122 charges; deviation 1, insufficient 44884, taper 12457, voltage-limited 57341

| cycles    |   charges |   vlim |   deviation |   insufficient |   taper |   clean |
|:----------|----------:|-------:|------------:|---------------:|--------:|--------:|
| 1-100     |      7700 |   0.13 |        0.01 |           0.03 |    0.1  |   99.86 |
| 101-500   |     30800 |   0.1  |        0    |           0    |    0.1  |   99.9  |
| 501-1000  |     38500 |  15.89 |        0    |           5.98 |    9.91 |   84.11 |
| 1001-1500 |     36633 |  57.51 |        0    |          41.46 |   16.05 |   42.49 |
| 1501-2000 |     23460 |  89.88 |        0    |          78.26 |   11.62 |   10.12 |
| 2001-end  |      9029 | 100    |        0    |         100    |    0    |    0    |

Charges with a deviation:

|   cell |   cycle | cause                                           |
|-------:|--------:|:------------------------------------------------|
|     51 |       2 | undeclared derating step before the planned end |

## qc (cycler counter): 77 cells, 146122 charges; deviation 1, insufficient 44349, taper 12992, voltage-limited 57341

| cycles    |   charges |   vlim |   deviation |   insufficient |   taper |   clean |
|:----------|----------:|-------:|------------:|---------------:|--------:|--------:|
| 1-100     |      7700 |   0.13 |        0.01 |           0.03 |    0.1  |   99.86 |
| 101-500   |     30800 |   0.1  |        0    |           0    |    0.1  |   99.9  |
| 501-1000  |     38500 |  15.89 |        0    |           5.7  |   10.19 |   84.11 |
| 1001-1500 |     36633 |  57.51 |        0    |          40.67 |   16.85 |   42.49 |
| 1501-2000 |     23460 |  89.88 |        0    |          77.7  |   12.18 |   10.12 |
| 2001-end  |      9029 | 100    |        0    |          99.98 |    0.02 |    0    |

Charges with a deviation:

|   cell |   cycle | cause                                           |
|-------:|--------:|:------------------------------------------------|
|     51 |       2 | undeclared derating step before the planned end |

