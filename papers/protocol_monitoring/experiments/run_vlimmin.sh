#!/bin/sh
# 2026-11-15 (#4 follow-up): F9 masking fix, a vlim event needs 2 consecutive fast samples at the limit (VLIM_MIN=2).
# Outputs carry the suffix _v2; the default results are not touched.
cd "$(dirname "$0")/.."
export F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 VLIM_MIN=2 OMP_NUM_THREADS=1
.venv/bin/python experiments/categories.py --workers 4 > experiments/out/vlimmin_categories.log 2>&1 || exit 1
.venv/bin/python experiments/rf_aged_faults.py --workers 4 > experiments/out/vlimmin_aged.log 2>&1 || exit 1
echo "$(date +%H:%M) | #4-fix | run_vlimmin.sh | done | results/CATEGORIES_dl_pl_v2.md, results/AGED_FAULTS_v2.md" >> results/REDTEAM_FRESH_RUNLOG.md
