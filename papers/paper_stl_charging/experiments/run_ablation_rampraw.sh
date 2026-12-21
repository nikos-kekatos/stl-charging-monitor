#!/bin/sh
# rerun of the rampraw part of run_ablation_dip.sh after the stale-hold fix in grid() (2026-11-16)
set -e
P=../paper_iet_cps_fastcharge/.venv/bin/python
ABL=rampraw F2B_EXACT=1 DEADLINE_FIX=1 $P experiments/ablation_dip.py
RAMP_RAW=1 Q_SRC=int ATTIA_RESULTS=results/ablation_dip_rampraw $P experiments/attia_stl.py
RAMP_RAW=1 Q_SRC=int ATTIA_RESULTS=results/ablation_dip_rampraw $P experiments/attia_stl.py --faults
$P experiments/ablation_dip.py --summary
