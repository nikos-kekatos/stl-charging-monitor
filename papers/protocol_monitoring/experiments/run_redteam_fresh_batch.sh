#!/bin/sh
# Fresh red team v4: #4/#5 aged faults + masking, then #6 switch curve, in ONE gated job (gate v2 lane, 4 workers).
# Both steps are resumable (per-cell caches in experiments/out/aged_faults and experiments/out/switch_curve).
cd "$(dirname "$0")/.."
export F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 OMP_NUM_THREADS=1
log() { echo "$(date +%H:%M) | $1 | $2 | $3 | $4" >> results/REDTEAM_FRESH_RUNLOG.md; }
.venv/bin/python experiments/rf_aged_faults.py --workers 4 > experiments/out/rf_aged.log 2>&1 && log "#4/#5" rf_aged_faults.py done results/AGED_FAULTS.md || { log "#4/#5" rf_aged_faults.py FAILED experiments/out/rf_aged.log; exit 1; }
.venv/bin/python experiments/rf_switch_curve.py --workers 4 > experiments/out/rf_curve.log 2>&1 && log "#6" rf_switch_curve.py done results/SWITCH_CURVE.md || { log "#6" rf_switch_curve.py FAILED experiments/out/rf_curve.log; exit 1; }
