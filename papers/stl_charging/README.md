# Signal temporal logic paper: claims, tables and figures to scripts and result files

Supplementary map for the manuscript (written 2026-11-17 from the `% src:` comments of the source). Paths are relative to
`papers/stl_charging/` unless they start with `../protocol_monitoring/` (the companion study, whose
pre-processed per-cell files, fault editor, PyBaMM charger, automaton and checker are reused as comparators).
Every number in the paper carries a `% src:` comment in the manuscript source with the exact row, column or count; this file is
the coarse index.

## Environment

| Item | Value | Where it is recorded |
|---|---|---|
| Python (experiments) | 3.14.8 | `../protocol_monitoring/.venv/pyvenv.cfg` |
| NumPy, pandas, SciPy, PyBaMM, Matplotlib | 2.5.4, 3.1.0, 1.18.1, 26.10.1.1, 3.11.2 | dist-info folders in `../protocol_monitoring/.venv/lib/python3.14/site-packages` (installed 2026-10-24, PyBaMM 2026-10-29, before every run of this paper) |
| Python and RTAMT (cross-check) | 3.9.6, RTAMT 0.4.10 (NumPy 2.0.2) | `../protocol_monitoring/.venv-rtamt/` |
| Monitor | `experiments/stl_monitor.py`, version 6 (ramp exemption on raw samples, `RAMP_RAW=1`) | module docstring |
| Hardware | Apple M4 Pro, 12 cores, 24 GB of memory, macOS 15 | data availability statement of the paper |

Interpreters: `P=../protocol_monitoring/.venv/bin/python`, `RT=../protocol_monitoring/.venv-rtamt/bin/python`.
Heavy steps run through `../../tools/heavy_gate.sh` with at most 4 workers.

## Seeds and repetitions

| Use | Seed | Script |
|---|---|---|
| S3 added noise (three copies per charge) | NumPy `default_rng(s)`, s = 0, 1, 2 | `experiments/s3_band.py` (`perturb`), reused by `s3_margin.py`, `s3_interval.py`, `s3_band_curve.py` |
| S3 downsampling | offsets 0 and 1 (by two), 0 (by five); no randomness | `experiments/s3_band.py` (`PERT`) |
| Five split-calibration splits by cell | `default_rng(20261115)` | `experiments/s5_calibrate.py` |
| Split margins of the one-sided conformal lower bounds | `default_rng(sd)`, sd = 0..4 | `experiments/s5_conformal_lb.py` |
| Cell bootstrap, S1 whole-life intervals (1,000 resamples) | `default_rng(20261116)` | `experiments/s1_boot.py` |
| Cell bootstrap, headroom AUROC intervals (1,000 resamples) | `default_rng(20261116)` | `experiments/s4c_headroom.py` |
| Cell-clustered intervals of the band ablation (1,000 resamples) | `default_rng(0)` | `experiments/s3_band_curve.py` (`point_and_ci`) |
| Conformal lower-bound intervals (1,000 resamples) | `default_rng(0)` | `experiments/s5_conformal_lb.py` (`ci`) |
| Sample of 60 rated charges | 20261116 | `experiments/make_stl_ratingkit.py` |
| PyBaMM charger | `simulate(..., seed=0)` | `experiments/s2b_sim_faults.py` |

## Run order

`experiments/run_rampraw.sh` reruns every experiment of the main dataset and the four-step batch under monitor v6,
in this order: s0, s1, s1sum, s2a, s2a_f9, s0b, s2b (recomputed from stored traces), s3, s3f, s4, s5, s5split, s4b,
s6, s6sum, r2an, r3an, attia (int and qc, with and without faults), viol_mech, adjud, rtamt_v3, rtamt_nstep. Step log:
`results/R1_RUNLOG.md`. The other laboratory: `experiments/run_hust.sh`. The calibration rule: `experiments/run_calrule.sh`.
Later single scripts (run directly with `$P`): `s3_margin.py`, `s3_interval.py`, `s3_band_curve.py`, `s4c_headroom.py`,
`s4d_residual.py`, `s5_conformal_lb.py`, `faults_by_limit.py`, `s1_boot.py`, `adjudication_stl_r1.py`,
`s2b_aut_crediting.py`, `fig_trace.py`.

## Tables and figures

| Item | Script | Result file |
|---|---|---|
| Figure 1 (trace of an aged charge; intro example) | `experiments/fig_trace.py` | `figures/trace_aged.pdf`, `results/FIG_TRACE.md` |
| Table 1 (constants) | `experiments/s0_dev_constants.py`, `experiments/stl_monitor.py` | `results/S0_DEV_CONSTANTS.md` |
| Table 2 (whole-life verdicts) | `experiments/s1_whole_life.py`, `experiments/s1_summary.py` | `results/s1_summary.json`, `results/s1_cycles.csv.gz`, `results/S1_WHOLE_LIFE.md` |
| Table 3 (faults on recorded charges) | `experiments/s2a_recorded_faults.py` | `results/S2A_RECORDED_FAULTS.md` ("Uniform crediting" table) |
| Table 4 (faults in the physical charger) | `experiments/s2b_sim_faults.py` (`--summary`), `experiments/s2b_restl.py`, `experiments/s2b_aut_crediting.py` | `results/S2B_SIM_FAULTS.md`, `results/S2B_AUT_CREDITING.md` |
| Table 5 (band ablation) | `experiments/s3_band.py`, `experiments/s3_by_factor.py`, `experiments/s3_margin.py`, `experiments/s3_interval.py`, `experiments/r2_analyses.py`, `experiments/r3_analyses.py` | `results/S3_BY_FACTOR.md`, `results/S3_BAND.md`, `results/S3_MARGIN.md`, `results/S3_INTERVAL.md`, `results/R2_ANALYSES.md` (A), `results/R3_ANALYSES.md` (N1) |
| Figure 2 (band against abstaining monitors) | `experiments/s3_band_curve.py` (`plot`; points with at most 100 conclusive unedited verdicts or an empty correctness denominator are left out, since 2026-11-17) | `figures/risk_coverage.pdf` from `results/s3_band_curve_points.csv`, `results/s3_margin_curve.csv`, `results/s3_interval_curve.csv` |
| Table 6 (calibration by cycle range) | `experiments/s4_predict.py`, `experiments/s5_calibrate.py`, `experiments/s5_split.py` | `results/S5_CALIBRATION.md`, `results/S5_SPLIT.md`, `results/R2_ANALYSES.md` (B) |
| Table 7 (reuse) | none | values from the companion study's result files (not in this repository) |
| Table 8 (cell-clustered intervals) | `experiments/s3_band_curve.py` (`summarise`) | `results/s3_table_ci.csv`, `results/s3_band_curve_points.csv`, `results/S3_BAND_CURVE.md` |

## Claims in the text

| Claim (section) | Script | Result file |
|---|---|---|
| RTAMT agrees on 11,385 / 4,158 / 2,112 values (Sec. 4, 7.4, 7.5) | `experiments/check_rtamt_v3.py`, `experiments/check_rtamt_nstep.py` (`--hust`) | `experiments/rampraw_rtamt_v3.log`, `experiments/rampraw_rtamt_nstep.log`, `results/check_rtamt_hust.log` |
| Monitor cost 1.2 ms per charge (Sec. 4) | `experiments/s6_sensitivity.py`, `experiments/run_s6.sh` | `results/S6_SENSITIVITY.md` (machine not idle) |
| Enclosure against the 41-value grid (Sec. 5, 7.3) | `experiments/s4_predict.py` | `results/S5_SPLIT.md` |
| S1 bootstrap intervals (Sec. 7.1) | `experiments/s1_boot.py` | `results/S1_BOOT.md` |
| Adjudication of 199 charges (Sec. 7.1) | companion `experiments/adjudication_trace.py`; `experiments/adjudication_stl_rampraw.py` | `../protocol_monitoring/results/ADJUDICATION.md`, `results/ADJUDICATION_STL_rampraw.md` |
| Sample of 60 admitted charges (Sec. 7.1) | `experiments/make_stl_ratingkit.py`, `experiments/adjudication_stl_r1.py` | `results/ADJUDICATION_STL_R1.md`, `results/adjudication_stl_r1/` |
| F9 spikes hidden by the 1 s hold (Sec. 7.1, 8) | `experiments/s2a_f9_hidden.py` | `results/S2A_F9_HIDDEN.md` |
| Fault detection split by limit contact (Sec. 7.1, 9) | `experiments/faults_by_limit.py` | `results/FAULTS_BY_LIMIT.md` |
| U4 misses and the advance flag (Sec. 7.1, 8) | `experiments/r2_analyses.py` | `results/R2_ANALYSES.md` (D) |
| Automaton U3 obligations and crediting rule (Sec. 7.1) | `experiments/s2b_aut_crediting.py` | `results/S2B_AUT_CREDITING.md` |
| Sensitivity to the constants (Sec. 7.2) | `experiments/s6_sensitivity.py`, `experiments/s6_summary.py` | `results/S6_SENSITIVITY.md`, `results/R3_ANALYSES.md` (F10) |
| Headroom rule and AUROC (Sec. 7.3) | `experiments/s4c_headroom.py` | `results/S4C_HEADROOM.md` |
| One-sided conformal lower bounds (Sec. 7.3) | `experiments/s5_conformal_lb.py` | `results/S5_CONFORMAL_LB.md` |
| Model clause and residual (Sec. 7.3) | `experiments/s4b_model_clause.py`, `experiments/s4d_residual.py` | `results/S4B_MODEL_CLAUSE.md`, `results/S4D_RESIDUAL.md` |
| Four-step batch (Sec. 7.4) | `experiments/attia_stl.py`, `experiments/viol_mech.py` | `results/ATTIA_S1.md`, `results/ATTIA_S1_QC.md`, `results/ATTIA_S2A.md`, `results/ATTIA_VIOL_MECH.md` |
| Other laboratory (Sec. 7.5) | `experiments/hust_stl.py`, `experiments/hust_qdiff.py` | `results/HUST_S1.md`, `results/HUST_S1_QC.md`, `results/HUST_S1_VLS.md`, `results/HUST_S2A.md`, `results/HUST_QINT_QC.md` |
| Calibration rule for V_S and T_R (Sec. 7.5) | `experiments/s0c_calrule.py` | `results/S0C_CALRULE.md`, `results/HUST_S2A_CALRULE.md`, `results/calrule/` |
| Ramp exemption on raw samples vs grid (Sec. 8, threats) | `experiments/rampraw_diff.py`, `experiments/ablation_dip.py` | `results/RAMPRAW_DIFF.md`, `results/ABLATION_DIP.md` |
| Companion rule variants (Sec. 8, threats) | `experiments/run_comp_trig.sh` | `results/S1_WHOLE_LIFE.md`, `results/before_comp_ptrig/`, `results/before_comp_trig/` |

## Implementation notes (moved out of the paper text)

- The RTAMT cross-check of monitor version 3 found that the start-up window `t >= T_R` skipped a grid point, because
  the grid time carried floating-point error (5.999999 s). Since version 4 the grid time is rounded to 1e-6 s, and every
  experiment of the paper uses a version with this rounding (`experiments/stl_monitor.py`, `grid()`;
  `experiments/check_rtamt_v3.py`).
- Results of earlier monitor versions are kept in `results/before_*` folders; the paper reports only version 6.

## Further analyses

| Claim | Script | Result files |
|---|---|---|
| Verdicts with the throughput from the cycler's charge counter instead of the integrated current (146 of 78,639 charges after cycle 100 change verdict; violations 775 and 757) | `experiments/s1_qc.py` | `results/S1_QC.md`, `results/s1_cycles_qc.csv.gz`, `experiments/s1_qc_20261221.log` |
| Breakdown of the 413 voltage-clause violations (60 cells, 95.6 % in the last tenth of life, median peak 9.1 mV above 3.6 V) | `experiments/volt_overshoot.py` | `results/VOLT_OVERSHOOT.md`, `results/volt_overshoot.csv` |
