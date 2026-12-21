#!/bin/sh
# steelman r1 MAJOR 5: S1 and S2a of Attia and HUST under the calibration rule's V_S (results/S0C_CALRULE.md;
# T_R = 6 s on both, unchanged). Sensitivity analysis only; the frozen results are untouched.
set -e
cd "$(dirname "$0")/.."
PY=../paper_iet_cps_fastcharge/.venv/bin/python
G=../../tools/heavy_gate.sh
mkdir -p results/calrule
VL_S=3.5996 ATTIA_RESULTS=results/calrule WORKERS=4 $G run calrule_attia_s1 -- $PY experiments/attia_stl.py
VL_S=3.5996 ATTIA_RESULTS=results/calrule WORKERS=4 $G run calrule_attia_s2a -- $PY experiments/attia_stl.py --faults
VL_S=3.5976 HUST_SFX=_calrule WORKERS=4 $G run calrule_hust_s1 -- $PY experiments/hust_stl.py
VL_S=3.5976 HUST_SFX=_calrule WORKERS=4 $G run calrule_hust_s2a -- $PY experiments/hust_stl.py --faults
echo CALRULE_DONE
