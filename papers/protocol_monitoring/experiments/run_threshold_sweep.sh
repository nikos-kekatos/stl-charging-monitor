#!/bin/sh
# Steelman round 2 (2026-11-16), internal critique A MAJOR 2: sensitivity of the Severson whole-life category shares to the
# thresholds set by inspection. Each variant changes one threshold from the paper configuration and writes tagged
# outputs (results/CATEGORIES_dl_pl_<tag>.md, experiments/out/categories_cache_99999_dl_pl_<tag>.pkl); the paper
# outputs are not touched. Summary: experiments/threshold_sweep_table.py -> results/THRESHOLD_SWEEP.md
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export OMP_NUM_THREADS=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1 PAUSE_TRIG=1 DEADLINE_FIX=1 POSTLIMIT=1 F2B_EXACT=1 ONSET_MIN=2
for v in "_dv3 DV_TRIG=0.003" "_dv8 DV_TRIG=0.008" "_vl1 VLIM_MIN=1" "_vl3 VLIM_MIN=3" "_on1 ONSET_MIN=1" "_on3 ONSET_MIN=3" "_cv5960 VMAX_CV=3.596" "_cv5980 VMAX_CV=3.598"; do
  set -- $v
  [ -f experiments/out/categories_cache_99999_dl_pl$1.pkl ] && continue
  env CAT_TAG=$1 $2 $PY experiments/categories.py --workers 4 > experiments/out/sweep$1.log 2>&1 || echo "FAILED $1"
done
echo ALL DONE
