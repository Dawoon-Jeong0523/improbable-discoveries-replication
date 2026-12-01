#!/bin/bash
# Submit annual chains (100% training, no validation split), one GPU job per chain. Run from the pipeline folder (the one that holds src/).
#
#   src/training/submit_training.sh plan all                    # resolved plan per chain, submits nothing
#   src/training/submit_training.sh patent_bert_filing          # one chain
#   src/training/submit_training.sh all                         # all six chains
#   NB_RESUME_YEAR=auto src/training/submit_training.sh paper_bert       # continue after a walltime cut
#   NB_DEPENDENCY=afterok:12345 src/training/submit_training.sh patent_bert_filing   # wait for a corpus build
#   NB_TIME=72:00:00 NB_RESUME_YEAR=auto src/training/submit_training.sh paper_bert
#
# Resources per chain (one GPU, 8 CPUs), set below: the paper chains (about 98 million abstracts) ask for 250 GB of host
# memory and 48 h, and continue over several submissions with NB_RESUME_YEAR=auto; the patent chains ask for 96 GB and
# 24 h (48 h from BERT for Patents). The GPU constraint is that of the cluster the chains were trained on. The hours and
# the GPU of each production run are in records/chains.csv.
# NB_LOG_DIR (default src/training/logs), NB_PARTITION, NB_ACCOUNT override the site defaults.
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/training/logs}"
mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}

MODELS="paper_bert paper_scibert patent_bert patent_patbert patent_bert_filing patent_patbert_filing"
usage() { echo "usage: $0 [plan] <${MODELS// /|}|all>"; exit 2; }
[ $# -ge 1 ] || usage

if [ "$1" = "plan" ]; then
  shift; [ $# -eq 1 ] || usage
  targets="$1"; [ "$1" = "all" ] && targets="$MODELS"
  for m in $targets; do
    echo; echo "=============================================================="
    "$PY" src/training/train_chain.py "$m" --plan || true
  done
  exit 0
fi

targets="$1"; [ "$1" = "all" ] && targets="$MODELS"
for m in $targets; do
  case " $MODELS " in *" $m "*) ;; *) usage ;; esac
done

for MODEL in $targets; do
  case "$MODEL" in
    paper_bert|paper_scibert)              MEM=250G; TIME=48:00:00; EXTRA=(--constraint=H200) ;;
    patent_patbert|patent_patbert_filing)  MEM=96G;  TIME=48:00:00; EXTRA=() ;;   # BERT-large, about 3x the steps time
    patent_bert|patent_bert_filing)        MEM=96G;  TIME=24:00:00; EXTRA=() ;;
  esac
  [ -n "${NB_TIME:-}" ] && TIME="$NB_TIME"
  DEP=()
  [ -n "${NB_DEPENDENCY:-}" ] && DEP=(--dependency="$NB_DEPENDENCY")
  SITE=(-p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --account="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}")

  EXPORTS="ALL,NB_MODEL=$MODEL"
  for v in NB_START_YEAR NB_END_YEAR NB_RESUME_YEAR NB_OVERWRITE NB_KEEP_CHECKPOINTS NB_OUT_ROOT; do
    val="${!v:-}"
    [ -n "$val" ] && EXPORTS="$EXPORTS,$v=$val"
  done
  echo "submitting $MODEL: --mem=$MEM -t $TIME ${EXTRA[*]:-}"
  sbatch "${SITE[@]}" ${DEP[@]+"${DEP[@]}"} ${EXTRA[@]+"${EXTRA[@]}"} -J "train_$MODEL" --mem="$MEM" -t "$TIME" \
         -o "$LOG_DIR/%x-%j.out" -e "$LOG_DIR/%x-%j.err" --export="$EXPORTS" src/training/train_chain.sbatch
done
