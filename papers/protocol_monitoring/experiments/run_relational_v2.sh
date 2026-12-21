#!/bin/zsh
# Revised relational evaluation for the three signals, persistence 3 (all monitors) and 1 (sensitivity).
cd "$(dirname "$0")/.."
export PYTHONWARNINGS=ignore
for P in 3 1; do
  PERSIST=$P .venv/bin/python experiments/relational_v2.py > /dev/null
  SIGNAL=hv_mV SLOPES=0.25,0.5,1.0,2.0 PERSIST=$P .venv/bin/python experiments/relational_v2.py > /dev/null
  SIGNAL=dT_dC FLOOR=0.05 FLOOR_Z=0.02 SLOPES=0.005,0.01,0.02,0.04 PERSIST=$P .venv/bin/python experiments/relational_v2.py > /dev/null
done
