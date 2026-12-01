#!/bin/bash
#SBATCH --job-name=ppp_cross
#SBATCH -N 1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G                     # list columns flush every 2,000 documents
#SBATCH -t 16:00:00                   # resubmit to continue: a restart costs at most 2,000 documents
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# Cross-domain PPPL of the pair documents (score_ppp_cross.py). ONE ARRAY TASK = ONE (side, model year) unit: one
# checkpoint of the other domain's chain. Submit with submit_ppp_cross.sh.
#   NB_TASK_LIST   colon-separated "side.modelyear" entries
: "${NB_TASK_LIST:?NB_TASK_LIST must be set}"
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
IFS=':' read -r -a TASKS <<< "$NB_TASK_LIST"
TASK="${SLURM_ARRAY_TASK_ID:-0}"
(( TASK < ${#TASKS[@]} )) || { echo "[ERROR] task $TASK but NB_TASK_LIST has ${#TASKS[@]} entries"; exit 2; }
SIDE="${TASKS[$TASK]%.*}"
MY="${TASKS[$TASK]#*.}"
echo "unit       : $SIDE documents, checkpoint $MY of the other domain's chain"
srun "$PY" src/scoring/score_ppp_cross.py --side "$SIDE" --model-year "$MY" ${NB_LIMIT:+--limit "$NB_LIMIT"}
echo "==================== DONE $(date) ===================="
