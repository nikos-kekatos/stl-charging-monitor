#!/bin/zsh
# E1 variants A-D (deep review 2026-10-25: band includes the samples at the voltage limit; limit events labelled
# by declared step). A = default tag "", B, C, D as in the paper. usage: zsh experiments/run_e1_variants.sh
cd "$(dirname "$0")/.."
run() {
  TAG=$1 WIDEN=$2 UQ=$3 .venv/bin/python experiments/ecm_band.py > /dev/null || return 1
  I_TOL=$4 julia --project=experiments/julia experiments/julia/e1_reach.jl data/processed/ecm/specs$1.json data/processed/ecm/e1_reach$1.json > /dev/null 2>&1 || return 1
  TAG=$1 .venv/bin/python experiments/ecm_eval.py | grep -E "coverage by|width median|unavoidable but|excluded but observed"
  echo "== variant ${1:-A}"
}
run "" 0.05 0.01 0.005
run _B 0.0 0.01 0.005
run _C 0.0 0.025 0.002
run _D 0.0 0.05 0.002
