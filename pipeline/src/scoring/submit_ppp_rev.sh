#!/bin/bash
# Re-score the pair papers whose abstract was revised (score_ppp_rev.py). Run from the pipeline folder (the one that holds src/).
#
#   src/scoring/submit_ppp_rev.sh docs                 # the document list (CPU)
#   src/scoring/submit_ppp_rev.sh plan [model]
#   src/scoring/submit_ppp_rev.sh paper OA_BERT [throttle]
#   src/scoring/submit_ppp_rev.sh compare [model]      # revised vs original PPPL, per change kind
#
#   NB_GPU_CONSTRAINT (default H200; empty for any GPU), NB_DEPENDENCY, NB_LOG_DIR, NB_PARTITION, NB_ACCOUNT
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}
CONSTRAINT="${NB_GPU_CONSTRAINT-H200}"
case "${1:-}" in
  docs) exec "$PY" src/scoring/score_ppp_rev.py --build-docs ;;
  plan) exec "$PY" src/scoring/score_ppp_rev.py --plan ${2:+--model "$2"} ;;
  compare) exec "$PY" src/scoring/score_ppp_rev.py --compare ${2:+--model "$2"} ;;
  paper)
    model="${2:?model}"; thr="${3:-4}"
    list=$("$PY" src/scoring/score_ppp_rev.py --todo-years --model "$model")
    [ -n "$list" ] || { echo "$model: nothing to do"; exit 0; }
    n=$(tr ':' '\n' <<< "$list" | wc -l)
    echo "$model: $n cohorts (largest first) $list"
    sbatch -p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}" ${CONSTRAINT:+--constraint="$CONSTRAINT"} \
           ${NB_DEPENDENCY:+--dependency="$NB_DEPENDENCY"} --array="0-$((n - 1))%$thr" -t 12:00:00 -J "ppp_rev_${model}" \
           -o "$LOG_DIR/%x-%A_%a.out" -e "$LOG_DIR/%x-%A_%a.err" \
           --export=ALL,NB_SCRIPT=score_ppp_rev.py,NB_MODEL="$model",NB_YEAR_LIST="$list" src/scoring/ppp.sbatch ;;
  *) echo "usage: $0 docs | plan [model] | paper <model> [throttle] | compare [model]"; exit 2 ;;
esac
