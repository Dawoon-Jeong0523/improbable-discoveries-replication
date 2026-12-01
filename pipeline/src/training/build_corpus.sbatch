#!/bin/bash
#SBATCH --job-name=build_corpus
#SBATCH -N 1
#SBATCH --cpus-per-task=4
#SBATCH --mem=200G                    # the paper extraction holds one dump shard and one year at a time
#SBATCH -t 48:00:00
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# Build a training corpus on a CPU node, from the pipeline folder:
#
#   sbatch -o src/training/logs/%x-%j.out src/training/build_corpus.sbatch build_patent_corpus.py --clock both
#   sbatch -o src/training/logs/%x-%j.out src/training/build_corpus.sbatch build_paper_corpus.py all
#
# The paper extraction streams the whole OpenAlex works dump. SCITECH_PYTHON names the Python interpreter (default:
# python on PATH).
set -euo pipefail
unset VIRTUAL_ENV
PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '/\.venv/' -e '/venv/' | paste -sd: -)
export PATH
PY=${SCITECH_PYTHON:-python}
cd "${SLURM_SUBMIT_DIR:-.}"
test -f src/training/train_chain.py || { echo "submit from the pipeline folder"; exit 2; }
script=$1; shift
echo "$(date '+%F %T') host $(hostname) job ${SLURM_JOB_ID:-none}: $PY src/training/$script $*"
"$PY" -u "src/training/$script" "$@"
echo "$(date '+%F %T') done"
