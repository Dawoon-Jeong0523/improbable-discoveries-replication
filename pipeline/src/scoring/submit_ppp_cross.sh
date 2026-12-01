#!/bin/bash
# Cross-domain PPPL of the pair documents (score_ppp_cross.py), one array task per (side, model year). Run from the
# pipeline folder (the one that holds src/).
#
#   src/scoring/submit_ppp_cross.sh docs [force]       # the document lists with their checkpoints (CPU)
#   src/scoring/submit_ppp_cross.sh plan               # units done / left; submits nothing
#   src/scoring/submit_ppp_cross.sh selftest           # the kernel reproduces stored own-domain scores (runs here)
#   src/scoring/submit_ppp_cross.sh submit [throttle]  # every unfinished unit, costliest first, `throttle` (default 4) at a time
#
#   NB_LOG_DIR (default src/scoring/logs), NB_PARTITION, NB_ACCOUNT
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}

case "${1:-}" in
  docs)     "$PY" src/scoring/score_ppp_cross.py --build-docs ${2:+--force} ;;
  plan)     "$PY" src/scoring/score_ppp_cross.py --plan ;;
  selftest) "$PY" src/scoring/score_ppp_cross.py --selftest ;;
  submit)
    thr="${2:-4}"
    list=$("$PY" src/scoring/score_ppp_cross.py --task-list | tail -1)
    if [ -z "$list" ]; then echo "nothing to do"; exit 0; fi
    n=$(tr ':' '\n' <<< "$list" | wc -l)
    jid=$(sbatch --parsable -p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}" \
          --array="0-$((n - 1))%$thr" -J ppp_cross -o "$LOG_DIR/%x-%A_%a.out" -e "$LOG_DIR/%x-%A_%a.err" \
          --export=ALL,NB_TASK_LIST="$list" src/scoring/ppp_cross.sbatch)
    echo "array $jid: $n units, $thr at a time (costliest first)" ;;
  *) echo "usage: $0 docs [force] | plan | selftest | submit [throttle]"; exit 2 ;;
esac
