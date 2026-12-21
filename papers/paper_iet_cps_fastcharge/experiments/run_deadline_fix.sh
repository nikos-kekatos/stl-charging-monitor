#!/bin/sh
# Red team v4 deadline fix (2026-11-14): every rerun with DEADLINE_FIX=1. Run on AC power.
# usage: sh experiments/run_deadline_fix.sh > experiments/out/run_deadline_fix.log 2>&1
set -e
cd "$(dirname "$0")/.."
PY=.venv/bin/python
export DEADLINE_FIX=1
echo "== 1 conformance cycles 1-100 with DejaVu"; SUFFIX=_dl $PY experiments/declared_protocol.py > experiments/out/dl_protocol.log 2>&1
echo "== 2 categories, whole life"; $PY experiments/categories.py --workers 8 > experiments/out/dl_categories.log 2>&1
echo "== 3 recorded faults"; F2B_EXACT=1 $PY experiments/fault_injection.py > experiments/out/dl_fi_f2bx.log 2>&1
$PY experiments/fault_injection.py > experiments/out/dl_fi.log 2>&1
PHYS=1 F2B_EXACT=1 $PY experiments/fault_injection.py > experiments/out/dl_fi_phys.log 2>&1
echo "== 4 switch sweep"; $PY experiments/v4_switch_sweep.py > experiments/out/dl_sweep.log 2>&1
echo "== 5 simulator and attacks"; $PY experiments/v4_sim_deadline.py --workers 8 > experiments/out/dl_sim.log 2>&1
echo "== done"
