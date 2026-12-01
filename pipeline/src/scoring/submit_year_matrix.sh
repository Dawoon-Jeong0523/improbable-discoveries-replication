#!/bin/bash
# The contamination year matrix: one GPU job per chain, then a consolidation job (afterany). Run from the pipeline folder (the one that holds src/).
#
#   src/scoring/submit_year_matrix.sh plan
#   src/scoring/submit_year_matrix.sh submit                       # all six chains
#   NB_MODELS=OA_BERT,Pat_BERT_filing src/scoring/submit_year_matrix.sh submit
#
#   NB_DEPENDENCY, NB_LOG_DIR (default src/scoring/logs), NB_PARTITION, NB_CPU_PARTITION, NB_ACCOUNT
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}
case "${1:-}" in
  plan) exec "$PY" src/scoring/score_year_matrix.py --plan ;;
  submit) ;;
  *) echo "usage: $0 plan | submit"; exit 2 ;;
esac
SITE=(-p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}")
CHAINS="${NB_MODELS:-OA_BERT,OA_SciBERT,Pat_BERT,Pat_PatBERT,Pat_BERT_filing,Pat_PatBERT_filing}"
IDS=()
for c in ${CHAINS//,/ }; do
  jid=$(sbatch --parsable "${SITE[@]}" ${NB_DEPENDENCY:+--dependency="$NB_DEPENDENCY"} -J "year_matrix_$c" \
        -o "$LOG_DIR/%x-%j.out" -e "$LOG_DIR/%x-%j.err" --export=ALL,NB_CHAIN="$c" src/scoring/year_matrix.sbatch)
  echo "  $c -> job $jid"; IDS+=("$jid")
done
AFTER="afterany:$(IFS=:; echo "${IDS[*]}")"
cid=$(sbatch --parsable -p "${NB_CPU_PARTITION:?set NB_CPU_PARTITION to a CPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}" --gres=none -c 4 \
      --dependency="$AFTER" -J year_matrix_consolidate \
      -o "$LOG_DIR/%x-%j.out" -e "$LOG_DIR/%x-%j.err" --export=ALL,NB_CHAIN= src/scoring/year_matrix.sbatch)
echo "  consolidate ($AFTER) -> job $cid"
