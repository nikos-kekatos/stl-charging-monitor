# Experiment 4c: runtime overhead of the one-step CCCV monitor

experiments/uconn/overhead/run_overhead.py; Apple M4 Pro, 15.3.2; cc -O2.

Charges: 848 (35 with a violation), samples: 1,214,160.
Verdict agreement Python vs C (obligations, order and times within 1 ms): 848/848.

| implementation | time per sample |
|---|---|
| Python (one_step.proto), performance core | 383 ns |
| C, performance core | 2.76 ns/sample |
| C, efficiency core (taskpolicy -b) | 7.04 ns/sample |

C monitor state: 736 bytes per charge (fixed; the confirmation buffer holds at most 64 samples).
At 1 Hz telemetry one core can monitor about 10^8 cells in real time (C, efficiency core); 512 of the 736 bytes
are the confirmation buffer. Timed while the sweep (exp 4b) used 10 of 12 cores, so the numbers are upper bounds.
