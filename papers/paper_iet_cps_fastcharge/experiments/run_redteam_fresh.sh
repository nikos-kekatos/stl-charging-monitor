#!/bin/sh
# Fresh red team v4 heavy runs (2026-11-15), each step through the shared heavy gate; resumable (per-cell caches).
cd "$(dirname "$0")/.."
G=../../tools/heavy_gate.sh
export F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 OMP_NUM_THREADS=2
log() { echo "$(date +%H:%M) | $1 | $2 | $3 | $4" >> results/REDTEAM_FRESH_RUNLOG.md; }
for step in "$@"; do
  case $step in
    onset) $G run "iet:onset_split" -- .venv/bin/python experiments/rf_onset_split.py --workers 4 > experiments/out/rf_onset.log 2>&1 && log "#3" rf_onset_split.py done results/ONSET_SPLIT.md || log "#3" rf_onset_split.py FAILED experiments/out/rf_onset.log ;;
    aged) $G run "iet:aged_faults" -- .venv/bin/python experiments/rf_aged_faults.py --workers 4 > experiments/out/rf_aged.log 2>&1 && log "#4/#5" rf_aged_faults.py done results/AGED_FAULTS.md || log "#4/#5" rf_aged_faults.py FAILED experiments/out/rf_aged.log ;;
    curve) $G run "iet:switch_curve" -- .venv/bin/python experiments/rf_switch_curve.py --workers 4 > experiments/out/rf_curve.log 2>&1 && log "#6" rf_switch_curve.py done results/SWITCH_CURVE.md || log "#6" rf_switch_curve.py FAILED experiments/out/rf_curve.log ;;
  esac
done
echo CHAIN_DONE >> experiments/out/rf_chain.log
