#!/bin/sh
# 2026-11-16: violation mechanisms + DIP_ADMIT / RAMP_RAW ablations (defaults off). Run through the gate:
#   ../../tools/heavy_gate.sh run abl_dip -- sh experiments/run_ablation_dip.sh
set -e
P=../paper_iet_cps_fastcharge/.venv/bin/python
$P experiments/viol_mech.py
for m in dip hull rampraw; do
  ABL=$m F2B_EXACT=1 DEADLINE_FIX=1 $P experiments/ablation_dip.py
  if [ $m = rampraw ]; then E="RAMP_RAW=1"; else E="DIP_ADMIT=$m"; fi
  env $E Q_SRC=int ATTIA_RESULTS=results/ablation_dip_$m $P experiments/attia_stl.py
  env $E Q_SRC=int ATTIA_RESULTS=results/ablation_dip_$m $P experiments/attia_stl.py --faults
done
$P experiments/ablation_dip.py --summary
