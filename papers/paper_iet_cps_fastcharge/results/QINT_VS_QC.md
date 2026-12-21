# Integrated throughput vs the cycler's Qc (Severson and Attia), 2026-11-16

Question: in aged cycles, does the throughput the monitors integrate from the logged current run
ahead of the cycler's charge counter Qc, as it does in the Attia batch?

Script: `experiments/qint_vs_qc.py` (run through `tools/heavy_gate.sh`). Output: `results/qint_vs_qc.csv`
and `results/qint_vs_qc.log`.

- q_int = 100 * cumsum(clip(I[1:], 0) * diff(60 t)) / 3600, in % of 1.1 Ah, over `charge_window`. This is
  the formula in `fault_injection.py` (`model_v`) and `rf_adjudication_sample.py` (`plot`). It is applied
  to de-duplicated samples, as in the npz files.
- q_Qc = 100 * Qc / 1.1, with Qc read from the raw file.
- Cells: 12 cohort cells, none of them continued cells.
  - 2017-05-12: 9, 23, 34, 40
  - 2017-06-30: 6, 22, 33, 47
  - 2018-04-12: 0, 3, 6, 22
- Raw cycles 50, 300, 600 and cycle_life - 1. Cycle 600 is missing where the cell's life is shorter
  (batch 2 has 1 of 4 cells that old).
- Q1 change: the last sample before the first current jump |dI| > 0.3C (after t = 0.05 min).
- 80 % switch: the first sample with Qc >= 0.88 Ah.

## Severson: q_int - q_Qc, in % points

| Age | n | at Q1 change: median / max abs | at Qc = 80 %: median / max abs |
|---|---|---|---|
| cycle 50 | 12 | 0.00 / 0.03 | 0.01 / 0.14 |
| cycle 300 | 12 | 0.00 / 0.05 | 0.00 / 1.12 |
| cycle 600 | 9 | 0.00 / 0.00 | 0.00 / 2.60 |
| cycle_life - 1 | 12 | 0.00 / 0.78 | -0.08 / 3.86 |

Per batch at the 80 % switch:

| Batch | Age range | Max abs (% points) | Direction |
|---|---|---|---|
| 2017-05-12 | all ages | 0.25 | q_int slightly below Qc at EOL (-0.19 to -0.25) |
| 2017-06-30 | all ages | 0.12 | q_int slightly below Qc at EOL |
| 2018-04-12, cycles 50-600 | except cell 6 | 0.01 | none |
| 2018-04-12, cell 6 (3.7C(31%)-5.9C) | 50 / 300 / 600 / 665 | 0.14 / 1.12 / 2.60 / 3.86 | q_int runs ahead and grows with age |
| 2018-04-12, cycle_life - 1 | 4 cells | 3.86 | +1.75, +3.14, +3.16, +3.86: q_int runs ahead |

The drift appears in batch 3 only, and only once the cell spends long on the 3.6 V clamp. Every
batch-3 cell does this at end of life, and cell 6 (C2 = 5.9C) does it from about cycle 300. Batches 1
and 2 agree within 0.25 % points at every age. In those batches the sign is reversed and small.

## Which quantity matches the declared Q1

The cycler switches C1 to C2 on its Qc counter. In every cycle where the change was detected, Qc at
the change is constant over life and within 0.34 % points of the declared Q1 (median 0.00). Examples:
44.27 for 44 %, 57.82 for 58 %, 59.70 for 60 %, 66.66 for 67 %, 30.84 for 31 %. q_int at the Q1 change
equals Qc within 0.05 % points up to cycle 600 and within 0.78 at cycle_life - 1 (batch 3: +0.78, +0.65).
So both quantities match the declared Q1 at the C1-C2 switch. The discrepancy builds up after the clamp
engages, so it matters for the 80 % (end of fast charge) boundary and for any later step boundary, not
for Q1.

The jump detector misfires in 3 cells at cycle_life - 1: 2017-05-12 cells 34 and 40, and 2017-06-30
cell 33. In those charges a current jump of more than 0.3C happens while the cell is on the clamp
before Q1 (at 19 %, 11 % and 35 %). Those rows compare q_int and Qc at that earlier point, where they
also agree (difference 0.00). The +-0.34-point check on Qc against the declared Q1 excludes them.

## Attia for comparison (same monitor formula, glitch samples dropped)

12 cells (0, 4, ..., 44), q_int - q_Qc in % points:

| Age | n | at 20 %: median / max abs | at 80 %: median / max abs |
|---|---|---|---|
| cycle 50 | 12 | 0.00 / 0.00 | 0.01 / 0.02 |
| cycle 300 | 12 | 0.00 / 0.00 | 0.01 / 0.02 |
| cycle 600 | 11 | 0.00 / 0.00 | 0.02 / 1.74 |
| cycle_life - 1 | 12 | 0.00 / 0.56 | 2.77 / 7.06 |

The trapezoid integral in `data/processed_attia/ATTIA_NOTES.md` gave up to 100 mAh (9 points). The
monitor's right-endpoint sum gives up to 7.1 points. Both batches recorded with the newer Arbin schedule
(2018-04-12 and 2019-01-24) show the drift on the clamp; 2017 batches do not.

## Consequence for the monitors

On Severson batches 1 and 2, q_int can stand in for Qc. On batch 3 and Attia, in aged cycles on the
clamp, the cycler's 80 % switch (Qc = 0.88 Ah) shows up at q_int = 81.8-83.9 % (batch 3, cycle_life - 1)
and at up to 87.1 % (Attia). A monitor that checks "the current changes at 80 %" against q_int sees a
late switch. A window that ends at q_int = 80 % ends before the cycler's step does. Both are artefacts
of integration, not faults. Use Qc where it exists (it is now in the Attia v2 npz).
