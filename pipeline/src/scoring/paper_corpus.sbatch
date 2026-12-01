#!/bin/bash
#SBATCH --job-name=paperall_score
#SBATCH -N 1
#SBATCH --constraint=H200             # submit_paper_corpus.sh may override -p / --qos / --constraint (NB_GPU)
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH -t 16:00:00                   # one chunk of a cohort per task; a requeued task continues from its parts
#SBATCH --requeue                     # node failure or preemption puts the task back
#SBATCH --open-mode=append            # a requeued task appends to its log
#SBATCH --signal=B:USR1@900           # 15 min before the walltime: USR1 to the batch shell
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# PPPL of every paper of the OpenAlex training corpus. ONE ARRAY TASK = ONE (publication year, chunk).
# Submit with submit_paper_corpus.sh, which also chains the CPU sweeper (paper_corpus_resume.sbatch).
#
#   NB_TASK_LIST    colon-separated "year.chunk" entries (set by the submit script)
#   NB_MODEL        OA_BERT (default) | OA_SciBERT        NB_MODEL_LAG  1 (default)
#   NB_MAX_REQUEUE  how often ONE task may requeue itself at the walltime (default 8)
#
# Resume: (1) parts flush every 1,000 documents and a restart skips the ids already flushed; (2) USR1 15 minutes before
# the walltime requeues this task; (3) the sweeper resubmits every chunk without a .done marker once the array ends.
: "${NB_TASK_LIST:?NB_TASK_LIST must be set}"
cd "${SLURM_SUBMIT_DIR:-.}"
source src/scoring/common.sh
export NB_MODEL_LAG=${NB_MODEL_LAG:-1}
MODEL="${NB_MODEL:-OA_BERT}"
MAX_REQUEUE="${NB_MAX_REQUEUE:-8}"
IFS=':' read -r -a TASKS <<< "$NB_TASK_LIST"
TASK="${SLURM_ARRAY_TASK_ID:-0}"
(( TASK < ${#TASKS[@]} )) || { echo "[ERROR] task $TASK but NB_TASK_LIST has ${#TASKS[@]} entries"; exit 2; }
YEAR="${TASKS[$TASK]%.*}"
CHUNK="${TASKS[$TASK]#*.}"
DONE=$("$PY" -c "import sys; sys.path.insert(0, 'src'); import scoring.score_paper_corpus as S; print(S.done_marker('$MODEL', $YEAR, $CHUNK))")
RESTARTS="${SLURM_RESTART_COUNT:-0}"
echo "cohort     : $YEAR chunk $CHUNK   model $MODEL   lag $NB_MODEL_LAG   restart #$RESTARTS"
if [ -f "$DONE" ]; then echo "chunk already complete"; exit 0; fi

PID=""
on_usr1() {
  echo "[walltime] $(date): USR1 received, 15 min left; restart count $RESTARTS"
  if [ -f "$DONE" ]; then echo "[walltime] chunk finished meanwhile: no requeue"; return; fi
  if (( RESTARTS >= MAX_REQUEUE )); then
    echo "[walltime] restart count $RESTARTS >= NB_MAX_REQUEUE=$MAX_REQUEUE: not requeueing (the sweeper resubmits)"
    return
  fi
  scontrol requeue "$SLURM_JOB_ID" || echo "[walltime] requeue failed: the sweeper will resubmit"
}
trap on_usr1 USR1

srun "$PY" src/scoring/score_paper_corpus.py --model "$MODEL" --year "$YEAR" --chunk "$CHUNK" &
PID=$!
set +e
wait "$PID"; RC=$?
while kill -0 "$PID" 2>/dev/null; do wait "$PID"; RC=$?; done
set -e
if [ -f "$DONE" ]; then echo "==================== DONE $(date) (chunk complete) ===================="; exit 0; fi
echo "==================== EXIT $(date) rc=$RC, chunk NOT complete: parts kept, resubmit resumes ===================="
exit "${RC:-1}"
