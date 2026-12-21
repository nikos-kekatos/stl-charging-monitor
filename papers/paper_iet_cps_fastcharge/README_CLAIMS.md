# Claims to artefacts (main_v4.tex, supplement_v4.tex)

Written 2026-11-17 for the readability review (S14 and the reproducibility recommendation). Every number in the
two .tex files carries a `% src:` comment naming its result file; this file is the reader-facing map. Paths are
relative to this folder. Default configuration of every run reported in the paper: `DEADLINE_FIX=1`, `VLIM_MIN=2`,
`LIMIT_TRIG=1`, `PAUSE_TRIG=1`, `END_FIX=1`, `F2B_EXACT=1`, `LEVEL_RES=1`, `DEADLINE_2D=1` (defaults of the scripts).

## Tables and figures of the main paper

| Item | Question | Result files | Scripts |
|---|---|---|---|
| Table 1 (tab:semantics) | What each category means, with running examples | results/LEVEL_48C.md, results/CATEGORIES_dl_pl.md, experiments/out/protocol_logs/2017-06-30_cell000.csv | experiments/categories.py, experiments/fig_traces.py |
| Figure 1 (fig:arch), Figure 2 (fig:automaton) | Pipeline and automaton | TikZ in main_v4.tex | specs/protocol_deadline.qtl, experiments/declared_protocol.py |
| Table 2 (tab:decision) | Verdicts to categories | results/CATEGORIES_dl_pl.md | experiments/categories.py categorise() |
| Figure 3 (fig:traces) | What each category looks like | figures/fig_traces.pdf | experiments/fig_traces.py |
| Table 3 (tab:causes) | Findings in cycles 1-100 | results/CATEGORIES_dl_pl.md | experiments/categories.py |
| Table 4 (tab:eol) | Findings over the whole life | results/CATEGORIES_dl_pl.md | experiments/categories.py |
| Table 5 (tab:rounds) | Rating rounds | results/ADJUDICATION.md, ADJUDICATION_ptrig.md, ADJUDICATION_DEV_R2.md, ADJUDICATION_R3.md, ADJUDICATION_HELDOUT.md | experiments/rf_adjudication_sample.py (seed 20261115), dev_r2_sample.py (20261117), r3_sample.py (20261118), heldout_sample.py (20261116); *_analysis.py |
| Section 6 verdicts | Model verdicts of reachability | results/E1_REACH_D.md, E1_REACH_Dfix.md, E1_ONLINE_D.md, REACH_CHECKS.md, REACH402.md, CORNER_MONOTONE.md | experiments/julia/e1_reach.jl, e1_online.jl, experiments/rf_reach_checks.py, rf_reach402.py |
| Table 6 (tab:faults) | Detection of injected faults, cycle 50 | results/FAULTS_f2bx_dl.md, fault_injection_f2bx_dl.json, E1_QSTATIC_f2bx.md, CI_TABLES_v4.md, FAULTS_CONCLUSIVE_CHECK.md | experiments/fault_injection.py, e1_qstatic.py |
| Table 7 (tab:sweep) | Switch-shift sweep | results/V4_SWITCH_SWEEP_dl.md, SWITCH_CURVE.md, CI_TABLES_v4.md | experiments/v4_switch_sweep.py, rf_switch_curve.py |
| Table 8 (tab:phys) | Simulated faults | results/V4_SIM_DEADLINE.md, PHYS_FAULTS.md, E1_QSTATIC_f2bx.md | experiments/phys/sim_charge.py, p1_phys_faults.py |
| Table 9 (tab:learned) | Learned detectors | results/ML_VALIDATION_F2BX.md, E2B_ML_HELDOUT_f2bx.md, E2B_MATCHED_f2bx.md, CATEGORIES_dl_pl.md | experiments/phys/p2_ml_baselines.py, e2_ml_percell.py, e2b_ml_heldout.py |
| Table 10 (tab:datasets) | Four datasets | results/CATEGORIES_dl_pl.md, ATTIA_CATEGORIES.md, ATTIA_FAULTS.md, HUST_SUMMARY.md, HUST_FAULTS.md, uconn_onestep.json, UCONN_ONESTEP.md, UCONN_FAULTS_NODECL.md | experiments/attia_monitor.py, run_hust.sh (hust_env.sh), experiments/uconn/one_step.py |
| Discussion, checker comparison | Checker vs automaton | results/BASELINE_TABLE_C.md, BASELINE_TABLE_F.md, ADJUDICATION_R3.md | experiments/baseline_table.py, r3_analysis.py |

## Headline claims

| Claim | Result file |
|---|---|
| Four 4.8C(80%)-4.8C cells run at 4.36C (4.3632-4.3641C) | results/LEVEL_48C.md |
| Proposition 1 delay bound holds; maximum 10.05 s | results/FAULTS_f2bx_dl.md |
| Deadline margin: no in-band start after a deadline verdict in cycles 1-100 | results/DEADLINE_GAP.md (experiments/rf_deadline_gap.py) |
| Checker agreement 91 / 97 / 98 %, kappa 0.85 / 0.93 / 0.96 | results/BASELINE_TABLE_C.md |
| Detection 99 % for both, naming 98 % for both | results/BASELINE_TABLE_F.md |
| Deviations after cycle 100: 37 of 41 sampled are departures | results/ADJUDICATION_DEV_R2.md |
| Corner exclusions 4,987 with 0 limits; 402 unavoidable, all reach the limit | results/REACH_CHECKS.md, REACH402.md |
| HUST: 1 deviation in 146,122 charges; 30.7 % insufficient evidence | results/HUST_SUMMARY.md |
| Gain spoofing: monitor detects at most 2 % | results/ATTACKS.md A3 |

## Software (as installed on 2026-11-17)

- Python 3.14.8 in `.venv`: numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, scikit-learn 1.9.1, pybamm 26.10.1.1,
  casadi 3.8.1, rtamt 0.3.5, matplotlib 3.11.2 (`.venv/bin/pip list`). The versions at the time of each run were
  not logged; these are the versions of the environment the results were produced in, as of this date.
- Julia 1.13.2 with ReachabilityAnalysis 0.33.0, LazySets 7.1.0, TaylorModels 0.11.1
  (`experiments/julia/Manifest.toml`).
- DejaVu: `vendor/dejavu.jar` (sha256 prefix 99fbc72ac9ba0dbf), run with OpenJDK 11.0.27.
- Hardware: a laptop with an Apple M4 Pro, timed while other jobs ran (main text, Monitoring cost; supplement, cost section).

## Language-model raters

Claude Opus (rater A, adjudicator) and Claude Sonnet (rater B), default sampling settings, November 2026. Exact model
identifiers and access dates are not recorded in the repo (AUTHOR item). Instructions:
results/adjudication/rater_kit/RATER_INSTRUCTIONS.md and the rater kits of adjudication_heldout, adjudication_dev_r2,
adjudication_r3.
