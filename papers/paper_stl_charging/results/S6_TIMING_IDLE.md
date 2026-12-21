# S6 monitoring cost on an idle machine (2026-12-21)

Run: `EXCLUSIVE=1 tools/heavy_gate.sh run "stl_charging:s6_timing_idle" -- env NAME=base_idle_20261221 python experiments/s6_sensitivity.py --workers 4`
(exclusive gate: no other gated job; CPU about 90 % idle at start). Monitor: experiments/stl_monitor.py v6, baseline constants.
Machine: Apple M4 Pro, 12 cores, 24 GB, macOS 15.3.2, Python 3.14.8 (../paper_iet_cps_fastcharge/.venv). Log: experiments/s6_timing_idle_20261221.log.
Output: results/s6/base_idle_20261221.csv.gz (8,768 charges, every 10th cycle from 30 on, 120 cells).

| Run | Charges | Median ms/charge | p95 ms/charge | us per raw sample (sum/sum) | Median raw samples |
|---|---|---|---|---|---|
| base (2026-11-15, machine not idle) | 8,768 | 1.21 | 1.81 | 2.38 | 543 |
| base_idle_20261221 | 8,768 | 1.20 | 1.60 | 2.27 | 543 |

Verdicts of the two runs are identical on all 8,768 charges.
