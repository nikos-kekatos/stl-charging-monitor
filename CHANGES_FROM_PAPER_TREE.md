# Provenance

The files of this repository were copied from the authors' working tree (the paper folder and the comparator
folder). The changes made when the repository was assembled are listed below; no number in a result file changed.

## Code changes

| File | Change | Effect on behaviour |
|---|---|---|
| `papers/protocol_monitoring/experiments/run_redteam_fresh.sh` | The absolute path of the job gate on the authors' machine became `G=../../tools/heavy_gate.sh`, the relative path the other run scripts use; the job labels were shortened. | None; the gate only queued jobs. |
| `papers/protocol_monitoring/experiments/uconn/one_step.py` | `DL = os.path.expanduser("~/Downloads")` became `DL = os.environ.get("UCONN_DIR", os.path.expanduser("~/Downloads"))`. The other UConn scripts take `DL` from this module. | None when `UCONN_DIR` is unset. |
| `papers/protocol_monitoring/data/raw/uconn/survey.py`, `derate.py` | Same change for `D`. | None when `UCONN_DIR` is unset. |
| `papers/protocol_monitoring/experiments/uconn/overhead/run_overhead.py` | A line break inside a string literal (a syntax error) was replaced by `\n`. | The script runs. |
| `papers/stl_charging/experiments/*.py` | The module-level variable that holds the path of the comparator folder is named `COMP` (`stl_monitor.COMP`), and the derived path in `s2b_sim_faults.py` is `COMPX`. | None. |
| `papers/protocol_monitoring/experiments/rf_adjudication_sample.py`, `adjudication_analysis.py` | The strata of the joint rating sample that hold the automaton's findings are named `AUT-A` and `AUT-B`; the summary key of `adjudication_analysis.py` is `aut_weighted_departure`; the default value of `COMP_SRC` is `cache`. | None; the same labels were changed in the shipped sample, key, ratings and summaries. |

## Renames and text changes

- The two folders are `papers/stl_charging` (the paper) and `papers/protocol_monitoring` (the comparators). Every
  path in code, run scripts, logs and notes was updated to these names.
- The absolute prefix of the authors' working tree in printed paths and warnings of log and result files was
  replaced by `<repo>/`.
- Cross-references to internal notes that are not shipped (status and literature notes) were removed from comments,
  docstrings and the claims map; review provenance in docstrings is worded as internal critique.

## Files added

| File | Purpose |
|---|---|
| `README.md`, `CHANGES_FROM_PAPER_TREE.md`, `.gitignore` | documentation |
| `run_tests.sh`, `smoke_test.sh` | tests (README, "Tests and smoke test") |
| `requirements/requirements-main-py314.txt`, `requirements/requirements-rtamt-py39.txt` | `pip freeze` of the authors' `.venv` and `.venv-rtamt` on 2026-11-18, with a two-line header |
| `tools/heavy_gate.sh` | stand-in for the authors' job gate; `run LABEL -- CMD` runs `CMD` |
| `papers/protocol_monitoring/vendor/README.md` | where to get DejaVu; hash of the jar the authors used |
| `papers/protocol_monitoring/data/reference_derived/` | copies of small derived tables from the authors' `data/processed*/` folders, for comparison (no script reads them) |
| `papers/protocol_monitoring/results/adjudication/ADJUDICATION_PROTOCOL.md` | copy of the authors' rating protocol of the joint sample |
| `papers/protocol_monitoring/results/ATTIA_{CATEGORIES,FAULTS}_synthetic{,_qc}.md`, `attia_{categories,faults}_synthetic{,_qc}.json` | test references for `run_tests.sh`, generated on 2026-11-18 with the shipped code (`attia_monitor.py --make-synthetic DIR --cycles 320`, then `ATTIA_TAG=_synthetic`, `Q_SRC=int` and `qc`) |

Files left out are listed in `README.md`, section "What is not in the repository".
