#!/bin/bash
#SBATCH --job-name=ppp_score
#SBATCH -N 1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G                     # streamed end to end; parts flush every 2,000 documents
#SBATCH -t 48:00:00                   # resubmit to continue: a restart costs at most 2,000 documents
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# PPPL of the pair documents. ONE ARRAY TASK = ONE COHORT of one side under one chain (score_ppp.py, or
# score_ppp_rev.py with NB_SCRIPT=score_ppp_rev.py). Submit with submit_ppp.sh / submit_ppp_rev.sh.
#   NB_SIDE (paper | patent), NB_MODEL, NB_YEAR_LIST (colon-separated), NB_PATENT_CLOCK (filing | grant)
: "${NB_MODEL:?NB_MODEL must be set}"
: "${NB_YEAR_LIST:?NB_YEAR_LIST must be set}"
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
IFS=':' read -r -a YEARS <<< "$NB_YEAR_LIST"
TASK="${SLURM_ARRAY_TASK_ID:-0}"
(( TASK < ${#YEARS[@]} )) || { echo "[ERROR] task $TASK but NB_YEAR_LIST has ${#YEARS[@]} entries"; exit 2; }
YEAR="${YEARS[$TASK]}"
SCRIPT="${NB_SCRIPT:-score_ppp.py}"
echo "side/model : ${NB_SIDE:-paper} / $NB_MODEL   cohort $YEAR   clock ${NB_PATENT_CLOCK:-filing}   ($SCRIPT)"
if [ "$SCRIPT" = "score_ppp.py" ]; then
  srun "$PY" src/scoring/score_ppp.py --side "${NB_SIDE:?NB_SIDE must be set}" --model "$NB_MODEL" --year "$YEAR"
else
  srun "$PY" src/scoring/score_ppp_rev.py --model "$NB_MODEL" --year "$YEAR"
fi
echo "==================== DONE $(date) ===================="
