# Signal temporal logic monitoring of fast-charging protocols of lithium-ion cells

Code, specifications, rater material and summary results for the paper **Signal Temporal Logic Specifications of
Fast-Charging Protocols over the Life of a Lithium-Ion Cell** by Nikolaos Kekatos, Paraskevi Komicheili, Alexios
Lekidis and Elpiniki Papageorgiou (folder `papers/paper_stl_charging/`, called "the STL paper" below).

The STL paper compares its specification with the event-based automaton, the throughput-aware checker, the fault
editor and the physics-based charger of a companion study by Kekatos, Komicheili and Lekidis (**Runtime Verification
of Declared Lithium-Ion Fast-Charging Protocols**, folder `papers/paper_iet_cps_fastcharge/`, called "the IET paper"
below), and it reuses that study's pre-processed per-cell files. Both folders are therefore shipped together.

The manuscripts are not part of this repository. The folder names and relative paths are those of the authors' working tree, so the scripts run
unchanged.

Licence: MIT (file `LICENSE`) for the code, specifications and result files of this repository. The datasets keep their own licences (section "Data").

## Contents

- [Layout](#layout)
- [Requirements and setup](#requirements-and-setup)
- [Data](#data)
- [Pre-processing](#pre-processing)
- [Tests and smoke test](#tests-and-smoke-test)
- [Reproducing the IET paper](#reproducing-the-iet-paper)
- [Reproducing the STL paper](#reproducing-the-stl-paper)
- [Claims, tables and figures to scripts and results](#claims-tables-and-figures-to-scripts-and-results)
- [Language-model raters](#language-model-raters)
- [What is not in the repository](#what-is-not-in-the-repository)

## Layout

```
README.md                      this file
CHANGES_FROM_PAPER_TREE.md     every change made to the authors' files when the repository was assembled
run_tests.sh                   tests that need no battery data
smoke_test.sh                  quick run on a handful of real cells, compared with the shipped results
requirements/                  pinned Python environments (pip freeze of the authors' environments)
tools/heavy_gate.sh            stand-in for the authors' job gate (runs the command directly)
papers/
  paper_iet_cps_fastcharge/
    README_CLAIMS.md           the authors' map from claims to result files (paths relative to this folder)
    data/                      download scripts, SHA-256 lists, data notes, UConn survey scripts, HUST probe
      reference_derived/       small derived tables of the authors' run (for comparison; not read by any script)
    specs/                     QTL specifications (DejaVu) and thresholds
    experiments/               every script of the IET paper; julia/ (reachability), phys/ (PyBaMM charger and
                               learned detectors), uconn/ (UConn-MathWorks dataset), tests/ (DejaVu test specs)
    vendor/README.md           how to obtain DejaVu (the jar is not included)
    results/                   summary results (md, json, csv) cited by the paper; rater kits and ratings
    figures/                   figure data and figure scripts
  paper_stl_charging/
    README.md                  the authors' map from claims to result files (paths relative to this folder)
    experiments/               every script of the STL paper and the logs of the reported runs
    results/                   summary results cited by the paper; rater kit and ratings
    figures/                   the two figures of the STL paper
```

All commands below run from the paper folder named in each section, as the scripts expect
(`cd papers/paper_iet_cps_fastcharge` or `cd papers/paper_stl_charging`).

## Requirements and setup

Recorded environment of the reported runs (macOS on an Apple M4 Pro laptop; the papers' timings were taken while
other jobs ran):

| Tool | Version | Used for |
|---|---|---|
| Python (main environment, `.venv`) | 3.14.8 (Homebrew) | every Python step except RTAMT |
| NumPy, pandas, SciPy, scikit-learn, h5py, PyBaMM, CasADi, Matplotlib | 2.5.4, 3.1.0, 1.18.1, 1.9.1, 3.16.0, 26.10.1.1, 3.8.1, 3.11.2 | full list in `requirements/requirements-main-py314.txt` |
| Python (RTAMT environment, `.venv-rtamt`) | 3.9.6 (Apple Command Line Tools) | RTAMT 0.4.10 cross-checks (RTAMT's parser does not import on Python 3.13 or later) |
| Julia | 1.13.2, with ReachabilityAnalysis 0.33.0, LazySets 7.1.0, TaylorModels 0.11.1 | reachability (`experiments/julia/Project.toml`, `Manifest.toml`) |
| Java, scala-cli | OpenJDK 11.0.27, scala-cli 1.15.0 (Scala 2.13.14) | DejaVu, the second implementation of the automaton (optional) |
| C compiler | `cc -O2` (Apple clang) | UConn monitor overhead (`experiments/uconn/overhead/proto.c`) |

The versions were read from the environments on 2026-11-18; the versions at the time of each run were not logged.
Run-time memory was not recorded. Heavy steps ran with at most 4 worker processes (`--workers 4` or `WORKERS=4`)
and `OMP_NUM_THREADS=1`; keep those settings to match the authors' runs.

Setup, step by step (the environment paths are the ones the scripts call):

```bash
git clone git@github.com:nikos-kekatos/fastcharge-protocol-monitoring.git
cd fastcharge-protocol-monitoring/papers/paper_iet_cps_fastcharge

# 1. main Python environment (Python 3.14)
python3.14 -m venv .venv
.venv/bin/pip install -r ../../requirements/requirements-main-py314.txt

# 2. RTAMT environment (Python 3.9)
python3.9 -m venv .venv-rtamt
.venv-rtamt/bin/pip install -r ../../requirements/requirements-rtamt-py39.txt

# 3. Julia packages (the Manifest pins every version)
julia --project=experiments/julia -e 'using Pkg; Pkg.instantiate()'

# 4. optional: DejaVu, see vendor/README.md; Java 11 and scala-cli on the PATH

# 5. scratch folder used by the run scripts for logs and per-cell caches
mkdir -p experiments/out
```

The STL scripts call the interpreters of the IET folder (`../paper_iet_cps_fastcharge/.venv/bin/python` and
`../paper_iet_cps_fastcharge/.venv-rtamt/bin/python`); no separate environment is needed for them.

`tools/heavy_gate.sh` replaces the authors' gate, which only queued heavy jobs (at most 4 at a time) and changed
nothing else. Scripts that call `../../tools/heavy_gate.sh run LABEL -- CMD` therefore run `CMD` directly.

## Data

Four public datasets. Put them under `papers/paper_iet_cps_fastcharge/data/raw/`; the download scripts do that.

| Dataset | Used in | Source and licence | Size | Script |
|---|---|---|---|---|
| Severson et al. 2019 (Nature Energy), three batches 2017-05-12, 2017-06-30, 2018-04-12; 140 cells, 124 in the cohort | both papers (development data) | data.matr.io, CC BY 4.0 | 8.3 GB | `data/download_severson.sh` |
| Attia et al. 2020 (Nature), validation batch 2019-01-24 ("batch9"), 45 cells, four-step policies | both papers | data.matr.io, CC BY 4.0 | 2.6 GB | `data/download_attia.sh` |
| HUST, Ma et al. 2022 (Energy Environ. Sci., doi:10.1039/D2EE01676A), 77 cells | both papers | Mendeley Data, doi:10.17632/nsc7hnsg4s, CC BY 4.0 | 1.19 GB (`our_data.zip`) | `data/download_hust.sh` |
| UConn-MathWorks LFP/Gr second-life battery ageing dataset (Li et al. 2025) | IET paper (one-step CCCV transfer, spoofing, overhead) | <https://digitalcommons.lib.uconn.edu/reil_datasets/3>, CC BY 4.0 | not recorded | manual download (below) |

```bash
cd papers/paper_iet_cps_fastcharge
sh data/download_severson.sh     # resumable; rewrites data/raw/SHA256SUMS.txt
sh data/download_attia.sh        # resumable; appends to data/raw/SHA256SUMS_attia.txt
sh data/download_hust.sh         # resumable; checks the byte count
git diff data/raw/               # no change in the hash lines = the same files as the authors'
shasum -a 256 data/raw/hust/our_data.zip; cat data/raw/hust/our_data.zip.sha256
```

`download_severson.sh` overwrites `data/raw/SHA256SUMS.txt` and `download_attia.sh` appends a line to
`data/raw/SHA256SUMS_attia.txt`, so `git diff` shows any difference from the authors' hashes. The data.matr.io
file identifiers in the scripts resolved on 2026-10-24 (Severson) and 2026-11-16 (Attia).

UConn-MathWorks data: download the archive parts from the dataset page and unpack them into one folder, keeping
the part folders as named on the page (`Batch 1 Part 1`, `Batch 1 Part 2`, `Batch 2 Part 1`, `Batch 2 Part 2`,
`Batch 2 Part 3`, `Batch 4 Part 1-1`, `Batch 4 Part 1-2`; group G19 is read from the zip `Batch 3-part 1.zip`).
Set `UCONN_DIR` to that folder (default `~/Downloads`). The group list and the folder of each group are in
`experiments/uconn/one_step.py` (`SOURCES`) and `data/raw/uconn/SURVEY.md`. On the authors' machine the zip of
G19 was deleted after the first run, so later UConn runs skipped G19 (the scripts print "missing source,
skipped"); `results/UCONN_NOTES.md` records which runs include it.

Dataset notes: `data/DATA_NOTES.md` (Severson: files, label corrections, signals, charge structure by batch;
Attia: section at the end), `data/processed_attia/ATTIA_NOTES.md`, `data/processed_hust/HUST_NOTES.md`,
`data/hust_probe/HUST_PROBE_2026-11-16.md`, `data/raw/uconn/SURVEY.md`.

## Pre-processing

From `papers/paper_iet_cps_fastcharge`. Elapsed times are not recorded for these steps.

```bash
# Severson: one npz per cell + cells.csv (appends, so delete data/processed/cells.csv before a rerun)
.venv/bin/python experiments/preprocess.py data/raw/2017-05-12_batchdata_updated_struct_errorcorrect.mat \
    data/raw/2017-06-30_batchdata_updated_struct_errorcorrect.mat data/raw/2018-04-12_batchdata_updated_struct_errorcorrect.mat
.venv/bin/python experiments/cohort.py              # -> data/processed/cohort124.csv (rules of the dataset authors' notebook)
.venv/bin/python experiments/features_severson.py   # -> data/processed/severson_features.csv (declared policy, labels)
.venv/bin/python experiments/knee_labels.py         # -> data/processed/knee_labels.csv
.venv/bin/python experiments/abstraction_causal.py  # -> data/processed/rv_signals.csv

# Attia batch: npz v1 with preprocess.py, then v2 (glitch samples removed, per-sample Qc), then the cell table
PREPROC_OUT=data/processed_attia .venv/bin/python experiments/preprocess.py data/raw/2019-01-24_batchdata_updated_struct_errorcorrect.mat
.venv/bin/python experiments/attia_npz_v2.py        # -> data/processed_attia/2019-01-24/cellNNN.npz
.venv/bin/python experiments/attia_features.py      # -> data/processed_attia/attia_features.csv, attia_switch_points.csv, ...

# HUST: pickles read from the zip with a restricted unpickler
.venv/bin/python experiments/hust_npz.py            # -> data/processed_hust/hust/cellNNN.npz, hust_features.csv, hust_switch_points.csv
```

Compare the derived tables with `data/reference_derived/` (for example
`diff data/processed/cohort124.csv data/reference_derived/processed/cohort124.csv`). `cohort.py` cites the dataset
authors' notebook `data/reference/severson_LoadData.ipynb`; that copy is not included. It is "Load Data.ipynb"
of <https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation>,
commit 1ef13d27c66dc3d73affdaa008fbeba5687b2ea4, and only documents the rules that `cohort.py` hard-codes.

## Tests and smoke test

```bash
bash run_tests.sh                   # about 20 s; no data needed
WITH_JULIA=1 bash run_tests.sh      # also the Julia reachability smoke run
bash smoke_test.sh                  # seconds; needs the Severson pre-processing
```

`run_tests.sh` compiles every Python file, imports RTAMT in the second environment, runs the declared-protocol
monitor on four synthetic four-step cells (`attia_monitor.py --make-synthetic`) and compares the result with
`results/ATTIA_*_synthetic*.md`, runs DejaVu on `experiments/tests/toy_cv.qtl` when the jar, Java and scala-cli are
present, and with `WITH_JULIA=1` runs `experiments/julia/smoke.jl`. The other files in `experiments/tests/` are the
DejaVu test specifications and timed traces used while the QTL specifications were written (run them with
`.venv/bin/python experiments/run_dejavu.py <spec.qtl> <trace.timed.csv>`); no expected outputs were recorded for them.

`smoke_test.sh` runs, on 12 cells (4 s on the authors' machine), the causality self-tests of the abstraction and of the protocol monitor
(both must print PASS; the IET paper reports the second in `results/SELFTEST_PROTOCOL.md`), the measured level of
the 4.8C(80%)-4.8C cells (IET paper, `results/LEVEL_48C.md`), the measured level of the four excluded cells (STL
paper, `results/S0B_LEVEL_436.md`) and the aged charge of the STL paper's Figure 1 (`results/FIG_TRACE.md`). The
three result files are overwritten and `git diff --stat` lists any that changed. Empty output means the rerun
reproduced the shipped numbers.

## Reproducing the IET paper

From `papers/paper_iet_cps_fastcharge`, after the setup, the downloads and the pre-processing. The default
configuration of every reported run is `DEADLINE_FIX=1 VLIM_MIN=2 LIMIT_TRIG=1 PAUSE_TRIG=1 END_FIX=1 F2B_EXACT=1
LEVEL_RES=1 DEADLINE_2D=1` (most are script defaults; the run scripts below export the others). Seeds are fixed in
the scripts (rating samples 20261115, 20261116, 20261117, 20261118).

Elapsed times below are wall-clock times from the authors' run logs (`results/*RUNLOG.md`) on a shared machine,
at most 4 workers. Some steps reused per-cell caches of earlier runs, so a first run from scratch can take longer.
Memory use was not recorded.

1. **Equivalent-circuit model and offline reachability** (Section 6). `ecm_identify.py` fits the model;
   `run_e1_variants.sh` builds the voltage bands and runs Julia for variants A to D; the END_FIX variant Dfix is
   lines 6 and 8 of `run_endfix.sh`.

   ```bash
   .venv/bin/python experiments/ecm_identify.py           # -> data/processed/ecm/params.csv
   zsh experiments/run_e1_variants.sh                     # -> data/processed/ecm/specs*.json, e1_reach*.json
   E=data/processed/ecm; cp $E/specs_D.json $E/specs_Dfix.json
   END_FIX=1 I_TOL=0.002 julia --project=experiments/julia experiments/julia/e1_reach.jl $E/specs_Dfix.json $E/e1_reach_Dfix.json
   ```

   Compare `specs_D.json`, `specs_Dfix.json` and `params.csv` with `data/reference_derived/processed/ecm/`.

2. **Physics-based charger** (PyBaMM SPMe; Table 8 and the attacks). Resumable per-job checkpoints in
   `experiments/phys/out/`.

   ```bash
   .venv/bin/python experiments/phys/p1_phys_faults.py --workers 4                  # -> results/PHYS_FAULTS.md, phys/out/traces.npz
   .venv/bin/python experiments/phys/p1_phys_faults.py --workers 4 --uncalibrated   # -> results/PHYS_FAULTS_uncal.md, traces_uncal.npz
   .venv/bin/python experiments/phys/p3_attacks.py --workers 4                      # -> results/ATTACKS.md
   ```

   Elapsed time not recorded; the console logs of the reported runs are `experiments/phys/p1.log`,
   `p1_uncal.log` and `p3.log`.

3. **Core regeneration** (automaton logs, categories, fault injection, sweeps, sensitivity, coverage, self-test,
   CI tables, online reachability). These two chains produced every abstraction-dependent number of the paper
   (log `results/PTRIG_RUNLOG.md`). They are resumable through `experiments/out/ptrig_done/`.

   ```bash
   sh experiments/run_ptrig_core.sh     # then calls run_ptrig_reach.sh; 71 min core + 24 min reachability
   sh experiments/run_ptrig_sim.sh      # simulator late switches (V4_SIM_DEADLINE) and QSTATIC A2; 32 min
   ```

   `declared_protocol.py` also runs DejaVu on every cell unless `--no-dejavu` is given (the `proto_dl` step; 7 min
   with DejaVu in the log). Without the jar, edit that step to add `--no-dejavu`; every verdict then comes from the
   Python automaton, and `results/PROTOCOL_dl.md` lacks the DejaVu agreement line.

4. **Checker comparison, masking, thresholds, rule history** (Discussion and supplement).

   ```bash
   export F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 OMP_NUM_THREADS=1
   .venv/bin/python experiments/baseline_table.py --workers 4 --part C   # -> results/BASELINE_TABLE_C.md
   .venv/bin/python experiments/baseline_table.py --workers 4 --part F   # -> results/BASELINE_TABLE_F.md
   .venv/bin/python experiments/masking_boundary.py --workers 4          # -> results/MASKING_BOUNDARY.md
   sh experiments/run_threshold_sweep.sh && .venv/bin/python experiments/threshold_sweep_table.py   # -> THRESHOLD_SWEEP.md
   .venv/bin/python experiments/rules_side_by_side.py                    # -> RULES_SIDE_BY_SIDE.md
   .venv/bin/python experiments/rf_deadline_gap.py                       # -> DEADLINE_GAP.md
   .venv/bin/python experiments/rf_reach402.py                           # -> REACH402.md (14 s)
   .venv/bin/python experiments/stepdown_voltage.py                      # -> STEPDOWN_VOLTAGE.md
   .venv/bin/python experiments/rf_sampling_max.py                       # -> SAMPLING_MAX.md
   .venv/bin/python experiments/level_48c.py                             # -> LEVEL_48C.md
   .venv/bin/python experiments/edit_positions.py                        # -> EDIT_POSITIONS.md
   LIMIT_TRIG=0 .venv/bin/python experiments/trig_dev.py                 # -> TRIG_DEV.md
   .venv/bin/python experiments/pausetrig_dev.py                         # -> PAUSETRIG_DEV.md
   .venv/bin/python experiments/abstraction_timing_v4.py                 # -> abstraction_timing_v4.json (timing; machine-dependent)
   zsh experiments/run_relational_v2.sh                                  # -> RELATIONAL_V2*.md
   .venv-rtamt/bin/python experiments/relational_rtamt.py                # RTAMT cross-check of the relational monitor
   .venv/bin/python experiments/fig_traces.py                            # -> figures/fig_traces.pdf (Figure 3)
   ```

5. **Learned detectors** (Table 9).

   ```bash
   .venv/bin/python experiments/phys/p2_ml_baselines.py      # -> results/ML_BASELINES.md
   .venv/bin/python experiments/phys/e2_ml_percell.py        # -> results/E2_ML_PERCELL.md
   sh experiments/run_ml_f2bx.sh                             # -> results/ML_VALIDATION_F2BX.md, E2B_ML_HELDOUT_f2bx.md
   F2B_EXACT=1 .venv/bin/python experiments/phys/rf_e2b_matched.py   # -> results/E2B_MATCHED_f2bx.md
   ```

   `run_ml_f2bx.sh` ends by restoring `results/E2B_ML_HELDOUT.md` from `results/before_v4/`, which is not shipped;
   the shipped `E2B_ML_HELDOUT.md` is the run with `F2B_EXACT=0` (`F2B_EXACT=0 .venv/bin/python experiments/phys/e2b_ml_heldout.py`).

6. **Attia and HUST batches** (Table 10). `run_hust.sh` reruns the Attia batch (regression tag `ATTIAREG`) and
   the HUST batch with both throughput sources.

   ```bash
   .venv/bin/python experiments/attia_monitor.py --workers 4               # -> results/ATTIA_CATEGORIES.md, ATTIA_FAULTS.md
   Q_SRC=qc .venv/bin/python experiments/attia_monitor.py --workers 4      # -> *_qc.md
   sh experiments/run_hust.sh                                              # -> results/HUST_*.md
   .venv/bin/python experiments/hust_summary.py                            # -> results/HUST_SUMMARY.md
   .venv/bin/python experiments/qint_vs_qc.py                              # -> results/QINT_VS_QC.md
   ```

7. **UConn-MathWorks dataset** (Table 10, spoofing, overhead). Needs `UCONN_DIR`.

   ```bash
   .venv/bin/python experiments/uconn/one_step.py --workers 4      # -> results/UCONN_ONESTEP.md, uconn_onestep.json
   .venv/bin/python experiments/uconn/faults_nodecl.py             # -> results/UCONN_FAULTS_NODECL.md
   .venv/bin/python experiments/uconn/sweep.py --workers 4         # -> results/UCONN_SWEEP.md
   .venv/bin/python experiments/uconn/spoof.py --workers 4         # -> results/UCONN_SPOOF.md (caches experiments/uconn/out_spoof/)
   .venv/bin/python experiments/uconn/spoof_followup.py            # needs experiments/phys/out (step 2)
   .venv/bin/python experiments/uconn/spoof_followup2.py
   .venv/bin/python experiments/uconn/spoof_scaled.py              # reads experiments/uconn/out_spoof/
   .venv/bin/python experiments/uconn/spoof_scaled_d.py
   .venv/bin/python experiments/uconn/overhead/run_overhead.py     # compiles proto.c; -> results/UCONN_OVERHEAD.md (timing; machine-dependent)
   ```

   The authors ran these with `--workers 10` (October 2026, before the 4-worker limit). `results/uconn_onestep.json`
   is shipped compressed as `uconn_onestep.json.gz` (24 MB uncompressed); `faults_nodecl.py` reads the
   uncompressed file, so run `gunzip -k results/uconn_onestep.json.gz` first if you skip `one_step.py`.

8. **Rating samples** (Table 5). The samples were drawn once and rated; do not redraw them, because
   `rf_adjudication_sample.py`, `heldout_sample.py`, `dev_r2_sample.py` and `r3_sample.py` overwrite the sample,
   the key and the plots. Only the analyses are rerun:

   ```bash
   .venv/bin/python experiments/adjudication_analysis.py                       # -> results/ADJUDICATION.md
   .venv/bin/python experiments/adjudication_rekey.py                          # -> results/adjudication/KEY_ptrig.csv
   .venv/bin/python experiments/adjudication_analysis.py --key results/adjudication/KEY_ptrig.csv --tag _ptrig   # -> ADJUDICATION_ptrig.md
   .venv/bin/python experiments/adjudication_heldout_analysis.py               # -> results/ADJUDICATION_HELDOUT.md
   .venv/bin/python experiments/dev_r2_analysis.py                             # -> results/ADJUDICATION_DEV_R2.md
   .venv/bin/python experiments/r3_analysis.py                                 # -> results/ADJUDICATION_R3.md
   .venv/bin/python experiments/r3_cluster.py                                  # -> results/R3_CLUSTER.md
   ```

   The plots the raters saw are not shipped. To render them into a scratch copy, run a sampler in a separate
   clone; with the same categories caches and seeds it draws the same charges (`--plots all` for the first sample).

The `% src:` comments of the manuscripts name, for every number, the result file and row; the table in
[Claims, tables and figures](#claims-tables-and-figures-to-scripts-and-results) is the coarse index. Older
analyses of the first version of the study (`rq1.py`, `rq2.py`, `conformance.py`, `exploratory.py`, `review3.py`,
`knee_warning.py`, `baselines.py`, `relational.py`, `e3_eol.py`, `figures/make_figures*.py`) are included with their
results because the current text still cites a few of their numbers (for example `results/RQ2.md`).

## Reproducing the STL paper

From `papers/paper_stl_charging`, after the IET steps 1 to 3 (the STL scripts read the IET pre-processed data,
`data/processed/ecm/specs_D.json`, and the IET categories cache `experiments/out/categories_cache_99999_dl_pl.pkl`,
which `run_ptrig_core.sh` writes). Interpreters: `P=../paper_iet_cps_fastcharge/.venv/bin/python`,
`RT=../paper_iet_cps_fastcharge/.venv-rtamt/bin/python`. Monitor: `experiments/stl_monitor.py`, version 6
(`RAMP_RAW=1`). Seeds: see `README.md` in the folder.

1. **Physical-charger traces** (Table 4). `s2b_sim_faults.py` runs the PyBaMM charger and stores the traces in
   `experiments/out/s2b_traces.pkl`; the main chain only recomputes from them. 94 min in the authors' log.

   ```bash
   mkdir -p experiments/out
   F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s2b_sim_faults.py --workers 4
   ```

2. **Main chain** (Tables 1 to 6 and 8, Figure 2 inputs, RTAMT agreement). Every experiment on the Severson and
   Attia data under monitor v6, logged in `results/R1_RUNLOG.md` (prefix `rampraw:`).

   ```bash
   rm -f results/s6/*.csv.gz           # run_s6.sh skips configurations whose output exists
   sh experiments/run_rampraw.sh       # s0, s1, ..., attia, viol_mech, adjud, rtamt_v3, rtamt_nstep
   ```

   Elapsed in the authors' log: 15 min for the whole chain, with S2b recomputed from stored traces; the S1 step
   alone took 22 min in an earlier full run (`s1`, 14:51-15:13). `run_rampraw.sh` copies `results/*` to
   `results/before_rampraw/` only when that folder does not exist; it exists in this repository, so nothing is
   copied.

3. **Other laboratory and calibration rule** (Section 7.5).

   ```bash
   sh experiments/run_hust.sh          # -> results/HUST_S1*.md, HUST_S2A*.md; 36 min in the log
   ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s0c_calrule.py             # -> results/S0C_CALRULE.md, s0c_calrule.json
   sh experiments/run_calrule.sh       # Attia and HUST S1/S2a under the rule's V_S -> results/calrule/, HUST_*_CALRULE.md
   ../paper_iet_cps_fastcharge/.venv/bin/python experiments/s0c_calrule.py --compare   # appends the comparison to S0C_CALRULE.md
   ../paper_iet_cps_fastcharge/.venv/bin/python experiments/hust_qdiff.py       # -> results/HUST_QINT_QC.md
   ../paper_iet_cps_fastcharge/.venv-rtamt/bin/python experiments/check_rtamt_nstep.py results/check_rtamt_hust_out.csv --hust   # RTAMT on HUST
   ```

4. **Single scripts added after the chain** (run directly, `$P experiments/<script>`): `s3_margin.py`,
   `s3_interval.py`, `s3_band_curve.py` (Figure 2, `figures/risk_coverage.pdf`, and Table 8), `s4c_headroom.py`,
   `s4d_residual.py`, `s5_conformal_lb.py`, `faults_by_limit.py`, `s1_boot.py`, `adjudication_stl_r1.py`,
   `s2b_aut_crediting.py`, `fig_trace.py` (Figure 1), `ablation_dip.py` (with `run_ablation_dip.sh`),
   `rampraw_diff.py`. `s3_margin.py`, `s3_interval.py`, `s3_band_curve.py` and `s2a_*` need
   `F2B_EXACT=1` as in their usage lines. `rampraw_diff.py` compares numbers cited in the manuscript source, which
   is not included; its output `results/RAMPRAW_DIFF_AUTO.md` is shipped.

5. **Companion rule variants** (threats to validity): `sh experiments/run_comp_trig.sh` (old outputs in
   `results/before_comp_trig/` and `results/before_comp_ptrig/`).

The 60-charge rating sample of the STL paper (`make_stl_ratingkit.py`, seed 20261116) was drawn once; rerun only
`adjudication_stl_r1.py`.

## Claims, tables and figures to scripts and results

Paths are relative to the paper folder. Result files marked "not shipped" are regenerated by the script.

### IET paper (main text and supplement)

| Item | Question | Script | Result files |
|---|---|---|---|
| Table 1 (semantics) | What each category means, with running examples | `experiments/categories.py`, `experiments/fig_traces.py` | `results/LEVEL_48C.md`, `results/CATEGORIES_dl_pl.md`, `experiments/out/protocol_logs/2017-06-30_cell000.csv` (not shipped; `declared_protocol.py`) |
| Figures 1 and 2 (pipeline, automaton) | Pipeline and automaton | `specs/protocol_deadline.qtl`, `experiments/declared_protocol.py` | drawn in the manuscript |
| Table 2 (decision table) | Verdicts to categories | `experiments/categories.py` (`categorise()`) | `results/CATEGORIES_dl_pl.md` |
| Figure 3 (traces) | What each category looks like | `experiments/fig_traces.py` | `figures/fig_traces.pdf` |
| Table 3 (causes) | Findings in cycles 1-100 | `experiments/categories.py` | `results/CATEGORIES_dl_pl.md` |
| Table 4 (end of life) | Findings over the whole life | `experiments/categories.py` | `results/CATEGORIES_dl_pl.md` |
| Table 5 (rating rounds) | Rating rounds | samplers `rf_adjudication_sample.py` (seed 20261115), `heldout_sample.py` (20261116), `dev_r2_sample.py` (20261117), `r3_sample.py` (20261118); analyses `adjudication_analysis.py`, `adjudication_heldout_analysis.py`, `dev_r2_analysis.py`, `r3_analysis.py` | `results/ADJUDICATION.md`, `ADJUDICATION_ptrig.md`, `ADJUDICATION_DEV_R2.md`, `ADJUDICATION_R3.md`, `ADJUDICATION_HELDOUT.md` |
| Section 6 (reachability verdicts) | Model verdicts | `experiments/julia/e1_reach.jl`, `e1_online.jl`, `experiments/rf_reach_checks.py`, `rf_reach402.py` | `results/E1_REACH_D.md`, `E1_REACH_Dfix.md`, `E1_ONLINE_D.md`, `REACH_CHECKS.md`, `REACH402.md`, `CORNER_MONOTONE.md` |
| Table 6 (faults) | Detection of injected faults, cycle 50 | `experiments/fault_injection.py`, `e1_qstatic.py` | `results/FAULTS_f2bx_dl.md`, `fault_injection_f2bx_dl.json`, `E1_QSTATIC_f2bx.md`, `CI_TABLES_v4.md`, `FAULTS_CONCLUSIVE_CHECK.md` |
| Table 7 (sweep) | Switch-shift sweep | `experiments/v4_switch_sweep.py`, `rf_switch_curve.py` | `results/V4_SWITCH_SWEEP_dl.md`, `SWITCH_CURVE.md`, `CI_TABLES_v4.md` |
| Table 8 (simulated faults) | Faults in the physics-based charger | `experiments/phys/sim_charge.py`, `p1_phys_faults.py`, `experiments/v4_sim_deadline.py` | `results/V4_SIM_DEADLINE.md`, `PHYS_FAULTS.md`, `E1_QSTATIC_f2bx.md` |
| Table 9 (learned detectors) | Learned detectors | `experiments/phys/p2_ml_baselines.py`, `e2_ml_percell.py`, `e2b_ml_heldout.py`, `v4_ml_validation.py` | `results/ML_VALIDATION_F2BX.md`, `E2B_ML_HELDOUT_f2bx.md`, `E2B_MATCHED_f2bx.md`, `CATEGORIES_dl_pl.md` |
| Table 10 (datasets) | Four datasets | `experiments/attia_monitor.py`, `run_hust.sh` (`hust_env.sh`), `experiments/uconn/one_step.py` | `results/CATEGORIES_dl_pl.md`, `ATTIA_CATEGORIES.md`, `ATTIA_FAULTS.md`, `HUST_SUMMARY.md`, `HUST_FAULTS.md`, `uconn_onestep.json.gz`, `UCONN_ONESTEP.md`, `UCONN_FAULTS_NODECL.md` |
| Discussion (checker comparison) | Checker against automaton | `experiments/baseline_table.py`, `r3_analysis.py` | `results/BASELINE_TABLE_C.md`, `BASELINE_TABLE_F.md`, `ADJUDICATION_R3.md` |

| Headline claim | Result file |
|---|---|
| Four 4.8C(80%)-4.8C cells run at 4.36C (4.3632-4.3641C) | `results/LEVEL_48C.md` |
| Proposition 1 delay bound holds; maximum 10.05 s | `results/FAULTS_f2bx_dl.md` |
| Deadline margin: no in-band start after a deadline verdict in cycles 1-100 | `results/DEADLINE_GAP.md` (`experiments/rf_deadline_gap.py`) |
| Checker agreement 91 / 97 / 98 %, kappa 0.85 / 0.93 / 0.96 | `results/BASELINE_TABLE_C.md` |
| Detection 99 % for both, naming 98 % for both | `results/BASELINE_TABLE_F.md` |
| Deviations after cycle 100: 37 of 41 sampled are departures | `results/ADJUDICATION_DEV_R2.md` |
| Corner exclusions 4,987 with 0 limits; 402 unavoidable, all reach the limit | `results/REACH_CHECKS.md`, `REACH402.md` |
| HUST: 1 deviation in 146,122 charges; 30.7 % insufficient evidence | `results/HUST_SUMMARY.md` |
| Gain spoofing: monitor detects at most 2 % | `results/ATTACKS.md` (A3) |

### STL paper

| Item | Script | Result file |
|---|---|---|
| Figure 1 (trace of an aged charge) | `experiments/fig_trace.py` | `figures/trace_aged.pdf`, `results/FIG_TRACE.md` |
| Table 1 (constants) | `experiments/s0_dev_constants.py`, `experiments/stl_monitor.py` | `results/S0_DEV_CONSTANTS.md` |
| Table 2 (whole-life verdicts) | `experiments/s1_whole_life.py`, `experiments/s1_summary.py` | `results/s1_summary.json`, `results/s1_cycles.csv.gz`, `results/S1_WHOLE_LIFE.md` |
| Table 3 (faults on recorded charges) | `experiments/s2a_recorded_faults.py` | `results/S2A_RECORDED_FAULTS.md` ("Uniform crediting") |
| Table 4 (faults in the physical charger) | `experiments/s2b_sim_faults.py` (`--summary`), `s2b_restl.py`, `s2b_aut_crediting.py` | `results/S2B_SIM_FAULTS.md`, `results/S2B_AUT_CREDITING.md` |
| Table 5 (band ablation) | `experiments/s3_band.py`, `s3_by_factor.py`, `s3_margin.py`, `s3_interval.py`, `r2_analyses.py`, `r3_analyses.py` | `results/S3_BY_FACTOR.md`, `S3_BAND.md`, `S3_MARGIN.md`, `S3_INTERVAL.md`, `R2_ANALYSES.md` (A), `R3_ANALYSES.md` (N1) |
| Figure 2 (band against abstaining monitors) | `experiments/s3_band_curve.py` (`plot`) | `figures/risk_coverage.pdf` from `results/s3_band_curve_points.csv`, `s3_margin_curve.csv`, `s3_interval_curve.csv` |
| Table 6 (calibration by cycle range) | `experiments/s4_predict.py`, `s5_calibrate.py`, `s5_split.py` | `results/S5_CALIBRATION.md`, `S5_SPLIT.md`, `R2_ANALYSES.md` (B) |
| Table 7 (reuse) | none | values from the IET paper's result files |
| Table 8 (cell-clustered intervals) | `experiments/s3_band_curve.py` (`summarise`) | `results/s3_table_ci.csv`, `s3_band_curve_points.csv`, `S3_BAND_CURVE.md` |

| Claim (section) | Script | Result file |
|---|---|---|
| RTAMT agrees on 11,385 / 4,158 / 2,112 values (Sec. 4, 7.4, 7.5) | `experiments/check_rtamt_v3.py`, `check_rtamt_nstep.py` (`--hust`) | `experiments/rampraw_rtamt_v3.log`, `experiments/rampraw_rtamt_nstep.log`, `results/check_rtamt_hust.log` |
| Monitor cost 1.2 ms per charge (Sec. 4) | `experiments/s6_sensitivity.py`, `run_s6.sh` | `results/S6_SENSITIVITY.md` (machine not idle) |
| Enclosure against the 41-value grid (Sec. 5, 7.3) | `experiments/s4_predict.py` | `results/S5_SPLIT.md` |
| S1 bootstrap intervals (Sec. 7.1) | `experiments/s1_boot.py` | `results/S1_BOOT.md` |
| Adjudication of 199 charges (Sec. 7.1) | IET `experiments/adjudication_trace.py`; `experiments/adjudication_stl_rampraw.py` | `../paper_iet_cps_fastcharge/results/ADJUDICATION.md`, `results/ADJUDICATION_STL_rampraw.md` |
| Sample of 60 admitted charges (Sec. 7.1) | `experiments/make_stl_ratingkit.py`, `adjudication_stl_r1.py` | `results/ADJUDICATION_STL_R1.md`, `results/adjudication_stl_r1/` |
| F9 spikes hidden by the 1 s hold (Sec. 7.1, 8) | `experiments/s2a_f9_hidden.py` | `results/S2A_F9_HIDDEN.md` |
| Fault detection split by limit contact (Sec. 7.1, 9) | `experiments/faults_by_limit.py` | `results/FAULTS_BY_LIMIT.md` |
| U4 misses and the advance flag (Sec. 7.1, 8) | `experiments/r2_analyses.py` | `results/R2_ANALYSES.md` (D) |
| Automaton U3 obligations and crediting rule (Sec. 7.1) | `experiments/s2b_aut_crediting.py` | `results/S2B_AUT_CREDITING.md` |
| Sensitivity to the constants (Sec. 7.2) | `experiments/s6_sensitivity.py`, `s6_summary.py` | `results/S6_SENSITIVITY.md`, `R3_ANALYSES.md` (F10) |
| Headroom rule and AUROC (Sec. 7.3) | `experiments/s4c_headroom.py` | `results/S4C_HEADROOM.md` |
| One-sided conformal lower bounds (Sec. 7.3) | `experiments/s5_conformal_lb.py` | `results/S5_CONFORMAL_LB.md` |
| Model clause and residual (Sec. 7.3) | `experiments/s4b_model_clause.py`, `s4d_residual.py` | `results/S4B_MODEL_CLAUSE.md`, `S4D_RESIDUAL.md` |
| Four-step batch (Sec. 7.4) | `experiments/attia_stl.py`, `viol_mech.py` | `results/ATTIA_S1.md`, `ATTIA_S1_QC.md`, `ATTIA_S2A.md`, `ATTIA_VIOL_MECH.md` |
| Other laboratory (Sec. 7.5) | `experiments/hust_stl.py`, `hust_qdiff.py` | `results/HUST_S1.md`, `HUST_S1_QC.md`, `HUST_S1_VLS.md`, `HUST_S2A.md`, `HUST_QINT_QC.md` |
| Calibration rule for V_S and T_R (Sec. 7.5) | `experiments/s0c_calrule.py` | `results/S0C_CALRULE.md`, `HUST_S2A_CALRULE.md`, `results/calrule/` |
| Ramp exemption on raw samples against the grid (Sec. 8) | `experiments/rampraw_diff.py`, `ablation_dip.py` | `results/RAMPRAW_DIFF.md`, `ABLATION_DIP.md` |
| Companion rule variants (Sec. 8) | `experiments/run_comp_trig.sh` | `results/S1_WHOLE_LIFE.md`, `results/before_comp_ptrig/`, `results/before_comp_trig/` |

The per-paper maps `papers/paper_iet_cps_fastcharge/README_CLAIMS.md` and `papers/paper_stl_charging/README.md`
are the authors' versions of these tables, with seeds and run-order notes.

## Language-model raters

The rating samples were rated by two language models, not by people: Claude Opus (rater A and adjudicator) and
Claude Sonnet (rater B), default sampling settings, November 2026. The exact model identifiers and access dates
were not recorded. A human two-rater pass on the same kits is an open item of the authors. The material is shipped
without personal data:

| Round | Instructions | Sample and key | Ratings and consensus |
|---|---|---|---|
| Joint 199-charge sample (both papers) | `papers/paper_iet_cps_fastcharge/results/adjudication/rater_kit/RATER_INSTRUCTIONS.md`, `ADJUDICATION_PROTOCOL.md` | `results/ADJUDICATION_post100_sample.csv`, `adjudication/KEY_do_not_open_before_rating.csv`, `KEY_ptrig.csv`, `strata_sizes.csv` | `adjudication/ratings_{A,B}_b{1,2,3}.csv`, `consensus.csv`, `disagreements.csv`, `adjudication_merged*.csv` |
| Held-out sample | `results/adjudication_heldout/rater_kit/RATER_INSTRUCTIONS.md`, `PROCESS_NOTES.md` | `SAMPLE.csv`, `KEY_do_not_open_before_rating.csv`, `frame_sizes.csv` | `ratings_*`, `consensus.csv`, `disagreements.csv`, `adjudication_heldout_merged.csv` |
| Deviations after cycle 100 (round 2) | `results/adjudication_dev_r2/rater_kit/RATER_INSTRUCTIONS.md`, `PROCESS_NOTES.md` | as above | as above |
| Disputed charges (round 3) | `results/adjudication_r3/rater_kit/RATER_INSTRUCTIONS.md`, `PROCESS_NOTES.md` | as above | as above |
| STL, 60 admitted charges | `papers/paper_stl_charging/results/adjudication_stl_r1/rater_kit/RATER_INSTRUCTIONS.md` | `SAMPLE.csv`, `KEY_do_not_open_before_rating.csv` | `ratings_*`, `consensus.csv`, `disagreements.csv`, `merged.csv` |

The rater plots (`plots/<ID>.png`, 524 files) are not shipped; the samplers render them (section "Reproducing
the IET paper", step 8).

## What is not in the repository

| Left out | Why | How to get it |
|---|---|---|
| Raw and pre-processed data (14 GB) | size; public datasets | section "Data" and "Pre-processing" |
| `experiments/out/` of both papers (252 MB and 17 MB): protocol logs, per-cell caches, categories caches, simulator traces of the STL paper | scratch, regenerated by the scripts | IET steps 3 to 8; STL step 1 |
| `experiments/phys/out/`, `experiments/uconn/out*/`, `experiments/uconn/overhead/charges.bin` and the `proto` binary | checkpoints and build artefacts | IET steps 2 and 7 |
| `results/uconn_sweep.json` (57 MB) | over 20 MB | `experiments/uconn/sweep.py` |
| `results/uconn_onestep.json` (24 MB) | over 20 MB; shipped gzip-compressed | `gunzip -k` or `experiments/uconn/one_step.py` |
| Uncited bulk outputs over 1 MB: IET `categories*.json` variants of the threshold sweep and earlier rules, `e3_eol.json`, `relational*.json`, `attacks.json`, `v4_switch_sweep*.json`; STL `hust_s1_cycles*.csv.gz`, `attia_s1_cycles*.csv.gz`, `s3_band_curve.csv.gz`, `s4d_residual.csv.gz`, `regress_nstep_baseline.pkl` | regenerable per-charge outputs; the summaries cited by the papers are shipped | the script named in the output's file name |
| `results/before_*/` snapshot folders (about 400 MB) | results of earlier rule versions; only the few files the manuscripts cite are kept | none |
| `*_before_*` code snapshots, superseded STL monitor versions (`stl_monitor_v1` to `v4`, `check_rtamt_v1`, `v2`, `check_edges_*`, `check_monotone_v2`, `run_chain_v3`, `v4`, `run_comp_v2`) | not used for the reported numbers | none |
| `experiments/redteam_science/` | early analysis of the first version of the study, not cited by the current papers | none |
| Rater plots (524 PNG) | regenerable | samplers, see above |
| DejaVu jar | redistribution terms not checked | `papers/paper_iet_cps_fastcharge/vendor/README.md` |
| Copy of the Severson authors' notebook | third-party file | GitHub link in "Pre-processing" |
| Manuscripts, reviews, literature notes, internal status notes | not part of the artefact | none |

## Things that could not be reproduced or documented here

- Elapsed times are from the authors' logs on a shared machine; memory was never recorded.
- Some UConn runs skipped group G19 because its zip had been deleted on the authors' machine (`results/UCONN_NOTES.md`).
- Exact language-model identifiers and access dates of the raters are not recorded.
- The DejaVu jar used (SHA-256 above) was built locally; a jar built from the upstream sources may differ.
- Timings (`abstraction_timing_v4.json`, `S6_SENSITIVITY.md` cost line, `UCONN_OVERHEAD.md`, DejaVu per-event time
  in `PROTOCOL_dl.md`) depend on the machine and its load.
