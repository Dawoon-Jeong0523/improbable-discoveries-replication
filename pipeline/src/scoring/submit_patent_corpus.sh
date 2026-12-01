#!/bin/bash
# Score every utility patent of the training corpus, one cohort per array task. Run from the pipeline folder (the one that holds src/).
#
#   src/scoring/submit_patent_corpus.sh plan                   # done / to do, submits nothing
#   src/scoring/submit_patent_corpus.sh submit                 # every cohort 1977-2025
#   src/scoring/submit_patent_corpus.sh submit 1990 1999       # a year range
#
#   NB_PATENT_MODEL=Pat_BERT_filing (default) | Pat_BERT       NB_PATENT_CLOCK=filing (default) | grant
#   NB_THROTTLE=4 (concurrent tasks, the per-user GPU cap)      NB_DEPENDENCY=afterany:<jobid>
#   NB_LOG_DIR (default src/scoring/logs), NB_PARTITION, NB_ACCOUNT
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}
CLOCK="${NB_PATENT_CLOCK:-filing}"
MODEL="${NB_PATENT_MODEL:-Pat_BERT_filing}"
LAG="${NB_MODEL_LAG:-1}"
THROTTLE="${NB_THROTTLE:-4}"
[ "$MODEL" = "Pat_BERT_filing" ] && [ "$CLOCK" != "filing" ] && { echo "[ERROR] Pat_BERT_filing scores filing cohorts only"; exit 2; }
export NB_PATENT_CLOCK="$CLOCK" NB_MODEL_LAG="$LAG"

ACTION="${1:-plan}"; LO="${2:-}"; HI="${3:-}"
if [ "$ACTION" = "plan" ]; then exec "$PY" src/scoring/score_patent_corpus.py --plan --model "$MODEL"; fi
[ "$ACTION" = "submit" ] || { echo "usage: $0 {plan|submit} [start_year] [end_year]"; exit 2; }

CORPUS=$("$PY" -c "import sys; sys.path.insert(0, 'src'); from scitech.config import external; print(external('training_corpora.patent_${CLOCK}_year'))")
FIRST=$((1976 + LAG))
YEARS=()
for f in "$CORPUS"/patents_*.parquet; do
  y=$(basename "$f"); y=${y:8:4}
  (( y < FIRST )) && continue
  [ -n "$LO" ] && (( y < LO )) && continue
  [ -n "$HI" ] && (( y > HI )) && continue
  YEARS+=("$y")
done
[ ${#YEARS[@]} -gt 0 ] || { echo "[ERROR] no cohort years selected"; exit 2; }
LIST=$(IFS=:; echo "${YEARS[*]}")
DEP=(); [ -n "${NB_DEPENDENCY:-}" ] && DEP=(--dependency="$NB_DEPENDENCY")
echo "cohorts ${YEARS[0]}..${YEARS[-1]} (${#YEARS[@]} tasks, throttle %$THROTTLE), $MODEL on the $CLOCK clock, lag $LAG"
sbatch -p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}" ${DEP[@]+"${DEP[@]}"} \
       --array="0-$(( ${#YEARS[@]} - 1 ))%${THROTTLE}" -J "patcorpus_${MODEL}" \
       -o "$LOG_DIR/%x-%A_%a.out" -e "$LOG_DIR/%x-%A_%a.err" \
       --export=ALL,NB_YEAR_LIST="$LIST",NB_PATENT_MODEL="$MODEL" src/scoring/patent_corpus.sbatch
