#!/bin/bash
#SBATCH --job-name=scitech_example
#SBATCH --nodes=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=03:00:00
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# The synthetic end-to-end example (train two short chains, reload, score with the lag-one rule) on a CPU node.
# Submit from the pipeline folder; partition, account and log path are site-specific:
#
#   sbatch -p <partition> -A <account> -o src/training/example_runs.log src/training/run_example.sbatch [--max-steps N]
#
# SCITECH_PYTHON names the Python interpreter (default: python on PATH); export LD_LIBRARY_PATH if the environment
# needs its own libraries. models.hf_cache in paths.local.yaml (or HF_HOME) must hold bert-base-uncased.
set -euo pipefail
unset VIRTUAL_ENV
PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '/\.venv/' -e '/venv/' | paste -sd: -)
export PATH
PY=${SCITECH_PYTHON:-python}
cd "${SLURM_SUBMIT_DIR:-.}"
test -f src/training/run_example.py || { echo "submit from the pipeline folder"; exit 2; }
echo "$(date '+%F %T') host $(hostname) job ${SLURM_JOB_ID:-none} cpus ${SLURM_CPUS_PER_TASK:-?}"
echo "python: $PY ($("$PY" -c 'import sys, torch, transformers; print(sys.version.split()[0], "torch", torch.__version__, "transformers", transformers.__version__)'))"
"$PY" -u src/training/run_example.py "$@"
echo "$(date '+%F %T') done"
