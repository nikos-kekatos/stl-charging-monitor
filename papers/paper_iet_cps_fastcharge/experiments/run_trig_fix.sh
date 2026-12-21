#!/bin/sh
# 2026-11-16: rerun the steps of run_trig_core.sh that had read stale per-cell caches (aged_faults/, switch_curve/,
# onset_split_cache.pkl, all from before the limit-triggered rule; moved to experiments/out/stale_before_trig/).
cd "$(dirname "$0")/.."
PY=.venv/bin/python; M=experiments/out/trig_done; mkdir -p $M
export OMP_NUM_THREADS=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1
step() { n=$1; shift; [ -f $M/$n ] && return 0
  echo "$(date +%H:%M) | $n | start (cache fix) | -" >> results/TRIG_RUNLOG.md
  if env "$@" > experiments/out/trig_$n.log 2>&1; then touch $M/$n; echo "$(date +%H:%M) | $n | done | experiments/out/trig_$n.log" >> results/TRIG_RUNLOG.md
  else echo "$(date +%H:%M) | $n | FAILED | experiments/out/trig_$n.log" >> results/TRIG_RUNLOG.md; exit 1; fi; }
step aged   F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_aged_faults.py --workers 4
step onset  F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_onset_split.py --workers 4 --fresh
step curve  F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_switch_curve.py --workers 4
step ci     F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_ci_tables.py
step adjud  F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_adjudication_sample.py --plots all
echo "$(date +%H:%M) | fix | ALL DONE | -" >> results/TRIG_RUNLOG.md
