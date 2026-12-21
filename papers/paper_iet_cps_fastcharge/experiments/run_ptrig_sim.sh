#!/bin/sh
# 2026-11-15 evening: closed-loop simulator (V4_SIM_DEADLINE) and its checker comparison under the limit-triggered rule.
cd "$(dirname "$0")/.."
PY=.venv/bin/python; M=experiments/out/ptrig_done; mkdir -p $M
export OMP_NUM_THREADS=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 PAUSE_TRIG=1
step() { n=$1; shift; [ -f $M/$n ] && return 0
  echo "$(date +%H:%M) | $n | start | -" >> results/PTRIG_RUNLOG.md
  if env "$@" > experiments/out/ptrig_$n.log 2>&1; then touch $M/$n; echo "$(date +%H:%M) | $n | done | experiments/out/ptrig_$n.log" >> results/PTRIG_RUNLOG.md
  else echo "$(date +%H:%M) | $n | FAILED | experiments/out/ptrig_$n.log" >> results/PTRIG_RUNLOG.md; exit 1; fi; }
step sim_full     F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/v4_sim_deadline.py --workers 4
step qstatic_a2   F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/e1_qstatic_a2.py
echo "$(date +%H:%M) | sim | ALL DONE | -" >> results/PTRIG_RUNLOG.md
