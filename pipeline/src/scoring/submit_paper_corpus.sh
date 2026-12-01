#!/bin/bash
# Score the OpenAlex paper training corpus, one (cohort year, chunk) per array task. Run from the pipeline folder (the one that holds src/).
#
#   src/scoring/submit_paper_corpus.sh plan 2010 2020           # done / to do / GPU-days, submits nothing
#   src/scoring/submit_paper_corpus.sh submit 2010 2020         # every unfinished chunk in the range + the sweeper
#   src/scoring/submit_paper_corpus.sh consolidate 2010 2020    # CPU job: finished years -> one parquet each
#
#   The manuscript's cohorts are 1980-2020 (chunks.json): submit 1980 2020.
#   NB_MODEL=OA_SciBERT        the other paper chain (default OA_BERT)
#   NB_THROTTLE=4              concurrent tasks (the per-user GPU cap)
#   NB_AUTO_RESUME=1           (default) chain a CPU sweeper (afterany) that resubmits chunks without a .done marker
#                              and, once none is left, submits consolidate; NB_MAX_ROUNDS=6 bounds the loop
#   NB_ORDER=asc|desc          year order of the array tasks
#   NB_GPU=H200 (default) | H100 | A100 | V100 | ANY    where the array runs (A100/V100/ANY: the campus gpu partition,
#                              at most 12 submitted tasks per user; the sweeper sends the rest)
#   NB_DEPENDENCY, NB_LOG_DIR (default src/scoring/logs), NB_ACCOUNT, NB_CPU_PARTITION
# Stop everything and keep what is saved:  scancel -n paperall_<model>; scancel -n paperall_resume
set -euo pipefail
cd "$(dirname "$0")/../.."
LOG_DIR="${NB_LOG_DIR:-src/scoring/logs}"; mkdir -p "$LOG_DIR"
PY=${SCITECH_PYTHON:-python}
THROTTLE="${NB_THROTTLE:-4}"
MODEL="${NB_MODEL:-OA_BERT}"
ACTION="${1:-plan}"; LO="${2:-2000}"; HI="${3:-2000}"
export NB_ORDER="${NB_ORDER:-asc}" NB_MODEL="$MODEL" NB_MODEL_LAG="${NB_MODEL_LAG:-1}"
ACCOUNT="${NB_ACCOUNT:?set NB_ACCOUNT to a Slurm account}"
CPU_SITE=(-p "${NB_CPU_PARTITION:?set NB_CPU_PARTITION to a CPU partition}" --account="$ACCOUNT")

case "${NB_GPU:-H200}" in
  H200) SBOPTS=(-p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --constraint=H200); CAP=0 ;;
  H100) SBOPTS=(-p "${NB_PARTITION:?set NB_PARTITION to a GPU partition}" --constraint=H100); CAP=0 ;;
  A100) SBOPTS=(-p gpu --qos=gpu --constraint=a100); CAP=12 ;;
  V100) SBOPTS=(-p gpu --qos=gpu --constraint=v100); CAP=12 ;;
  ANY)  SBOPTS=(-p gpu --qos=gpu); CAP=12 ;;
  *) echo "[ERROR] NB_GPU=${NB_GPU} - use H200 | H100 | A100 | V100 | ANY"; exit 2 ;;
esac

case "$ACTION" in
  plan) exec "$PY" src/scoring/score_paper_corpus.py --plan --model "$MODEL" --from "$LO" --to "$HI" --gpus "$THROTTLE" ;;
  consolidate)
    jid=$(sbatch --parsable "${CPU_SITE[@]}" ${NB_DEPENDENCY:+--dependency="$NB_DEPENDENCY"} \
          -o "$LOG_DIR/%x-%j.out" -e "$LOG_DIR/%x-%j.err" \
          --export=ALL,NB_MODEL="$MODEL",NB_FROM="$LO",NB_TO="$HI" src/scoring/paper_corpus_consolidate.sbatch)
    echo "consolidate $LO-$HI -> job $jid"; exit 0 ;;
  submit|resume) ;;
  *) echo "usage: $0 {plan|submit|resume|consolidate} [start_year] [end_year]"; exit 2 ;;
esac

# Unfinished (year, chunk) pairs whose checkpoint exists, as "year.chunk" entries
LIST=$("$PY" - "$MODEL" "$LO" "$HI" <<'PY'
import os, sys
sys.path.insert(0, "src")
import scoring.score_paper_corpus as S
from scoring.model_manager import get_available_years
model, lo, hi = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
man = S.load_manifest()
ck = set(get_available_years(S.MODEL_DIR[model]))
todo = []
for ys, v in sorted(man["years"].items(), key=lambda kv: int(kv[0]), reverse=os.environ.get("NB_ORDER") == "desc"):
    y = int(ys)
    if y < lo or y > hi:
        continue
    if (y - S.MODEL_LAG) not in ck:
        print(f"[skip] {y}: no {model} checkpoint for {y - S.MODEL_LAG}", file=sys.stderr)
        continue
    todo += [f"{y}.{k}" for k in range(v["n_chunks"]) if not S.chunk_is_done(model, y, k)]
print(":".join(todo))
PY
)
[ -n "$LIST" ] || { echo "nothing to do - every chunk in $LO-$HI is finished"; exit 0; }
COUNT=$(tr ':' '\n' <<< "$LIST" | wc -l)
if (( CAP > 0 && COUNT > CAP )); then
  LIST=$(tr ':' '\n' <<< "$LIST" | head -n "$CAP" | paste -sd:); COUNT=$CAP
fi
MAXARR=$(scontrol show config 2>/dev/null | awk -F= '/MaxArraySize/{gsub(/ /,"",$2); print $2}')
MAXARR=$(( ${MAXARR:-1001} - 1 ))
DEP=(); [ -n "${NB_DEPENDENCY:-}" ] && DEP=(--dependency="$NB_DEPENDENCY")
mapfile -t ALL < <(tr ':' '\n' <<< "$LIST")
i=0; JIDS=()
while (( i < COUNT )); do
  SUB=("${ALL[@]:i:MAXARR}")
  SUBLIST=$(IFS=:; echo "${SUB[*]}")
  jid=$(sbatch --parsable --account="$ACCOUNT" ${DEP[@]+"${DEP[@]}"} "${SBOPTS[@]}" \
        --array="0-$(( ${#SUB[@]} - 1 ))%${THROTTLE}" -J "paperall_${MODEL}" \
        -o "$LOG_DIR/%x-%A_%a.out" -e "$LOG_DIR/%x-%A_%a.err" \
        --export=ALL,NB_TASK_LIST="$SUBLIST" src/scoring/paper_corpus.sbatch)
  echo "submitted : array $jid  (${SUB[0]} .. ${SUB[-1]})"
  JIDS+=("$jid"); i=$((i + MAXARR))
done
ARRAYS=$(IFS=:; echo "${JIDS[*]}")
ROUND="${NB_ROUND:-0}"
if [ "${NB_AUTO_RESUME:-1}" = "1" ]; then
  sweep=$(sbatch --parsable "${CPU_SITE[@]}" --dependency="afterany:$ARRAYS" \
          -o "$LOG_DIR/%x-%j.out" -e "$LOG_DIR/%x-%j.err" \
          --export=ALL,NB_FROM="$LO",NB_TO="$HI",NB_THROTTLE="$THROTTLE",NB_ROUND="$((ROUND + 1))",NB_PREV_ARRAYS="$ARRAYS" \
          src/scoring/paper_corpus_resume.sbatch)
  echo "sweeper   : job $sweep (afterany:$ARRAYS; round $((ROUND + 1)) of ${NB_MAX_ROUNDS:-6})"
fi
