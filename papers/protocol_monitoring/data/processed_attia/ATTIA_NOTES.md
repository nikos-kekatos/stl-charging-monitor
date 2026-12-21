# Attia et al. 2020 validation batch (2019-01-24): pre-processing notes, 2026-11-16

Source: `data/raw/2019-01-24_batchdata_updated_struct_errorcorrect.mat` (SHA-256 in
`data/raw/SHA256SUMS_attia.txt`). Pipeline:

1. `PREPROC_OUT=data/processed_attia .venv/bin/python experiments/preprocess.py <mat>` (run through
   `tools/heavy_gate.sh`, log `data/processed_attia.log`) writes `2019-01-24/cellNNN.npz` and `cells.csv`.
   `PREPROC_OUT` is new; without it the script writes to `data/processed` as before
   (backup of the old script: `experiments/preprocess_before_attia.py`).
2. `.venv/bin/python experiments/attia_features.py` writes `attia_features.csv`,
   `attia_switch_points.csv` (45 cells x 8-14 sampled cycles x 4 boundaries = 1,836 rows) and
   `attia_limit_contact.csv`. Log: `attia_features.log`.
3. `.venv/bin/python experiments/attia_plots.py` writes `plots/cell000_cycle0011.png`,
   `plots/cell000_cycle0857.png`, `plots/cell009_cycle0011.png`, `plots/cell009_cycle0443.png`.

## Cells, policies, labels

- 45 cells, 9 policies x 5 replicates. All 45 have a `cycle_life` label, range 443-1166 (median 774).
  The files hold 530-1231 cycle records per cell, so every cell runs past end of life.
- No empty first record (unlike Severson): all 39,673 records have samples, and npz `cycle_no` j is
  summary cycle j+1. `cycle_life` equals the first summary cycle with `QDischarge` < 0.88 Ah in 43
  cells. The other two are the Arbin-stop cells (see below).
- All 45 policy strings parse as `CC1-CC2-CC3-CC4`, and CC4 matches
  0.2/(1/6 - 0.2/CC1 - 0.2/CC2 - 0.2/CC3) to the 3 or 4 printed digits (`cc4_formula_ok` true for all).

| Policy | Cells | cycle_life min / median / max |
|---|---|---|
| 3.6-6-5.6-4.755 | 1, 2, 18, 20, 30 | 616 / 748 / 907 |
| 4.4-5.6-5.2-4.252 | 5, 8, 24, 40, 43 | 678 / 914 / 1089 |
| 4.8-5.2-5.2-4.16 | 0, 10, 11, 21, 35 | 774 / 864 / 1082 |
| 5.2-5.2-4.8-4.16 | 29, 34, 38, 41, 42 | 775 / 888 / 1166 |
| 6-5.6-4.4-3.834 | 12, 13, 23, 28, 44 | 772 / 829 / 1039 |
| 7-4.8-4.8-3.652 | 16, 17, 19, 32, 37 | 755 / 864 / 992 |
| 8-4.4-4.4-3.94 | 3, 6, 14, 15, 39 | 608 / 707 / 778 |
| 8-6-4.8-3 | 4, 7, 22, 27, 31 | 501 / 560 / 672 |
| 8-7-5.2-2.68 | 9, 25, 26, 33, 36 | 443 / 477 / 600 |

## Channel ids and the cohort notes

`channel_id` and `barcode` are MATLAB `string` objects. h5py returns only an object reference for
them. `attia_features.py` decodes them from `#subsystem#/MCOS` (object id k is MCOS cell k+1; barcodes
are objects 1-45, channel ids objects 46-90). The cells are in file-name order of the channels
(10, 11, ..., 19, 1, 20, ...), not in numeric order. Cell 0 is channel 10, cell 10 is channel 1.

| Cohort note | What the file shows | Action in `attia_features.csv` |
|---|---|---|
| Channel 46 failed | Channel 46 is not in the file | nothing to exclude |
| Channel 5 restarted, no valid start | Channel 5 is not in the file | nothing to exclude |
| (no note) | Channel 4 is not in the file either; 48 - 3 = 45 | none |
| Channels 45, 48: Arbin stops | Cell 38 (ch 45) and cell 40 (ch 48) are the only cells with one-cycle capacity drops of 90-146 mAh that recover on the next cycle (cell 38: cycles 1056, 1097; cell 40: 872, 909). These cycles fall below 0.88 Ah before the labelled `cycle_life` (1166, 1089), so the authors skipped them when labelling | flag `arbin_stop`; keep. Monitors must treat those cycles as interrupted, not aged |
| Channel 12: anomalous prediction | Cell 2 (ch 12). Its data look normal: life 743, no capacity jumps, limit contact at cycle 475 | flag `anomalous_prediction`; keep |
| Thermocouple loses contact | Cell 5: peak charge temperature stays at 30.3-30.8 degC (chamber) from cycle 798 to EOL 914; before that it is 36-40 degC. Cell 16: peak drops from 37.6 to 33.1 degC at about cycle 220 and stays low. Cells 21, 31, 38: the median temperature rise during charge is below 0.5 degC over the whole life, which is implausible at 4-8C, so the sensor is probably not attached properly | flags `thermocouple_dropout` (5, 16) and `thermocouple_flat` (21, 31, 38); keep. Do not use T in pass/fail clauses |

Result: 45 cells kept, 0 excluded. Seven cells carry flags. Peak charge temperatures of replicates
differ by up to 9 degC (e.g. 32.4-41.7 degC in 3.6-6-5.6-4.755), so the thermocouple flags above cover only
the clear cases.

## Protocol measurements

Step boundaries are found in the charge part of each cycle (before the first sample with I < -0.1C)
by searching a +-30 mAh window around each declared switch charge on the cycler's `Qc` counter. The
boundary is the sample with the lowest current in the window: either the near-zero dip or the
first sample of the ramp to the next level. Sampled cycles: 3, 11, every 100th, cycle_life. Sampling
intervals are medians over the samples at the commanded level (I > 0.97 CC_k).

| Quantity | Value |
|---|---|
| Sampling interval in the fast steps, cycle 11 | 5.0 s in CC2-CC4. 0.6 s in CC1 (voltage-triggered logging while V rises from about 2.1 V) |
| Sampling interval at end of life | 5.0 s where the current holds the commanded level. 0.9 s (median) on the 3.6 V clamp, where the current tapers |
| Measured current vs declared step current (cycle 11, 180 steps) | within 0.002C |
| Qc at the current change vs declared 20/40/60/80 % (0.22/0.44/0.66/0.88 Ah) | median 0.0 mAh, 99th percentile 0.2 mAh, maximum 1.2 mAh (1,836 boundaries). The cycler ends each step on its own Qc counter |
| Throughput from integrating the logged current vs declared switch | cycle 11: within 0.9 mAh. At the 80 % switch near EOL: median 2.7 mAh, 95th percentile 72 mAh, maximum 100 mAh too high |
| Time of the 80 % switch | 10.03-10.04 min at cycle 11 (all cells). 16.1-22.3 min at cycle_life |
| Equal adjacent levels | 4 policies, 20 cells: 5.2-5.2 (CC2=CC3 in 4.8-5.2-5.2-4.16, CC1=CC2 in 5.2-5.2-4.8-4.16), 4.8-4.8 (CC2=CC3 in 7-4.8-4.8-3.652), 4.4-4.4 (CC2=CC3 in 8-4.4-4.4-3.94). The current still dips at every equal-level boundary (217 of 217 sampled; median 0.03C at the dip) |
| First fast-step contact with the 3.6 V limit (>= 3 clamp samples with I < 0.97 CC_k before Qc = 0.878 Ah) | median cycle 597 (range 335-846); median 0.81 of cycle_life (range 0.47-0.91); 42-405 cycles before EOL (median 151) |
| Persistence | Once contact starts it stays. The first cycle from which every later cycle has contact is the first contact cycle in 26 cells, and at most 45 cycles later (median 0) |
| Step of first contact | CC4 in 43 cells, CC2 in 2 cells (both 8-7-5.2-2.68). At cycle_life the clamp starts in CC3 (26 cells), CC1 (14, the 8C-first policies), CC4 (4), CC2 (1) |

Per-policy median first-contact cycle: 3.6-6-5.6-4.755 373, 8-7-5.2-2.68 435, 8-6-4.8-3 501,
8-4.4-4.4-3.94 536, 5.2-5.2-4.8-4.16 692, 4.8-5.2-5.2-4.16 695, 6-5.6-4.4-3.834 703,
4.4-5.6-5.2-4.252 710, 7-4.8-4.8-3.652 727.

## Quirks the monitors must handle

1. **Time-stamp glitches.** 574 of 39,673 cycles (1.4 %, every cell) contain a single sample with t of
   about -1,800 to -44,000 min between two normal samples. `dedupe` in `preprocess.py` does not remove
   them, so they are in the npz files. V, I and T at those samples are normal. Drop samples with
   t below the running maximum (`drop_t_glitches` in `attia_features.py`).
2. **No Qc in the npz.** The step boundaries are defined on the cycler's Qc. Integrating the logged
   current reproduces Qc within 1 mAh in young cycles, but in aged cycles on the clamp it runs ahead
   by up to 100 mAh (about 10 %; discharge integrals exceed Qd by about 5 % too). A throughput
   computed from the npz therefore places the switch points too early in aged cells. Either add Qc to
   the npz for this batch or read it from the raw file, as `attia_features.py` does.
3. **Dips are not always logged.** At 24 % of the sampled boundaries the near-zero sample is missing
   and only the ramp (up to 1.7C) is logged. A detector of "I < 0.05C after a plateau" finds all four
   boundaries in only 20-35 % of cycles (checked on cells 0, 3, 9, 40), because a cycle needs all four
   dips logged. Segment by Qc, not by current dips.
4. **Clamp in the fast steps is the normal end-of-life state.** At cycle_life the fast phase lasts
   16-22 min instead of 10, and in the 8-7-5.2-2.68 cells the current is below the declared level in
   all four steps (plot `cell009_cycle0443.png`). The 1C step then starts already on the clamp.
5. **Cells run past EOL** by 23-273 records. Cap every statistic at `cycle_life`.
