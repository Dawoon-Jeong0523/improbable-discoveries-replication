#!/bin/bash
#SBATCH --job-name=paperall_resume
#SBATCH -N 1 -n 1
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH -t 0:30:00
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# The sweeper behind a paper scoring array (submitted by submit_paper_corpus.sh with --dependency=afterany). It re-runs
# `submit lo hi`, which submits only chunks without a .done marker and chains the next sweeper, or, when every chunk in
# the range is finished, submits `consolidate lo hi`. NB_MAX_ROUNDS (default 6) stops the loop.
cd "${SLURM_SUBMIT_DIR:-.}"
set -uo pipefail
: "${NB_FROM:?}"; : "${NB_TO:?}"
export NB_ROUND="${NB_ROUND:-1}"
MAXR="${NB_MAX_ROUNDS:-6}"
echo "==================== paperall_resume START $(date)  round $NB_ROUND / $MAXR ===================="
if (( NB_ROUND > MAXR )); then
  echo "[stop] NB_ROUND $NB_ROUND > NB_MAX_ROUNDS $MAXR: not resubmitting. Inspect the logs, then run:"
  echo "       src/scoring/submit_paper_corpus.sh submit $NB_FROM $NB_TO"
  exit 1
fi
OUT=$(src/scoring/submit_paper_corpus.sh submit "$NB_FROM" "$NB_TO" 2>&1); RC=$?
printf '%s\n' "$OUT"
(( RC == 0 )) || { echo "[error] submit exited $RC"; exit "$RC"; }
if grep -q '^nothing to do' <<< "$OUT" && [ "${NB_AUTO_CONSOLIDATE:-1}" = "1" ]; then
  src/scoring/submit_paper_corpus.sh consolidate "$NB_FROM" "$NB_TO"
fi
echo "==================== paperall_resume DONE  $(date) ===================="
