#!/bin/sh
# HUST chain (2026-11-16): S1 and S2a with Q_SRC=int and qc, then the VL_S ablation (S1, int). Through the gate.
cd "$(dirname "$0")/.."
PY=../paper_iet_cps_fastcharge/.venv/bin/python
G=../../tools/heavy_gate.sh
log() { echo "$(date +%H:%M) | hust:$1 | $2" >> results/R1_RUNLOG.md; }
step() { n=$1; shift; log $n start; "$@" > results/hust_$n.log 2>&1 || { log $n FAIL; exit 1; }; log $n done; }
step s1 $G run hust_s1 -- $PY experiments/hust_stl.py
step s2a $G run hust_s2a -- $PY experiments/hust_stl.py --faults
step s1_qc env Q_SRC=qc $G run hust_s1_qc -- $PY experiments/hust_stl.py
step s2a_qc env Q_SRC=qc $G run hust_s2a_qc -- $PY experiments/hust_stl.py --faults
step s1_vls env VL_S=3.598 $G run hust_s1_vls -- $PY experiments/hust_stl.py
log chain CHAIN_DONE
