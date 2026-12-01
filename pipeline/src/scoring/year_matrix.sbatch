#!/bin/bash
#SBATCH --job-name=year_matrix
#SBATCH -N 1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH -t 12:00:00                   # one chain: 50 checkpoints x 1,000 documents
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# The year-matrix sweep of one chain (NB_CHAIN) or, without NB_CHAIN, the consolidation. Submit with
# submit_year_matrix.sh from the pipeline folder.
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
if [ -n "${NB_CHAIN:-}" ]; then
  srun "$PY" src/scoring/score_year_matrix.py --chain "$NB_CHAIN"
else
  "$PY" src/scoring/score_year_matrix.py --consolidate
fi
echo "==================== DONE $(date) ===================="
