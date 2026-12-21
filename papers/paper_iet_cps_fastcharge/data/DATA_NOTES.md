# Data notes (method steps 1 and 2), 2026-10-24

## Files

`data/raw/` holds the three Severson et al. 2019 batch files from data.matr.io, downloaded
2026-10-24 by `download_severson.sh`. Sizes match the server's Content-Length. Hashes are in
`raw/SHA256SUMS.txt`.

| File | Bytes | Cells | Labelled | Policies |
|---|---|---|---|---|
| 2017-05-12_batchdata_updated_struct_errorcorrect.mat | 3,025,320,241 | 46 | 46 | 23 |
| 2017-06-30_batchdata_updated_struct_errorcorrect.mat | 2,007,331,155 | 48 | 48 | 43 |
| 2018-04-12_batchdata_updated_struct_errorcorrect.mat | 3,236,690,412 | 46 | 44 | 8 |
| total | | 140 | 138 | |

Source of the counts: `processed/cells.csv` (written by `experiments/preprocess.py`). Excluded:
2018-04-12 cells 23 and 32 (no `cycle_life` value). Every cell lost one record, its first,
which holds no samples (`n_cycles_dropped` = 1 per cell in batch 2017-05-12).

**Reconciled (2026-10-24, red team F1, verified against the authors' code).** 10 of the 138
"labelled" cells carry wrong labels. Batch-1 cells 0-4 stop above 0.88 Ah and continue as batch-2
cells 7, 8, 9, 15, 16; batch-1 cells 8, 10, 12, 13, 22 never reach 0.88 Ah; batch-3 cells 2, 23,
32, 37, 42, 43 are noisy channels. `experiments/cohort.py` applies the rules of the authors'
`Load Data.ipynb` (copy in `reference/severson_LoadData.ipynb`, repo commit 1ef13d27) and writes
`processed/cohort124.csv` with 124 cells. Use only this cohort for RQ1. Batch-2 files also run past
end of life (cell 0: 326 records, life 300), so every statistic must be capped at cycle n.

## Signals (measured, `experiments/inspect_mat.py`)

- `t` in minutes, cycle-relative; samples about every 5 s in CC phases, denser at transitions;
  duplicate timestamps occur and are removed (last sample kept).
- `I` in C-rate units (3.6 means 3.6C; nominal 1.1 Ah). Positive means charge.
- `V` in V, clamped by the cycler at 3.600 V (charge) and 2.000 V (discharge).
- `T` in degC, cell surface; about 29 to 36 degC in batch 2017-05-12.
- `Qc`, `Qd` exist in the files but are not kept by `preprocess.py` (needed later for the SOC
  target of each step; add them before the step segmentation is final).

## Charge structure differs by batch

| Feature | 2017-05-12 | 2017-06-30 | 2018-04-12 ("newstructure") |
|---|---|---|---|
| Rest after the fast steps | about 60 s | not yet inspected | about 15 s |
| Step change C1 to C2 | one zero-current sample, then a ramp to C2 | not yet inspected | dip to 1C, then a ramp to C2 |
| Rest between CV and discharge | none | not yet inspected | about 4 s |
| Policies with C2 > C1 | none | 21 cells (e.g. `1C(4%)-6C`) | 3 cells (`3.7C(31%)-5.9C`) |

Consequences:
1. E2 `currentNonIncreasing` is not a protocol invariant. It must become "the measured step
   current matches the declared policy" (`specs/PROPERTIES.md`).
2. The relaxation property C1 uses a 60 s rest in batch 1 and a 15 s rest in batch 3. The two are
   not comparable without a per-batch normalisation, or C1 has to be restricted to a common window
   (the first 15 s).
3. The step segmentation in `experiments/abstract_events.py` was written against batch 1 and must
   be generalised before it runs on batches 2 and 3.

## Policy strings

`policy_readable` is truncated for 6 cells of 2017-06-30 (`80%)-3.6C` x3, `80%)-4C` x2,
`4C(31%)-5` x1). The `policy` field holds `80PER_3_6C`, `80PER_4C`, `4C_31PER_5`, which are
truncated too, so C1 is lost for five of them. Step currents should be measured from the data and
the declared policy used only where it is complete. Batch 3 strings end in `-newstructure`.
In the 124-cell cohort only 2017-06-30 cell 12 (`4C(31%)-5`) remains truncated (the other five are
the continued cells, which take their batch-1 policy). Measured plateaus at 4.0C and 5.5C in cycles
5, 10 and 50 give `4C(31%)-5.5C` (override in `experiments/features_severson.py`).

## Attia et al. 2020 data

BLOCKED (2026-11-16: downloadable again via the data.matr.io API, see ../../paper_stl_charging/lit/SECOND_DATASET_2026-11-16.md). The data.matr.io project pages are a JavaScript app whose API no longer answers
(`/1/api/v1/folder/...` returns nothing). The Severson file ids still resolve
(`/1/api/v1/file/<id>/download` to `/assetstore/...`), but no Attia file ids were found.

## Attia et al. 2020 validation batch: pre-processed (2026-11-16)

The BLOCKED note above is out of date. The file was downloaded on 2026-11-16
(`raw/2019-01-24_batchdata_updated_struct_errorcorrect.mat`, hash in `raw/SHA256SUMS_attia.txt`) and
pre-processed into `processed_attia/` with `PREPROC_OUT=data/processed_attia experiments/preprocess.py`.
Default output of `preprocess.py` is still `processed/`. Details, tables and plots are in
`processed_attia/ATTIA_NOTES.md`. In short:

- 45 cells, 9 four-step policies x 5 replicates, all labelled, `cycle_life` 443-1166. 45 kept,
  0 excluded. Channels 46 and 5 (failed/restarted) are not in the file, and neither is channel 4.
  Flags in `processed_attia/attia_features.csv`: `arbin_stop` (cells 38, 40 = channels 45, 48, each with
  two one-cycle capacity drops), `anomalous_prediction` (cell 2 = channel 12), thermocouple dropout
  (cells 5, 16) or flat reading (cells 21, 31, 38).
- `channel_id` and `barcode` are MATLAB string objects; decode them from `#subsystem#/MCOS`
  (`experiments/attia_features.py`). Cell order is not channel order.
- No empty first record; npz `cycle_no` j = summary cycle j+1.
- Sampling: 5.0 s at the commanded current, 0.6 s in CC1 while V rises, about 0.9 s on the 3.6 V clamp.
- The cycler ends each step on its Qc counter: Qc at the current change is within 1.2 mAh of
  0.22/0.44/0.66/0.88 Ah. Equal adjacent levels (20 cells) still show a current dip at the boundary.
- The integral of the logged current overestimates Qc by up to 100 mAh in aged cycles. Qc is not in
  the npz, so segment steps from the raw Qc (or add it to the npz).
- 1.4 % of cycles hold a single sample with a large negative t (to -44,000 min) that `dedupe` keeps.
- Fast-step contact with 3.6 V starts at a median cycle 597 (0.81 of cycle_life), first in CC4 in 43 of
  45 cells, and then persists to EOL.
