# Shared environment of the scoring jobs (sourced by the *.sbatch files from the pipeline folder).
set -euo pipefail
unset VIRTUAL_ENV
PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '/\.venv/' -e '/venv/' | paste -sd: -)
export PATH
PY=${SCITECH_PYTHON:-python}
test -f src/scoring/kernel.py || { echo "submit from the pipeline folder"; exit 2; }
export PYTHONUNBUFFERED=1
export TOKENIZERS_PARALLELISM=false
export TRANSFORMERS_NO_ADVISORY_WARNINGS=1
export HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-1}
echo "host       : $(hostname)   job ${SLURM_ARRAY_JOB_ID:-${SLURM_JOB_ID:-none}}_${SLURM_ARRAY_TASK_ID:-0}"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2>/dev/null || true
