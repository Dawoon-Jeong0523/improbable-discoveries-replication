#!/bin/bash
#SBATCH --job-name=patcorpus_score
#SBATCH -N 1
#SBATCH --constraint=H200             # the GPU type of the production runs (site-specific)
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G                     # streamed end to end; parts flush every 2,000 documents
#SBATCH -t 48:00:00                   # one cohort per task
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# PPPL of every utility patent of the training corpus. ONE ARRAY TASK = ONE COHORT. Submit with submit_patent_corpus.sh.
#
#   NB_YEAR_LIST     colon-separated cohort years (set by the submit script; commas would be split by --export)
#   NB_PATENT_MODEL  Pat_BERT_filing (the manuscript's chain) | Pat_BERT
#   NB_PATENT_CLOCK  filing (default) | grant (robustness, Pat_BERT only)
#   NB_MODEL_LAG     1 (default): cohort t scored by checkpoint t-1;  NB_TF32  1 (default) | 0
: "${NB_YEAR_LIST:?NB_YEAR_LIST must be set}"
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
export NB_PATENT_CLOCK=${NB_PATENT_CLOCK:-filing}
export NB_MODEL_LAG=${NB_MODEL_LAG:-1}
IFS=':' read -r -a YEARS <<< "$NB_YEAR_LIST"
TASK="${SLURM_ARRAY_TASK_ID:-0}"
(( TASK < ${#YEARS[@]} )) || { echo "[ERROR] task $TASK but NB_YEAR_LIST has ${#YEARS[@]} entries"; exit 2; }
YEAR="${YEARS[$TASK]}"
echo "cohort     : $YEAR ($NB_PATENT_CLOCK year)   model ${NB_PATENT_MODEL:-Pat_BERT_filing}   lag $NB_MODEL_LAG"
srun "$PY" src/scoring/score_patent_corpus.py --model "${NB_PATENT_MODEL:-Pat_BERT_filing}" --year "$YEAR"
echo "==================== DONE $(date) ===================="
