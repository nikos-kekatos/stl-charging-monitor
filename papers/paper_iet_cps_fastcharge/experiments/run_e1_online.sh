#!/bin/zsh
# Online E1 and point-simulation baseline for variants C and D (deep review 2026-10-25).
# usage: zsh experiments/run_e1_online.sh
cd "$(dirname "$0")/.."
for v in "_C 0.002" "_D 0.002"; do
  set -- ${=v}
  TAG=$1 .venv/bin/python experiments/e1_online_prep.py | tail -1 || exit 1
  TAG=$1 I_TOL=$2 julia --project=experiments/julia experiments/julia/e1_online.jl 2>&1 | tail -1 || exit 1
  TAG=$1 .venv/bin/python experiments/e1_online_eval.py || exit 1
  TAG=$1 .venv/bin/python experiments/e1_point.py > /dev/null || exit 1
  echo "== $1"
done
