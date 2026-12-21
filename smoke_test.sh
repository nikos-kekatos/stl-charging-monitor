#!/bin/bash
# Smoke test on real data (seconds; 4 s on the authors' machine). Needs the three Severson et al. batches pre-processed into
# papers/paper_iet_cps_fastcharge/data/processed (README, "Data" and "Pre-processing"); reads 12 cells.
#   1. causality self-test of the abstraction (2017-05-12 cell 20; expected "PASS");
#   2. causality self-test of the protocol monitor (one cell per batch; expected "180 prefixes, PASS");
#   3. measured level of the 4.8C(80%)-4.8C cells        -> results/LEVEL_48C.md, level_48c.json   (IET paper)
#   4. measured level of the four excluded 4.36C cells   -> results/S0B_LEVEL_436.md               (STL paper)
#   5. the aged charge of Figure 1 of the STL paper       -> results/FIG_TRACE.md, figures/trace_aged.pdf
# Steps 3-5 overwrite shipped files; the script then prints `git diff --stat` for them. No output from it means the
# rerun reproduced the shipped numbers exactly (the PDF may differ in metadata only; it is listed separately).
ROOT=$(cd "$(dirname "$0")" && pwd)
IET=$ROOT/papers/paper_iet_cps_fastcharge
STL=$ROOT/papers/paper_stl_charging
PY=$IET/.venv/bin/python
fail=0
need() { [ -f "$IET/data/processed/$1" ] || { echo "missing data/processed/$1: run the pre-processing first"; exit 2; }; }
need cohort124.csv; need severson_features.csv; need 2017-05-12/cell020.npz; need 2017-06-30/cell023.npz; need 2018-04-12/cell007.npz
need 2017-05-12/cell015.npz; need 2018-04-12/cell045.npz

cd "$IET" || exit 1
t0=$(date +%s)
"$PY" experiments/abstraction_causal.py --selftest 2>&1 | tail -1 | tee /dev/stderr | grep -q PASS || fail=1
DEADLINE_FIX=1 F2B_EXACT=1 POSTLIMIT=1 "$PY" experiments/selftest_protocol.py 2>&1 | tail -1 | tee /dev/stderr | grep -q PASS || fail=1
"$PY" experiments/level_48c.py > /dev/null || fail=1
cd "$STL" || exit 1
"$PY" experiments/s0b_level_436.py > /dev/null || fail=1
"$PY" experiments/fig_trace.py > /dev/null || fail=1
echo "elapsed: $(( $(date +%s) - t0 )) s"
cd "$ROOT"
echo "--- differences against the shipped results (empty = identical):"
git diff --stat -- papers/paper_iet_cps_fastcharge/results/LEVEL_48C.md papers/paper_iet_cps_fastcharge/results/level_48c.json \
  papers/paper_stl_charging/results/S0B_LEVEL_436.md papers/paper_stl_charging/results/FIG_TRACE.md
echo "--- figure (binary; a change here alone is expected from PDF metadata):"
git diff --stat -- papers/paper_stl_charging/figures/trace_aged.pdf
[ $fail = 0 ] && echo "smoke test: scripts ran" || { echo "smoke test: a step FAILED"; exit 1; }
