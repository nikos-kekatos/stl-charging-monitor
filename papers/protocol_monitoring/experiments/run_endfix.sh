#!/bin/zsh
# 2026-11-15 (#8b follow-up): reachability variant D with END_FIX=1 (straddling sets tested for "possible" on their
# part before q1 - 0.5 %). New tag _Dfix; the _D files are not touched.
cd "$(dirname "$0")/.."
E=data/processed/ecm
cp $E/specs_D.json $E/specs_Dfix.json
cp $E/online_problems_D.json $E/online_problems_Dfix.json
END_FIX=1 I_TOL=0.002 julia --project=experiments/julia experiments/julia/e1_reach.jl $E/specs_Dfix.json $E/e1_reach_Dfix.json > experiments/out/endfix_offline.log 2>&1 || exit 1
TAG=_Dfix .venv/bin/python experiments/ecm_eval.py > experiments/out/endfix_eval.log 2>&1 || exit 1
END_FIX=1 TAG=_Dfix I_TOL=0.002 julia --project=experiments/julia experiments/julia/e1_online.jl > experiments/out/endfix_online.log 2>&1 || exit 1
TAG=_Dfix .venv/bin/python experiments/e1_online_eval.py > experiments/out/endfix_online_eval.log 2>&1 || exit 1
echo "$(date +%H:%M) | #8b-fix | run_endfix.sh | done | results/E1_REACH_Dfix.md, results/E1_ONLINE_Dfix.md" >> results/REDTEAM_FRESH_RUNLOG.md
