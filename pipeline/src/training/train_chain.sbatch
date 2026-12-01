#!/bin/bash
#SBATCH --job-name=train_chain
#SBATCH -N 1
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8             # tokenizer map(num_proc=min(8, cpu_count)) and 8 dataloader workers
#SBATCH --mem=96G                     # submit_training.sh sets the memory per chain
#SBATCH -t 48:00:00                   # a walltime cut loses only the year in progress (NB_RESUME_YEAR=auto)
# The partition and the account are site-specific: give them to sbatch (-p, -A); the submit scripts pass NB_PARTITION and NB_ACCOUNT.
# One annual chain, 100% of each year, no validation split. Submit through submit_training.sh from the pipeline
# folder (it creates the log folder and sets memory, walltime and NB_MODEL per chain):
#
#   src/training/submit_training.sh plan all
#   src/training/submit_training.sh patent_bert_filing
#
#   NB_MODEL            chain key (paper_bert | paper_scibert | patent_bert | patent_patbert | patent_bert_filing |
#                       patent_patbert_filing)
#   NB_START_YEAR, NB_END_YEAR, NB_RESUME_YEAR, NB_OVERWRITE, NB_KEEP_CHECKPOINTS, NB_OUT_ROOT   see train_chain.py
#   SCITECH_PYTHON      Python interpreter (default: python on PATH); export LD_LIBRARY_PATH if the environment
#                       needs its own libraries

: "${NB_MODEL:?NB_MODEL must be set (see src/scitech/chains.py)}"
set -euo pipefail
unset VIRTUAL_ENV
PATH=$(printf '%s' "$PATH" | tr ':' '\n' | grep -v -e '/\.venv/' -e '/venv/' | paste -sd: -)
export PATH
PY=${SCITECH_PYTHON:-python}
cd "${SLURM_SUBMIT_DIR:-.}"
test -f src/training/train_chain.py || { echo "submit from the pipeline folder"; exit 2; }

export PYTHONUNBUFFERED=1
export WANDB_DISABLED=true
export TOKENIZERS_PARALLELISM=false
export TRANSFORMERS_NO_ADVISORY_WARNINGS=1
# The base models (bert-base-uncased, allenai/scibert_scivocab_uncased) are read from the local cache
# (models.hf_cache); compute nodes need no network.
export HF_HOME=${HF_HOME:-$("$PY" -c 'import sys; sys.path.insert(0, "src"); from scitech.config import external; print(external("models.hf_cache"))')}
export HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-1}
# Tokenised paper years are tens of GB: keep the datasets cache off $HOME
export HF_DATASETS_CACHE=${HF_DATASETS_CACHE:-$HF_HOME/../hf_datasets}
mkdir -p "$HF_DATASETS_CACHE"

echo "==================== train_chain START $(date) ===================="
echo "host       : $(hostname)   job ${SLURM_JOB_ID:-none}"
echo "NB_MODEL   : $NB_MODEL"
echo "years      : start=${NB_START_YEAR:-1976} end=${NB_END_YEAR:-2025} resume=${NB_RESUME_YEAR:-<start>}"
echo "overwrite  : ${NB_OVERWRITE:-0}   keep checkpoint-*: ${NB_KEEP_CHECKPOINTS:-0}"
nvidia-smi || true
"$PY" - <<'PY'
import torch, transformers
print("torch", torch.__version__, "| transformers", transformers.__version__, "| cuda:", torch.cuda.is_available(),
      "|", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "NO GPU",
      "| bf16:", torch.cuda.is_bf16_supported() if torch.cuda.is_available() else False)
PY

srun "$PY" src/training/train_chain.py "$NB_MODEL"

echo "==================== train_chain DONE  $(date) ===================="
