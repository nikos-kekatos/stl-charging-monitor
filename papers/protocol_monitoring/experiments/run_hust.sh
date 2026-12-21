#!/bin/sh
# HUST run (2026-11-16): Attia regression under the edited code, then HUST categories + faults, int and qc.
cd "$(dirname "$0")/.."
G=../../tools/heavy_gate.sh
PY=.venv/bin/python
( ATTIA_NAME=ATTIAREG $G run attia_reg_int -- $PY experiments/attia_monitor.py --workers 4 > results/attia_reg_int.log 2>&1 ) &
( Q_SRC=qc ATTIA_NAME=ATTIAREG $G run attia_reg_qc -- $PY experiments/attia_monitor.py --workers 4 > results/attia_reg_qc.log 2>&1 ) &
wait
. experiments/hust_env.sh
( $G run hust_int -- $PY experiments/attia_monitor.py --workers 4 > results/hust_int.log 2>&1 ) &
( Q_SRC=qc $G run hust_qc -- $PY experiments/attia_monitor.py --workers 4 > results/hust_qc.log 2>&1 ) &
wait
echo done
