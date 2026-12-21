#!/bin/sh
# Sensitivity runs with the corrected deadline (red team v4, 2026-11-14). Waits for AC power before it starts.
cd "$(dirname "$0")/.."
until pmset -g batt | grep -q "AC Power"; do sleep 60; done
PY=.venv/bin/python
export DEADLINE_FIX=1
SUFFIX=_dl_eps1 EPS_Q=1 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_eps1.log 2>&1
SUFFIX=_dl_eps3 EPS_Q=3 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_eps3.log 2>&1
SUFFIX=_dl_band2 BAND_TOL=0.02 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_band2.log 2>&1
SUFFIX=_dl_band5 BAND_TOL=0.05 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_band5.log 2>&1
SUFFIX=_dl_conf5 CONFIRM_S=5 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_conf5.log 2>&1
SUFFIX=_dl_conf15 CONFIRM_S=15 $PY experiments/declared_protocol.py --no-dejavu > results/declared_protocol_dl_conf15.log 2>&1
PREFIX=_dl $PY experiments/protocol_sensitivity.py
echo done
