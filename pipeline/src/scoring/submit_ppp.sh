#!/bin/bash
# PPPL of the paper and patent abstracts of the pair table, one parquet per cohort. Run from the pipeline folder (the one that holds src/).
#
#   src/scoring/submit_ppp.sh plan [side]              # done / to do, submits nothing
#   src/scoring/submit_ppp.sh paper OA_BERT [throttle]
#   src/scoring/submit_ppp.sh patent Pat_BERT_filing [throttle]
#   src/scoring/submit_ppp.sh all [throttle]           # every chain, patents first, each chain held until the previous ends
#
#   NB_PATENT_CLOCK=filing (default) | grant           NB_DEPENDENCY=afterok:<jobid>
#   NB_YEAR_MIN / NB_YEAR_MAX   cap the cohorts submitted (the manuscript's pair cohorts end in 2020)
#   NB_LOG_DIR (default src/scoring/logs), NB_PARTITION, NB_ACCOUNT
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}
PATENT_MODELS="Pat_BERT_filing Pat_PatBERT_filing Pat_BERT Pat_PatBERT"
PAPER_MODELS="OA_BERT OA_SciBERT"

submit_one() {   # side model throttle [dependency] -> echoes the job id
  local side="$1" model="$2" thr="$3" dep="${4:-}" list n jid
  list=$("$PY" src/scoring/score_ppp.py --todo-years --side "$side" --model "$model" \
         ${NB_YEAR_MIN:+--year-min "$NB_YEAR_MIN"} ${NB_YEAR_MAX:+--year-max "$NB_YEAR_MAX"})
  if [ -z "$list" ]; then echo "  $side/$model: nothing to do" >&2; return 1; fi
  n=$(tr ':' '\n' <<< "$list" | wc -l)
  echo "  $side/$model: $n cohorts (largest first) $list" >&2
  jid=$(sbatch --parsable -p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}" \
        ${dep:+--dependency="$dep"} --array="0-$((n - 1))%$thr" -J "ppp_${side}_${model}" \
        -o "$LOG_DIR/%x-%A_%a.out" -e "$LOG_DIR/%x-%A_%a.err" \
        --export=ALL,NB_SIDE="$side",NB_MODEL="$model",NB_YEAR_LIST="$list" src/scoring/ppp.sbatch)
  echo "    -> job $jid${dep:+  (after $dep)}" >&2
  echo "$jid"
}

case "${1:-}" in
  plan) exec "$PY" src/scoring/score_ppp.py --plan ${2:+--side "$2"} ;;
  patent|paper)
    submit_one "$1" "${2:?model}" "${3:-4}" "${NB_DEPENDENCY:-}" >/dev/null ;;
  all)
    prev="${NB_DEPENDENCY:-}"
    for m in $PATENT_MODELS; do jid=$(submit_one patent "$m" "${2:-4}" "$prev") || continue; prev="afterany:$jid"; done
    for m in $PAPER_MODELS; do jid=$(submit_one paper "$m" "${2:-4}" "$prev") || continue; prev="afterany:$jid"; done ;;
  *) echo "usage: $0 plan [side] | patent <model> [throttle] | paper <model> [throttle] | all [throttle]"; exit 2 ;;
esac
