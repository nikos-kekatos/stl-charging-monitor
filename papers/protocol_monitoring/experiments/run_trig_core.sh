#!/bin/sh
# 2026-11-15 evening: regenerate every abstraction-dependent result with the limit-triggered rule
# (LIMIT_TRIG=1, DV_TRIG=5 mV, VLIM_MIN=2) and causal checker delays (CAUSAL_DELAY=1). All flags explicit because the
# code defaults changed today. Resumable via experiments/out/trig_done/. Simulator: run_trig_sim.sh (separate lane).
cd "$(dirname "$0")/.."
PY=.venv/bin/python; M=experiments/out/trig_done; mkdir -p $M
export OMP_NUM_THREADS=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1
step() { n=$1; shift; [ -f $M/$n ] && return 0
  echo "$(date +%H:%M) | $n | start | -" >> results/TRIG_RUNLOG.md
  if env "$@" > experiments/out/trig_$n.log 2>&1; then touch $M/$n; echo "$(date +%H:%M) | $n | done | experiments/out/trig_$n.log" >> results/TRIG_RUNLOG.md
  else echo "$(date +%H:%M) | $n | FAILED | experiments/out/trig_$n.log" >> results/TRIG_RUNLOG.md; exit 1; fi; }
step proto_dl     SUFFIX=_dl DEADLINE_FIX=1 F2B_EXACT=1 POSTLIMIT=1 $PY experiments/declared_protocol.py
step proto_plain  SUFFIX= DEADLINE_FIX=0 $PY experiments/declared_protocol.py --no-dejavu
step categories   DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/categories.py --workers 4
step fi_f2bx_dl   F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/fault_injection.py
step fi_f2bx      F2B_EXACT=1 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_plain     F2B_EXACT=0 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_sweep     F2B_EXACT=0 DEADLINE_FIX=0 $PY experiments/fault_injection.py --sweep
step fi_phys_dl   PHYS=1 F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/fault_injection.py
step fi_phys_f2bx PHYS=1 F2B_EXACT=1 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_phys      PHYS=1 F2B_EXACT=0 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step qstatic_f2bx F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/e1_qstatic.py
step qstatic      F2B_EXACT=0 DEADLINE_FIX=0 $PY experiments/e1_qstatic.py
step sweep_dl     F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/v4_switch_sweep.py
step combined     F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/v4_combined_test.py
step aged         F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_aged_faults.py --workers 4
for v in "eps1 EPS_Q=1" "eps3 EPS_Q=3" "band2 BAND_TOL=0.02" "band5 BAND_TOL=0.05" "conf5 CONFIRM_S=5" "conf15 CONFIRM_S=15"; do
  set -- $v; step sens_$1 SUFFIX=_dl_$1 DEADLINE_FIX=1 $2 $PY experiments/declared_protocol.py --no-dejavu
done
step sens_table   PREFIX=_dl DEADLINE_FIX=1 $PY experiments/protocol_sensitivity.py
step plateau      $PY experiments/plateau_noise.py
step coverage     $PY experiments/coverage_table.py
step selftest     DEADLINE_FIX=1 $PY experiments/selftest_protocol.py
step onset        F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_onset_split.py --workers 4
step curve        F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_switch_curve.py --workers 4
step ci           F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_ci_tables.py
step adjud        F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_adjudication_sample.py --plots all
step within       $PY experiments/vlim_within_policy.py
echo "$(date +%H:%M) | core | ALL DONE | -" >> results/TRIG_RUNLOG.md
zsh experiments/run_trig_reach.sh
