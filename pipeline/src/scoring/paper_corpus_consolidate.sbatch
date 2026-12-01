#!/bin/bash
#SBATCH --job-name=paperall_consolidate
#SBATCH -N 1
#SBATCH --cpus-per-task=4
#SBATCH --mem=32G                     # streamed part by part
#SBATCH -t 8:00:00
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# Merge finished chunks into one parquet per year (CPU). A year with unfinished chunks is skipped, so it is safe to run
# behind the array with afterany. NB_FROM / NB_TO: year range; NB_MODEL as in the scorer.
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
export NB_MODEL_LAG=${NB_MODEL_LAG:-1}
"$PY" src/scoring/score_paper_corpus.py --consolidate --model "${NB_MODEL:-OA_BERT}" --from "${NB_FROM:?}" --to "${NB_TO:?}"
echo "==================== consolidate DONE $(date) ===================="
