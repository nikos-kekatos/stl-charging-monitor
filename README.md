# Signal temporal logic monitoring of fast-charging protocols of lithium-ion cells

Code, specifications, rater material and summary results for the paper **Signal Temporal Logic Specifications of
Fast-Charging Protocols over the Life of a Lithium-Ion Cell** by Nikolaos Kekatos, Paraskevi Komicheili, Alexios
Lekidis and Elpiniki Papageorgiou. The paper's code and results are in `papers/stl_charging/`; the comparators and
the pre-processing are in `papers/protocol_monitoring/` (section "Comparators").

The manuscript is not part of this repository. The folder names and relative paths are the ones the scripts expect,
so the scripts run unchanged.

Licence: MIT (file `LICENSE`) for the code, specifications and result files of this repository. The datasets keep
their own licences (section "Data").

## Contents

- [Layout](#layout)
- [Requirements and setup](#requirements-and-setup)
- [Data](#data)
- [Pre-processing](#pre-processing)
- [Comparators](#comparators)
- [Tests and smoke test](#tests-and-smoke-test)
- [Reproducing the paper](#reproducing-the-paper)
- [Claims, tables and figures to scripts and results](#claims-tables-and-figures-to-scripts-and-results)
- [Language-model raters](#language-model-raters)
- [What is not in the repository](#what-is-not-in-the-repository)

## Layout

```
README.md                      this file
CHANGES_FROM_PAPER_TREE.md     changes made to the authors' files when the repository was assembled
run_tests.sh                   tests that need no battery data
smoke_test.sh                  quick run on a handful of real cells, compared with the shipped results
requirements/                  pinned Python environments (pip freeze of the authors' environments)
tools/heavy_gate.sh            stand-in for the authors' job gate (runs the command directly)
papers/
  stl_charging/
    README.md                  the authors' map from claims to result files (paths relative to this folder)
    experiments/               every script of the paper and the logs of the reported runs
    results/                   summary results cited by the paper; rater kit and ratings
    figures/                   the two figures of the paper
  protocol_monitoring/         comparator code base and pre-processing
    data/                      download scripts, SHA-256 lists, data notes, HUST probe
      reference_derived/       small derived tables of the authors' run (for comparison; not read by any script)
    specs/                     QTL specifications (DejaVu) and thresholds of the automaton
    experiments/               automaton, throughput-aware checker, fault editor, equivalent-circuit model,
                               phys/ (PyBaMM charger), julia/ (reachability), tests/ (DejaVu test specs)
    vendor/README.md           how to obtain DejaVu (the jar is not included)
    results/                   only the joint 199-charge rating sample and the test references
```

All commands below run from the folder named in each section, as the scripts expect
(`cd papers/protocol_monitoring` or `cd papers/stl_charging`).

## Requirements and setup

Recorded environment of the reported runs (macOS on an Apple M4 Pro laptop; the timings were taken while other jobs
ran):

| Tool | Version | Used for |
|---|---|---|
| Python (main environment, `.venv`) | 3.14.8 (Homebrew) | every Python step except RTAMT |
| NumPy, pandas, SciPy, scikit-learn, h5py, PyBaMM, CasADi, Matplotlib | 2.5.4, 3.1.0, 1.18.1, 1.9.1, 3.16.0, 26.10.1.1, 3.8.1, 3.11.2 | full list in `requirements/requirements-main-py314.txt` |
| Python (RTAMT environment, `.venv-rtamt`) | 3.9.6 (Apple Command Line Tools) | RTAMT 0.4.10 cross-checks (RTAMT's parser does not import on Python 3.13 or later) |
| Julia | 1.13.2, with ReachabilityAnalysis 0.33.0, LazySets 7.1.0, TaylorModels 0.11.1 | optional; reachability of the comparator (`experiments/julia/Project.toml`, `Manifest.toml`) |
| Java, scala-cli | OpenJDK 11.0.27, scala-cli 1.15.0 (Scala 2.13.14) | optional; DejaVu, the second implementation of the automaton |

The versions were read from the environments on 2026-11-18; the versions at the time of each run were not logged.
Run-time memory was not recorded. Heavy steps ran with at most 4 worker processes (`--workers 4` or `WORKERS=4`)
and `OMP_NUM_THREADS=1`; keep those settings to match the authors' runs.

Both environments live in the comparator folder; the scripts of `papers/stl_charging` call
`../protocol_monitoring/.venv/bin/python` and `../protocol_monitoring/.venv-rtamt/bin/python`.

```bash
git clone https://github.com/nikos-kekatos/stl-charging-monitor.git
cd stl-charging-monitor/papers/protocol_monitoring

# 1. main Python environment (Python 3.14)
python3.14 -m venv .venv
.venv/bin/pip install -r ../../requirements/requirements-main-py314.txt

# 2. RTAMT environment (Python 3.9)
python3.9 -m venv .venv-rtamt
.venv-rtamt/bin/pip install -r ../../requirements/requirements-rtamt-py39.txt

# 3. optional: Julia packages (the Manifest pins every version)
julia --project=experiments/julia -e 'using Pkg; Pkg.instantiate()'

# 4. optional: DejaVu, see vendor/README.md; Java 11 and scala-cli on the PATH

# 5. scratch folders used by the run scripts for logs and per-cell caches
mkdir -p experiments/out ../stl_charging/experiments/out
```

`tools/heavy_gate.sh` replaces the authors' gate, which only queued heavy jobs (at most 4 at a time) and changed
nothing else. Scripts that call `../../tools/heavy_gate.sh run LABEL -- CMD` therefore run `CMD` directly.

## Data

Three public datasets. Put them under `papers/protocol_monitoring/data/raw/`; the download scripts do that.

| Dataset | Source and licence | Size | Script |
|---|---|---|---|
| Severson et al. 2019 (Nature Energy), three batches 2017-05-12, 2017-06-30, 2018-04-12; 140 cells, 124 in the cohort | data.matr.io, CC BY 4.0 | 8.3 GB | `data/download_severson.sh` |
| Attia et al. 2020 (Nature), validation batch 2019-01-24 ("batch9"), 45 cells, four-step policies | data.matr.io, CC BY 4.0 | 2.6 GB | `data/download_attia.sh` |
| HUST, Ma et al. 2022 (Energy Environ. Sci., doi:10.1039/D2EE01676A), 77 cells | Mendeley Data, doi:10.17632/nsc7hnsg4s, CC BY 4.0 | 1.19 GB (`our_data.zip`) | `data/download_hust.sh` |

```bash
cd papers/protocol_monitoring
sh data/download_severson.sh     # resumable; rewrites data/raw/SHA256SUMS.txt
sh data/download_attia.sh        # resumable; appends to data/raw/SHA256SUMS_attia.txt
sh data/download_hust.sh         # resumable; checks the byte count
git diff data/raw/               # no change in the hash lines = the same files as the authors'
shasum -a 256 data/raw/hust/our_data.zip; cat data/raw/hust/our_data.zip.sha256
```

`download_severson.sh` overwrites `data/raw/SHA256SUMS.txt` and `download_attia.sh` appends a line to
`data/raw/SHA256SUMS_attia.txt`, so `git diff` shows any difference from the authors' hashes. The data.matr.io
file identifiers in the scripts resolved on 2026-10-24 (Severson) and 2026-11-16 (Attia).

Dataset notes: `data/DATA_NOTES.md` (Severson: files, label corrections, signals, charge structure by batch;
Attia: section at the end), `data/processed_attia/ATTIA_NOTES.md`, `data/processed_hust/HUST_NOTES.md`,
`data/hust_probe/HUST_PROBE_2026-11-16.md`. The comparator folder also holds scripts for a fourth dataset
(UConn-MathWorks, `experiments/uconn/`, `data/raw/uconn/`) that this paper does not use; they read the folder named
by the environment variable `UCONN_DIR`.

## Pre-processing

From `papers/protocol_monitoring`. Elapsed times are not recorded for these steps.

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

## Comparators

The paper compares its specification with an event-based automaton of the declared protocol, a throughput-aware
checker, a fault editor and a physics-based (PyBaMM) charger. This comparator code base and the pre-processing
above are in `papers/protocol_monitoring` and come from a companion study by Kekatos, Komicheili and Lekidis. The
scripts of `papers/stl_charging` import its modules (`experiments/stl_monitor.py` holds the folder path in `COMP`)
and read its pre-processed per-cell files. Its own result files are not shipped, except the joint 199-charge rating
sample (section "Language-model raters") and the references of `run_tests.sh`.

Two comparator outputs must exist before the paper's scripts run (from `papers/protocol_monitoring`, after the
pre-processing):

```bash
.venv/bin/python experiments/ecm_identify.py                        # -> data/processed/ecm/params.csv
TAG=_D WIDEN=0.0 UQ=0.05 .venv/bin/python experiments/ecm_band.py   # -> data/processed/ecm/specs_D.json
export OMP_NUM_THREADS=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1 PAUSE_TRIG=1
DEADLINE_FIX=1 POSTLIMIT=1 .venv/bin/python experiments/categories.py --workers 4
                                                                    # -> experiments/out/categories_cache_99999_dl_pl.pkl
```

These are variant D of `experiments/run_e1_variants.sh` (without the Julia step) and the `categories` step of
`experiments/run_ptrig_core.sh`. Compare `specs_D.json` and `params.csv` with `data/reference_derived/processed/ecm/`.
`categories.py` also writes `results/categories_dl_pl.json` and `results/CATEGORIES_dl_pl.md` in the comparator
folder.

## Tests and smoke test

```bash
bash run_tests.sh                   # about a minute; no data needed
WITH_JULIA=1 bash run_tests.sh      # also the Julia reachability smoke run of the comparator
bash smoke_test.sh                  # seconds; needs the Severson pre-processing
```

`run_tests.sh` compiles every Python file, imports RTAMT in the second environment, imports the STL monitor and the
fault scripts (which resolve the comparator code), runs the comparator automaton on four synthetic four-step cells
(`attia_monitor.py --make-synthetic`) and compares the result with `papers/protocol_monitoring/results/ATTIA_*_synthetic*.md`,
runs DejaVu on `experiments/tests/toy_cv.qtl` when the jar, Java and scala-cli are present, and with `WITH_JULIA=1`
runs `experiments/julia/smoke.jl`.

`smoke_test.sh` runs the causality self-tests of the abstraction and of the comparator automaton (both must print
PASS), the measured level of the four excluded cells (`papers/stl_charging/results/S0B_LEVEL_436.md`) and the aged
charge of Figure 1 (`results/FIG_TRACE.md`). The two result files are overwritten and `git diff --stat` lists any
that changed. Empty output means the rerun reproduced the shipped numbers.

## Reproducing the paper

From `papers/stl_charging`, after the setup, the downloads, the pre-processing and the comparator outputs above.
Interpreters: `P=../protocol_monitoring/.venv/bin/python`, `RT=../protocol_monitoring/.venv-rtamt/bin/python`.
Monitor: `experiments/stl_monitor.py`, version 6 (`RAMP_RAW=1`). Seeds: see `README.md` in the folder. Elapsed times
are wall-clock times from the authors' logs on a shared machine, at most 4 workers; memory use was not recorded.

1. **Physical-charger traces** (Table 4). `s2b_sim_faults.py` runs the PyBaMM charger and stores the traces in
   `experiments/out/s2b_traces.pkl`; the main chain only recomputes from them. 94 min in the authors' log.

   ```bash
   mkdir -p experiments/out
   F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 ../protocol_monitoring/.venv/bin/python experiments/s2b_sim_faults.py --workers 4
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
   ../protocol_monitoring/.venv/bin/python experiments/s0c_calrule.py             # -> results/S0C_CALRULE.md, s0c_calrule.json
   sh experiments/run_calrule.sh       # Attia and HUST S1/S2a under the rule's V_S -> results/calrule/, HUST_*_CALRULE.md
   ../protocol_monitoring/.venv/bin/python experiments/s0c_calrule.py --compare   # appends the comparison to S0C_CALRULE.md
   ../protocol_monitoring/.venv/bin/python experiments/hust_qdiff.py              # -> results/HUST_QINT_QC.md
   ../protocol_monitoring/.venv-rtamt/bin/python experiments/check_rtamt_nstep.py results/check_rtamt_hust_out.csv --hust   # RTAMT on HUST
   ```

4. **Single scripts added after the chain** (run directly, `$P experiments/<script>`): `s3_margin.py`,
   `s3_interval.py`, `s3_band_curve.py` (Figure 2, `figures/risk_coverage.pdf`, and Table 8), `s4c_headroom.py`,
   `s4d_residual.py`, `s5_conformal_lb.py`, `faults_by_limit.py`, `s1_boot.py`, `adjudication_stl_r1.py`,
   `s2b_aut_crediting.py`, `fig_trace.py` (Figure 1), `ablation_dip.py` (with `run_ablation_dip.sh`),
   `rampraw_diff.py`, and the further analyses `s1_qc.py`, `volt_overshoot.py`. `s3_margin.py`, `s3_interval.py`,
   `s3_band_curve.py` and `s2a_*` need `F2B_EXACT=1` as in their usage lines. `rampraw_diff.py` compares numbers
   cited in the manuscript source, which is not included; its output `results/RAMPRAW_DIFF_AUTO.md` is shipped.

5. **Comparator rule variants** (threats to validity): `sh experiments/run_comp_trig.sh` (old outputs in
   `results/before_comp_trig/` and `results/before_comp_ptrig/`).

The 60-charge rating sample (`make_stl_ratingkit.py`, seed 20261116) was drawn once; rerun only
`adjudication_stl_r1.py`.

## Claims, tables and figures to scripts and results

Paths are relative to `papers/stl_charging`. `papers/stl_charging/README.md` is the authors' version of these
tables, with seeds and run-order notes.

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
| Table 7 (reuse) | none | values from the companion study's result files (not in this repository) |
| Table 8 (cell-clustered intervals) | `experiments/s3_band_curve.py` (`summarise`) | `results/s3_table_ci.csv`, `s3_band_curve_points.csv`, `S3_BAND_CURVE.md` |

| Claim (section) | Script | Result file |
|---|---|---|
| RTAMT agrees on 11,385 / 4,158 / 2,112 values (Sec. 4, 7.4, 7.5) | `experiments/check_rtamt_v3.py`, `check_rtamt_nstep.py` (`--hust`) | `experiments/rampraw_rtamt_v3.log`, `experiments/rampraw_rtamt_nstep.log`, `results/check_rtamt_hust.log` |
| Monitor cost 1.2 ms per charge (Sec. 4) | `experiments/s6_sensitivity.py`, `run_s6.sh` | `results/S6_SENSITIVITY.md` (machine not idle) |
| Enclosure against the 41-value grid (Sec. 5, 7.3) | `experiments/s4_predict.py` | `results/S5_SPLIT.md` |
| S1 bootstrap intervals (Sec. 7.1) | `experiments/s1_boot.py` | `results/S1_BOOT.md` |
| Adjudication of 199 charges (Sec. 7.1) | comparator `experiments/adjudication_trace.py`; `experiments/adjudication_stl_rampraw.py` | `../protocol_monitoring/results/ADJUDICATION.md`, `results/ADJUDICATION_STL_rampraw.md` |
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
| Comparator rule variants (Sec. 8) | `experiments/run_comp_trig.sh` | `results/S1_WHOLE_LIFE.md`, `results/before_comp_ptrig/`, `results/before_comp_trig/` |
| Throughput from the charge counter instead of the integrated current | `experiments/s1_qc.py` | `results/S1_QC.md`, `results/s1_cycles_qc.csv.gz` |
| Breakdown of the voltage-clause violations | `experiments/volt_overshoot.py` | `results/VOLT_OVERSHOOT.md`, `results/volt_overshoot.csv` |

## Language-model raters

The rating samples were rated by two language models, not by people: Claude Opus (rater A and adjudicator) and
Claude Sonnet (rater B), default sampling settings, November 2026. The exact model identifiers and access dates
were not recorded. A human two-rater pass on the same kits is an open item of the authors. The material is shipped
without personal data:

| Round | Instructions | Sample and key | Ratings and consensus |
|---|---|---|---|
| Joint 199-charge sample after cycle 100 (automaton strata AUT-A, AUT-B; STL strata STL-C to STL-F) | `papers/protocol_monitoring/results/adjudication/rater_kit/RATER_INSTRUCTIONS.md`, `ADJUDICATION_PROTOCOL.md` | `results/ADJUDICATION_post100_sample.csv`, `adjudication/KEY_ptrig.csv`, `strata_sizes.csv` | `adjudication/ratings_{A,B}_b{1,2,3}.csv`, `consensus.csv`, `disagreements.csv`, `adjudication_merged*.csv` |
| 60 admitted charges | `papers/stl_charging/results/adjudication_stl_r1/rater_kit/RATER_INSTRUCTIONS.md` | `SAMPLE.csv`, `KEY_do_not_open_before_rating.csv` | `ratings_*`, `consensus.csv`, `disagreements.csv`, `merged.csv` |

The rater plots are not shipped. To render them into a scratch copy, run the sampler (`make_stl_ratingkit.py`, or
the comparator's `rf_adjudication_sample.py --plots all` for the joint sample) in a separate clone; with the same
inputs and seeds it draws the same charges. Do not run a sampler in the working copy: it overwrites the sample and
the key.

## What is not in the repository

| Left out | Why | How to get it |
|---|---|---|
| Raw and pre-processed data (14 GB) | size; public datasets | sections "Data" and "Pre-processing" |
| `experiments/out/` of both folders: per-cell caches, categories caches, simulator traces | scratch, regenerated by the scripts | section "Comparators"; step 1 |
| Result files of the comparator folder other than the joint rating sample and the test references | not used by this paper | the comparator scripts write them |
| Uncited bulk outputs over 1 MB: `hust_s1_cycles*.csv.gz`, `attia_s1_cycles*.csv.gz`, `s3_band_curve.csv.gz`, `s4d_residual.csv.gz`, `regress_nstep_baseline.pkl` | regenerable per-charge outputs; the summaries cited by the paper are shipped | the script named in the output's file name |
| `results/before_*/` snapshot folders, except the files the manuscript cites | results of earlier rule versions | none |
| Superseded monitor versions (`stl_monitor_v1` to `v4`, `check_rtamt_v1`, `v2`, `check_edges_*`, `check_monotone_v2`, `run_chain_v3`, `v4`, `run_comp_v2`) and `*_before_*` code snapshots | not used for the reported numbers | none |
| Rater plots | regenerable | samplers, see above |
| DejaVu jar | redistribution terms not checked | `papers/protocol_monitoring/vendor/README.md` |
| Copy of the Severson authors' notebook | third-party file | GitHub link in "Pre-processing" |
| Manuscript, literature notes, internal status notes | not part of the artefact | none |

## Things that could not be reproduced or documented here

- Elapsed times are from the authors' logs on a shared machine; memory was never recorded.
- Exact language-model identifiers and access dates of the raters are not recorded.
- The DejaVu jar used (SHA-256 in `papers/protocol_monitoring/vendor/README.md`) was built locally; a jar built from
  the upstream sources may differ.
- Timings (`S6_SENSITIVITY.md` cost line, `S6_TIMING_IDLE.md`) depend on the machine and its load.
