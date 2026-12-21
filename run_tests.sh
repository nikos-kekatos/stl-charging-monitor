#!/bin/bash
# Tests that need no battery data (about a minute). Run from anywhere: bash run_tests.sh
#   1. every Python file compiles (main environment);
#   2. the RTAMT environment imports rtamt;
#   3. the STL monitor and the fault scripts import, and resolve the comparator code in papers/protocol_monitoring;
#   4. the comparator automaton on synthetic four-step charges (attia_monitor.py --make-synthetic): the outputs are
#      compared with the shipped results/ATTIA_*_synthetic*.md of the comparator folder (line 3, the data path, is ignored);
#   5. optional: the DejaVu test specifications in experiments/tests (needs vendor/dejavu.jar, java, scala-cli);
#   6. optional: the Julia reachability smoke run (needs julia and the instantiated experiments/julia project).
ROOT=$(cd "$(dirname "$0")" && pwd)
COMP=$ROOT/papers/protocol_monitoring
STL=$ROOT/papers/stl_charging
PY=$COMP/.venv/bin/python
RT=$COMP/.venv-rtamt/bin/python
TMP=$(mktemp -d "${TMPDIR:-/tmp}/stlcm_tests.XXXXXX")
fail=0
ok() { echo "PASS  $1"; }
ko() { echo "FAIL  $1"; fail=1; }
skip() { echo "SKIP  $1"; }

# 1
if find "$ROOT/papers" -name '*.py' -print0 | xargs -0 "$PY" -m py_compile 2>"$TMP/compile.err"; then ok "py_compile of every .py file"
else ko "py_compile (see $TMP/compile.err)"; fi
find "$ROOT/papers" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null

# 2
if [ -x "$RT" ] && "$RT" -c "import rtamt, numpy; print('rtamt', rtamt.__version__ if hasattr(rtamt, '__version__') else '?')" > "$TMP/rtamt.out" 2>&1; then ok "RTAMT environment imports rtamt"
else ko "RTAMT environment (see $TMP/rtamt.out)"; fi

# 3
cd "$STL" || exit 1
if PYTHONDONTWRITEBYTECODE=1 "$PY" -c "
import os, sys; sys.path.insert(0, 'experiments')
import stl_monitor as M
assert os.path.isfile(os.path.join(M.COMP, 'experiments', 'declared_protocol.py')), M.COMP
assert M._observable()(4.0, 3.0)
import s2a_recorded_faults, s2b_sim_faults, s3_band
" > "$TMP/stl_import.out" 2>&1; then ok "STL monitor and fault scripts import the comparator code"
else ko "STL monitor imports (see $TMP/stl_import.out)"; fi

# 4
cd "$COMP" || exit 1
mkdir -p experiments/out "$TMP/ref"
cp results/ATTIA_*_synthetic*.md results/attia_*_synthetic*.json "$TMP/ref/"     # shipped versions, restored below
"$PY" experiments/attia_monitor.py --make-synthetic "$TMP/attia_synth" --cycles 320 > "$TMP/synth.out" 2>&1 || ko "make synthetic"
for q in int qc; do
  if [ $q = qc ]; then sfx=_qc; else sfx=; fi
  if env Q_SRC=$q ATTIA_DIR="$TMP/attia_synth" ATTIA_TAG=_synthetic "$PY" experiments/attia_monitor.py --workers 2 > "$TMP/synth_$q.out" 2>&1; then
    for k in CATEGORIES FAULTS; do
      f=ATTIA_${k}_synthetic$sfx.md
      if diff <(sed 3d "$TMP/ref/$f") <(sed 3d "results/$f") > "$TMP/$f.diff" 2>&1; then ok "synthetic $k (Q_SRC=$q) matches results/$f"
      else ko "synthetic $k (Q_SRC=$q) differs from results/$f (diff in $TMP/$f.diff)"; fi
    done
  else ko "attia_monitor.py on synthetic data, Q_SRC=$q (see $TMP/synth_$q.out)"; fi
done
cp "$TMP"/ref/* results/                                     # restore the shipped files
rm -rf experiments/out/attia_categories_synthetic experiments/out/attia_categories_synthetic_qc

# 5
if [ -f vendor/dejavu.jar ] && command -v java >/dev/null && command -v scala-cli >/dev/null; then
  if "$PY" experiments/run_dejavu.py experiments/tests/toy_cv.qtl experiments/tests/toy_cv.timed.csv --work "$TMP/dj" > "$TMP/dejavu.out" 2>&1; then
    ok "DejaVu runs on experiments/tests/toy_cv (output in $TMP/dejavu.out)"
  else ko "DejaVu (see $TMP/dejavu.out)"; fi
else skip "DejaVu (vendor/dejavu.jar, java or scala-cli missing; see papers/protocol_monitoring/vendor/README.md)"; fi

# 6
if command -v julia >/dev/null && [ -n "$WITH_JULIA" ]; then
  if julia --project=experiments/julia experiments/julia/smoke.jl > "$TMP/julia.out" 2>&1; then ok "Julia reachability smoke run ($(tail -1 "$TMP/julia.out" | cut -c1-80))"
  else ko "Julia smoke run (see $TMP/julia.out)"; fi
else skip "Julia smoke run (set WITH_JULIA=1; the first run precompiles packages and takes several minutes)"; fi

find "$ROOT/papers" -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null
echo "logs: $TMP"
exit $fail
