#!/bin/sh
# 2026-11-15: regenerate every abstraction-dependent result with the new default VLIM_MIN=2.
# Resumable: a step is skipped when its marker exists in experiments/out/vlim2_done/.
cd "$(dirname "$0")/.."
PY=.venv/bin/python; M=experiments/out/vlim2_done; mkdir -p $M
export OMP_NUM_THREADS=1 VLIM_MIN=2
step() { n=$1; shift; [ -f $M/$n ] && return 0
  echo "$(date +%H:%M) | $n | start | -" >> results/VLIM2_RUNLOG.md
  if env "$@" > experiments/out/vlim2_$n.log 2>&1; then touch $M/$n; echo "$(date +%H:%M) | $n | done | experiments/out/vlim2_$n.log" >> results/VLIM2_RUNLOG.md
  else echo "$(date +%H:%M) | $n | FAILED | experiments/out/vlim2_$n.log" >> results/VLIM2_RUNLOG.md; exit 1; fi; }
step proto_dl     SUFFIX=_dl DEADLINE_FIX=1 $PY experiments/declared_protocol.py
step proto_plain  SUFFIX= DEADLINE_FIX=0 $PY experiments/declared_protocol.py --no-dejavu
step fi_f2bx_dl   F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/fault_injection.py
step fi_f2bx      F2B_EXACT=1 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_plain     DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_sweep     DEADLINE_FIX=0 $PY experiments/fault_injection.py --sweep
step fi_phys_dl   PHYS=1 F2B_EXACT=1 DEADLINE_FIX=1 $PY experiments/fault_injection.py
step fi_phys_f2bx PHYS=1 F2B_EXACT=1 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step fi_phys      PHYS=1 DEADLINE_FIX=0 $PY experiments/fault_injection.py
step sweep_dl     DEADLINE_FIX=1 $PY experiments/v4_switch_sweep.py
step combined     F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/v4_combined_test.py
step sim_full     DEADLINE_FIX=1 $PY experiments/v4_sim_deadline.py --workers 4
for v in "eps1 EPS_Q=1" "eps3 EPS_Q=3" "band2 BAND_TOL=0.02" "band5 BAND_TOL=0.05" "conf5 CONFIRM_S=5" "conf15 CONFIRM_S=15"; do
  set -- $v; step sens_$1 SUFFIX=_dl_$1 DEADLINE_FIX=1 $2 $PY experiments/declared_protocol.py --no-dejavu
done
step sens_table   PREFIX=_dl DEADLINE_FIX=1 $PY experiments/protocol_sensitivity.py
step plateau      $PY experiments/plateau_noise.py
step coverage     $PY experiments/coverage_table.py
step selftest     DEADLINE_FIX=1 $PY experiments/selftest_protocol.py
step onset        F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_onset_split.py --workers 4
step curve        F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $PY experiments/rf_switch_curve.py --workers 4
echo "$(date +%H:%M) | core | ALL DONE | -" >> results/VLIM2_RUNLOG.md
