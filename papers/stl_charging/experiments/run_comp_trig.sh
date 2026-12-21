#!/bin/sh
# 2026-11-16: companion comparators regenerated under the companion's limit-triggered taper rule (LIMIT_TRIG=1,
# DV_TRIG=5 mV, VLIM_MIN=2, CAUSAL_DELAY=1, END_FIX=1; comparator categories cache of 2026-11-15 23:17). STL verdicts do
# not depend on these flags. S2b comparator columns are recomputed from the stored traces. Old outputs: results/before_comp_trig/.
cd "$(dirname "$0")/.."
P=../protocol_monitoring/.venv/bin/python
unset COMP_CACHE; export VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1 PAUSE_TRIG=1 OMP_NUM_THREADS=1 WORKERS=4
log() { echo "$(date +%H:%M) | $1 | $2" >> results/R1_RUNLOG.md; }
step() { name=$1; shift; log "comp_trig:$name" start; "$@" > experiments/comp_trig_$name.log 2>&1 && log "comp_trig:$name" done || { log "comp_trig:$name" FAILED; exit 1; }; }
step s1 $P experiments/s1_whole_life.py --workers 4
step s1sum $P experiments/s1_summary.py
step s2a env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2a_recorded_faults.py
step s2a_f9 env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2a_f9_hidden.py
step s2b env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2b_reproto.py
step r2an $P experiments/r2_analyses.py
log comp_trig CHAIN_DONE
