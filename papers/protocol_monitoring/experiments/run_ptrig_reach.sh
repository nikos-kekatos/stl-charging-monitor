#!/bin/zsh
# 2026-11-15: reachability evaluations with observed limit events from the VLIM_MIN=2 protocol logs.
# Julia offline inputs (specs*.json) do not depend on the abstraction; online problems are regenerated and Julia is
# rerun only if they changed.
cd "$(dirname "$0")/.."
PY=.venv/bin/python; E=data/processed/ecm; export VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 END_FIX=1 PAUSE_TRIG=1 OMP_NUM_THREADS=1
log() { echo "$(date +%H:%M) | reach | $1 | $2" >> results/PTRIG_RUNLOG.md; }
for t in "" _B _C _D _Dfix; do TAG=$t $PY experiments/ecm_eval.py > experiments/out/ptrig_ecm_eval$t.log 2>&1 || { log "ecm_eval $t" FAILED; exit 1; }; done
log "ecm_eval A,B,C,D,Dfix" done
for t in _C _D; do
  cp $E/online_problems$t.json $E/online_problems${t}_before_ptrig.json
  TAG=$t $PY experiments/e1_online_prep.py > experiments/out/ptrig_prep$t.log 2>&1 || { log "prep $t" FAILED; exit 1; }
  if cmp -s $E/online_problems$t.json $E/online_problems${t}_before_ptrig.json; then log "prep $t" "problems unchanged, no Julia rerun"
  else log "prep $t" "problems CHANGED, Julia rerun"; TAG=$t I_TOL=0.002 julia --project=experiments/julia experiments/julia/e1_online.jl > experiments/out/ptrig_julia$t.log 2>&1 || exit 1; fi
done
cp $E/online_problems_D.json $E/online_problems_Dfix.json
if ! cmp -s $E/online_problems_D.json $E/online_problems_D_before_ptrig.json; then
  END_FIX=1 TAG=_Dfix I_TOL=0.002 julia --project=experiments/julia experiments/julia/e1_online.jl > experiments/out/ptrig_julia_Dfix.log 2>&1 || exit 1; fi
for t in _C _D _Dfix; do TAG=$t $PY experiments/e1_online_eval.py > experiments/out/ptrig_online_eval$t.log 2>&1 || { log "online_eval $t" FAILED; exit 1; }; done
for t in _C _D; do TAG=$t $PY experiments/e1_point.py > experiments/out/ptrig_point$t.log 2>&1 || { log "point $t" FAILED; exit 1; }; done
log "online_eval C,D,Dfix + point C,D" done
$PY experiments/rf_reach_checks.py > experiments/out/ptrig_reach_checks.log 2>&1 && log rf_reach_checks done || { log rf_reach_checks FAILED; exit 1; }
log "ALL DONE" -
