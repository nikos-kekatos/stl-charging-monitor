#!/bin/sh
# S6 sensitivity (review r2, 2026-11-15): one process per configuration, 4 workers, sequential. Resumable: skips
# configurations whose output exists. Log: experiments/s6.log
cd "$(dirname "$0")/.."
P=../paper_iet_cps_fastcharge/.venv/bin/python
run() { n=$1; shift; [ -f results/s6/$n.csv.gz ] && return 0; env NAME=$n "$@" $P experiments/s6_sensitivity.py --workers 4 >> experiments/s6.log 2>&1 || echo "FAILED $n" >> experiments/s6.log; }
run base
run VL_S_lo VL_S=3.5990
run VL_S_hi VL_S=3.6000
run VL_P_lo VL_P=3.585
run VL_P_hi VL_P=3.595
run DV_S_lo DV_S=0.001
run DV_S_hi DV_S=0.003
run DV_H_lo DV_H=0.010
run DV_H_hi DV_H=0.020
run KAPPA_lo KAPPA=0.03
run KAPPA_hi KAPPA=0.07
run TAU_lo TAU_REL=0.005 TAU_ABS=0.005
run TAU_hi TAU_REL=0.02 TAU_ABS=0.02
run EPS_lo EPS=1.5
run EPS_hi EPS=2.5
run T_P_lo T_P=1
run T_P_hi T_P=3
run T_R_lo T_R=4
run T_R_hi T_R=8
run T_E_lo T_E=6
run T_E_hi T_E=10
echo "S6 DONE $(date +%H:%M)" >> experiments/s6.log
