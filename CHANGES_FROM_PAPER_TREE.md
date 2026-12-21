# Changes from the authors' working tree

The repository was assembled on 2026-11-18 by copying files from the authors' paper folders
(`papers/paper_iet_cps_fastcharge/` and `papers/paper_stl_charging/` of their working tree; the folder names are
kept). The paper folders themselves were not modified. This file lists every difference between a shipped file
and its source, and every file that is new.

## Code changes

| File | Change | Effect on behaviour |
|---|---|---|
| `papers/paper_iet_cps_fastcharge/experiments/run_redteam_fresh.sh` | The absolute path of the job gate on the authors' machine became `G=../../tools/heavy_gate.sh`, the relative path the other run scripts use. | None; the gate only queued jobs. |
| `papers/paper_iet_cps_fastcharge/experiments/uconn/one_step.py` | `DL = os.path.expanduser("~/Downloads")` became `DL = os.environ.get("UCONN_DIR", os.path.expanduser("~/Downloads"))`. The other UConn scripts take `DL` from this module. | None when `UCONN_DIR` is unset. |
| `papers/paper_iet_cps_fastcharge/data/raw/uconn/survey.py`, `derate.py` | Same change for `D`. | None when `UCONN_DIR` is unset. |
| `papers/paper_iet_cps_fastcharge/experiments/uconn/overhead/run_overhead.py` | Line 80 had a line break inside a string literal (a syntax error, so the file could not run in the form found). The break was replaced by `\n`. | The script runs again; the text it writes equals the last two lines of the shipped `results/UCONN_OVERHEAD.md`. |

No other code file differs from its source.

## New files

| File | Purpose |
|---|---|
| `README.md`, `CHANGES_FROM_PAPER_TREE.md`, `.gitignore` | documentation |
| `run_tests.sh`, `smoke_test.sh` | tests (README, "Tests and smoke test") |
| `requirements/requirements-main-py314.txt`, `requirements/requirements-rtamt-py39.txt` | `pip freeze` of the authors' `.venv` and `.venv-rtamt` on 2026-11-18, with a two-line header |
| `tools/heavy_gate.sh` | stand-in for the authors' job gate; `run LABEL -- CMD` runs `CMD` |
| `papers/paper_iet_cps_fastcharge/vendor/README.md` | where to get DejaVu; hash of the jar the authors used |
| `papers/paper_iet_cps_fastcharge/results/uconn_onestep.json.gz` | gzip of `results/uconn_onestep.json` (24 MB), byte-identical after `gunzip` |
| `papers/paper_iet_cps_fastcharge/data/reference_derived/` | copies of small derived tables from the authors' `data/processed*/` folders, for comparison (no script reads them) |
| `papers/paper_iet_cps_fastcharge/results/adjudication/ADJUDICATION_PROTOCOL.md` | copy of the authors' `reviews/ADJUDICATION_PROTOCOL.md` (the rating protocol cited by both papers); `adjudication_analysis.py` still names the old location in its docstring |

## Changes to shipped result files

| Files | Change |
|---|---|
| 52 log and result files (`papers/*/experiments/*.log`, `experiments/uconn/*.log`, `results/*.log`, `results/ATTIA_*.md` and their copies under `results/ablation_dip_*/` and `results/calrule/` of the STL paper) | The absolute prefix of the authors' working tree in printed paths and warnings was replaced by `<repo>/`. No number changed. |
| `papers/paper_iet_cps_fastcharge/results/ATTIA_{CATEGORIES,FAULTS}_synthetic{,_qc}.md` and `attia_{categories,faults}_synthetic{,_qc}.json` | Regenerated on 2026-11-18 with the shipped code and the authors' environment (`attia_monitor.py --make-synthetic DIR --cycles 320`, then `ATTIA_TAG=_synthetic`, `Q_SRC=int` and `qc`). The versions in the working tree dated from 2026-11-16 08:21, before later code edits (cycle counts 321 against 320, one column header, the order of equal counts). They are test references only; no paper cites them. The data path on line 3 reads `<tmp>/attia_synth`. |

## Left out

Listed with reasons in `README.md`, section "What is not in the repository". In short: data, scratch outputs
(`experiments/out/` and the per-file checkpoints), `*_before_*` code snapshots and superseded STL monitor versions,
the `results/before_*` snapshot folders except the files that the manuscripts cite (3 files of the IET paper, 2 of the STL paper, and the Markdown summaries of the STL folders `before_comp_trig/` and `before_comp_ptrig/`, which the STL claims map cites as folders), result files over 20 MB
(one shipped compressed), uncited result files over 1 MB, the rater plots, `experiments/redteam_science/`,
`results/REDTEAM_FRESH_RUNLOG.md` (internal job-coordination notes), logs of interrupted or failed runs, the DejaVu
jars, the copy of the Severson authors' notebook, the UConn e-mail draft, and the manuscripts, reviews, literature
notes and status files.

## Update of 2026-12-21

Files added from the STL paper folder: `experiments/rf_mf_envelope.py`, `rf_s2a_common.py`, `rf_s3_paired.py`,
`rf_s5_cellconf.py`, `s1_qc.py`, `volt_overshoot.py`, the log `experiments/s1_qc_20261221.log` (job-gate lines
removed), `figures/risk_coverage.tex`, `figures/trace_aged.tex`, and the result files `MF_ENVELOPE.md`, `S1_QC.md`,
`S2A_COMMON.md`, `S3_PAIRED.md`, `S5_CELLCONF.md`, `S6_TIMING_IDLE.md`, `VOLT_OVERSHOOT.md`, `mf_envelope.json`,
`volt_overshoot.csv` and `s1_cycles_qc.csv.gz`. From the IET folder, `experiments/categories.py` (optional
`PROC_DIR` environment variable, default unchanged) and `experiments/declared_protocol.py` (docstring only) were
refreshed. No other file changed.
