# HUST batch notes (2026-11-16)

Source: Ma et al. 2022, Energy Environ. Sci. 15, 4083-4094, doi:10.1039/D2EE01676A; data doi:10.17632/nsc7hnsg4s
(Mendeley, CC BY 4.0). our_data.zip 1,188,136,932 bytes, sha256 in data/raw/hust/our_data.zip.sha256
(data/download_hust.sh). Converted by experiments/hust_npz.py (restricted unpickler; log data/processed_hust.log).

77 cells, A123 APR18650M1A (1.1 Ah, the Severson/Attia cell model), 146,122 cycles; cycle_life = number of
cycles in the file (1,142-2,689; the files stop at a discharge capacity of about 880 mAh). Sampling 5 s.
No temperature channel (T = NaN in the npz; the monitor uses T only for the dT_dC signal, not in any verdict).

Charge (all cells): 5C (5.497-5.500 A) CC, then 1C CC to 3.6 V and CV to about 55 mA. The switch from 5C to 1C
happens at 858.35 mAh (median over cells of the per-cell median over cycles whose last 5C sample is below
3.59 V; range of cell medians 858.06-859.38 mAh) = 78.0 % of 1.1 Ah. Declared policy 5C(78%)-1C, END_FAST=78.
The declared switch point is read from the data (the paper page was not readable on 2026-11-13).

Between the last 5C sample and the first 1C sample there is an unlogged interval of 31 s (143,022 charges),
32 s (3,048), 30 s (50), 29 s (1) and 5 s (1). The cycler counter does not change over it (a rest). The gap is
below GAP_S = 60 s, so it is not a data gap. The integrated throughput adds the 1C current over it (about
0.86 % of 1.1 Ah ahead of the counter at the start of the 1C step); Q_SRC=qc has no such offset.

CV hold voltage: the maximum voltage of the 1C/CV part of a charge is 3.5962-3.6011 V (all 146,122 charges reach
3.5962 V; median 3.5993 V; 50.4 % of charges stay below 3.5995 V, the Severson VMAX). With VMAX the CV hold of
those charges is not recognised and the decaying CV current reads as extra steps (smoke test, cell 7-5: 1,147
"extra step" deviations). The HUST runs therefore use VMAX_CV = 3.596 V (abstraction_causal.py, 2026-11-16):
a non-fast step at or above VMAX_CV enters CV. Limit events in fast steps keep VMAX = 3.5995 V, LIMIT_TRIG at
VMAX - DV_TRIG = 3.5945 V. Severson and Attia keep VMAX_CV = VMAX (regression unchanged).

Limit-triggered switches: in the second half of life the 5C step ends at 3.598-3.601 V before 78 %, and the
per-cell minimum switch point is 606-776 mAh (cells other than 7-5 and 7-7, below). Share of cycles per cell with
the last 5C sample at or above 3.5945 V: 0.11-0.75 (median 0.36).

Anomalies (kept in the data; listed, not removed):
- cell 7-5 (index 49), cycle 2: the 5C step ends at 27 mAh with V = 3.6002 V (a charge that meets the limit
  at once).
- cell 7-7 (index 51), cycle 2: the 5C step ends at 412 mAh with V = 3.4626 V and a 5 s gap; the only early
  switch below the limit in the batch (a genuine departure from the declared switch).
- cell 6-6 (index 43): cycle 1 switches at 814 mAh with V = 3.6002 V; cycles 2-8 switch on time (858 mAh) with
  the last 5C sample at 3.5949-3.5977 V, so LIMIT_TRIG counts them as limit events (an on-time switch near the
  limit is ambiguous to the observation model).
- cell 1-5 (index 4), cycle 1: on-time switch with the last 5C sample at 3.5965 V (as for 6-6).
