#!/bin/sh
# Stand-in for the job gate used on the authors' machine. The original limited the number of concurrent heavy jobs
# (at most 4 at a time, at most 4 workers each) and changed nothing else. This version runs the command directly.
#
#   tools/heavy_gate.sh run LABEL -- CMD ...   run CMD (LABEL is printed and otherwise ignored)
#   tools/heavy_gate.sh status | wait         no-ops
case "$1" in
  run)
    label=$2; shift 2
    [ "$1" = "--" ] && shift
    echo "[heavy_gate] $label: $*" >&2
    exec "$@" ;;
  status|wait) exit 0 ;;
  *) echo "usage: $0 run LABEL -- CMD ..." >&2; exit 2 ;;
esac
