# HUST probe (Ma et al. 2022; data 10.17632/nsc7hnsg4s, CC BY 4.0), 2026-11-16

Method: HTTP range reads of `our_data.zip` (1,188,136,932 B, 77 deflated pickles; rz.py), cells 1-2, 2-5, 5-4
only. Pickles loaded with a restricted unpickler (load.py) that allows only the 10-12 numpy/pandas globals
the files reference (listed with pickletools first). Scripts: an.py, tr.py. Data stay in the scratchpad.

Structure: {cell: {"rul": {cycle: int}, "dq": {cycle: mAh}, "data": {cycle: DataFrame}}}; DataFrame columns
Status, Cycle number, Current (mA), Voltage (V), Capacity (mAh, cumulative within the charge), Time (s).
Charge statuses: "Constant current charge" (5C), "Constant current-constant voltage charge" (1C CC, CV 3.6 V,
cut-off about 55 mA). Sampling 5.0 s. No temperature. Cells run to dq of about 880 mAh (80 % of 1.1 Ah).

| cell | cycles | 5C current | 5C step ends (fresh) | first cycle with 5C step ending < 850 mAh | 5C step ends (last cycle) |
|---|---|---|---|---|---|
| 2-5 | 1,386 | 5,497 mA | 858 mAh at 3.593 V | 702 | 655 mAh at 3.600 V |
| 5-4 | 1,962 | 5,500 mA | 859 mAh at 3.547 V | 896 | 613 mAh at 3.600 V |
| 1-2 | 2,678 | 5,497 mA | 858 mAh at 3.564 V | 1,255 | 651 mAh at 3.600 V |

Findings
- The declared switch is at about 858 mAh (78 % of 1.1 Ah; 5.5 A for 561 s), not exactly 80 %. Source of the
  declared value: data only (paper page returned 403 on 2026-11-13).
- In the second half of life (49-54 % of cycles in the three cells), the 5C step ends at 3.600 V before the
  declared switch, and the current drops straight to 1.1 A after an unlogged gap of about 30 s. There is no
  current taper under a clamp inside the 5C step. Every such charge is a protective early step-down.
- The last 5C sample before the step-down is at 3.598-3.601 V, above the LIMIT_TRIG threshold 3.5945 V.
- The Capacity counter is the cycler's throughput, so Q_SRC=qc applies directly.
