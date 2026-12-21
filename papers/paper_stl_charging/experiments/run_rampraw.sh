#!/bin/sh
# 2026-11-16: rerun of every STL experiment under stl_monitor.py v6 (RAMP_RAW=1 default: the ramp exemption R on raw
# samples). Order of run_chain_v4.sh plus later additions (comp_trig companion flags, S2b recomputed from the stored
# traces, S6, r2/r3 analyses, Attia int/qc, violation mechanisms, adjudication re-score, RTAMT checks).
# Old outputs: results/before_rampraw/ (the S6 per-configuration caches are moved there, not copied: run_s6.sh skips
# configurations whose output exists). Log: results/R1_RUNLOG.md (prefix rampraw:).
# usage (from papers/paper_stl_charging): ../../tools/heavy_gate.sh run rampraw -- sh experiments/run_rampraw.sh
cd "$(dirname "$0")/.."
P=../paper_iet_cps_fastcharge/.venv/bin/python
RT=../paper_iet_cps_fastcharge/.venv-rtamt/bin/python
unset COMP_CACHE
export RAMP_RAW=1 VLIM_MIN=2 LIMIT_TRIG=1 DV_TRIG=0.005 CAUSAL_DELAY=1 END_FIX=1 PAUSE_TRIG=1 OMP_NUM_THREADS=1 WORKERS=4
log() { echo "$(date +%H:%M) | rampraw:$1 | $2" >> results/R1_RUNLOG.md; }
step() { name=$1; shift; log "$name" start; "$@" > experiments/rampraw_$name.log 2>&1 && log "$name" done || { log "$name" FAILED; exit 1; }; }
# FROM=<step> resumes at that step (the backup is skipped once results/before_rampraw exists)
skip=${FROM:+1}
step() { name=$1; shift; [ "$name" = "$FROM" ] && skip=; [ -n "$skip" ] && return 0; log "$name" start; "$@" > experiments/rampraw_$name.log 2>&1 && log "$name" done || { log "$name" FAILED; exit 1; }; }
if [ ! -d results/before_rampraw ]; then
  mkdir -p results/before_rampraw
  for f in results/*; do [ -f "$f" ] && cp -p "$f" results/before_rampraw/; done
  mv results/s6 results/before_rampraw/s6 && mkdir results/s6
  log backup "results/* -> results/before_rampraw/ (s6 moved)"
fi
step s0 $P experiments/s0_dev_constants.py
step s1 $P experiments/s1_whole_life.py --workers 4
step s1sum $P experiments/s1_summary.py
step s2a env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2a_recorded_faults.py
step s2a_f9 env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2a_f9_hidden.py
step s0b $P experiments/s0b_level_436.py
step s2b env F2B_EXACT=1 DEADLINE_FIX=1 POSTLIMIT=1 $P experiments/s2b_restl.py
step s3 env F2B_EXACT=1 $P experiments/s3_band.py
step s3f $P experiments/s3_by_factor.py
step s4 $P experiments/s4_predict.py
step s5 $P experiments/s5_calibrate.py
step s5split $P experiments/s5_split.py
step s4b $P experiments/s4b_model_clause.py
step s6 sh experiments/run_s6.sh
step s6sum $P experiments/s6_summary.py
step r2an $P experiments/r2_analyses.py
step r3an $P experiments/r3_analyses.py
step attia_int env Q_SRC=int $P experiments/attia_stl.py
step attia_int_f env Q_SRC=int $P experiments/attia_stl.py --faults
step attia_qc env Q_SRC=qc $P experiments/attia_stl.py
step attia_qc_f env Q_SRC=qc $P experiments/attia_stl.py --faults
step viol_mech $P experiments/viol_mech.py
step adjud $P experiments/adjudication_stl_rampraw.py
step rtamt_v3 $RT experiments/check_rtamt_v3.py results/check_rtamt_v6_out.csv
step rtamt_nstep $RT experiments/check_rtamt_nstep.py experiments/check_rtamt_nstep_out.csv
log chain CHAIN_DONE
