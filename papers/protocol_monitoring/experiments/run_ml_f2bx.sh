#!/bin/sh
# External review 7, point 5c: learned detectors with the exact late switch (2026-11-14).
cd "$(dirname "$0")/.."
export F2B_EXACT=1
.venv/bin/python experiments/phys/v4_ml_validation.py > experiments/out/ml_validation_f2bx.log 2>&1
.venv/bin/python experiments/phys/e2b_ml_heldout.py > experiments/out/e2b_f2bx.log 2>&1
mv results/E2B_ML_HELDOUT.md results/E2B_ML_HELDOUT_f2bx.md; mv results/e2b_ml_heldout.json results/e2b_ml_heldout_f2bx.json
cp -p results/before_v4/E2B_ML_HELDOUT.md results/E2B_ML_HELDOUT.md; cp -p results/before_v4/e2b_ml_heldout.json results/e2b_ml_heldout.json
echo done
