# The pipeline: training corpora, annual model chains and scores

The paper measures how improbable an abstract was with masked language models trained year by year. Each domain (papers,
patents) has a chain of annual checkpoints: the checkpoint of a year starts from the weights of the year before and is
trained once on the abstracts of its year. An abstract is scored by the checkpoint of the year before it. This folder holds
the code of that pipeline as it was run: the builders of the two training corpora, the trainer, the scorers, their job
scripts, a synthetic example that runs on a CPU, and small tables that record what the production runs wrote down.

The abstracts, the checkpoints and the score files are not in the folder. The notebooks of the replication folder do not need
them, nor this pipeline: they start from tables computed from the pipeline's scores. To run the pipeline itself, the corpora
are built from a snapshot of the OpenAlex works and from the PatentsView bulk tables with the two builders below.

## What is here

| Path | What it is |
| --- | --- |
| `src/scitech/chains.py` | the six chains: training key, label, initialization, corpus and cohort year |
| `src/scitech/config.py`, `paths.example.yaml` | where inputs and outputs are: every script resolves its paths through one file of keys |
| `src/training/build_paper_corpus.py` | OpenAlex works to one file of abstracts per publication year, and the same files with the work identifier attached |
| `src/training/build_patent_corpus.py` | PatentsView tables to one file of abstracts per filing year and per grant year |
| `src/training/train_chain.py` | the trainer: one chain, year by year |
| `src/training/train_chain.sbatch`, `submit_training.sh`, `build_corpus.sbatch` | Slurm jobs of the trainer and the builders |
| `src/training/run_example.py`, `run_example.sbatch`, `example_data/` | the synthetic example: train two short chains and score with them |
| `src/scoring/kernel.py` | the score of one abstract: every token masked once, long abstracts in windows |
| `src/scoring/model_manager.py` | loads one annual checkpoint at a time |
| `src/scoring/score_paper_corpus.py`, `score_patent_corpus.py` | score every abstract of a training corpus, cohort by cohort |
| `src/scoring/score_ppp.py`, `score_ppp_rev.py` | score the two abstracts of the patent-paper pairs; the papers whose abstract was revised |
| `src/scoring/score_ppp_cross.py` | score each document of a pair with the other domain's chain (the script holds its own copy of the scoring steps of `kernel.py`) |
| `src/scoring/build_year_matrix_sample.py`, `score_year_matrix.py` | a sample of documents scored by every checkpoint of every chain |
| `src/scoring/*.sbatch`, `submit_*.sh`, `common.sh`, `chunks.json` | Slurm jobs of the scorers; the split of the paper cohorts into chunks |
| `records/` | tables read from the logs and checkpoints of the production runs (described below) |

## The chains

| Label | Training key | Corpus and cohort year | Initialization | Model | Abstracts trained on | Hours of training | Use in the paper |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `OA_BERT` | `paper_bert` | papers, publication year | bert-base-uncased | 12 layers, hidden size 768, 30,522 word pieces | 97,966,598 | 105.7 | paper scores of the main text |
| `Pat_BERT_filing` | `patent_bert_filing` | patents, filing year | bert-base-uncased | 12 layers, hidden size 768, 30,522 word pieces | 8,414,327 | 1.9 | patent scores of the main text |
| `OA_SciBERT` | `paper_scibert` | papers, publication year | allenai/scibert_scivocab_uncased | 12 layers, hidden size 768, 31,090 word pieces | 97,966,598 | 110.5 | other initialization (section S9) |
| `Pat_PatBERT_filing` | `patent_patbert_filing` | patents, filing year | BERT for Patents | 24 layers, hidden size 1,024, 39,859 word pieces | 8,414,327 | 4.2 | other initialization (section S9) |
| `Pat_BERT` | `patent_bert` | patents, grant year | bert-base-uncased | 12 layers, hidden size 768, 30,522 word pieces | 8,531,165 | 1.9 | grant-year cohorts (section S9) |
| `Pat_PatBERT` | `patent_patbert` | patents, grant year | BERT for Patents | 24 layers, hidden size 1,024, 39,859 word pieces | 8,531,165 | 4.3 | grant-year cohorts (section S9) |

Every chain has 50 annual checkpoints, 1976 to 2025. The table is `records/chains.csv`; the hours are the sums of the
seconds per year that the trainer printed, on one GPU: NVIDIA H100 NVL (`OA_BERT`, `OA_SciBERT`) and NVIDIA H200 (`Pat_BERT_filing`, `Pat_PatBERT_filing`, `Pat_BERT`, `Pat_PatBERT`). The runs used Python 3.12.12, PyTorch
2.9.1 and transformers 4.57.3.

- The Supplementary Materials list the six chains (table S12). `OA_BERT` and `Pat_BERT_filing` are the primary chains; the two
  grant-year chains are trained on the same code with the patents grouped by grant year.
- The paper chains were trained on 97,966,598 abstracts. Their 2025 cohort holds 31 abstracts, fewer than the trainer's
  minimum of 100, so it was not trained: the checkpoint of 2025 holds the weights of 2024 (the two files are identical).
- The filing-year patent corpus holds the 8,414,327 utility patents with an abstract that were filed in 1976 to 2025; the
  grant-year corpus holds the 8,531,165 granted in those years. Both come from one set of patents.

## Training

`train_chain.py` trains one chain. The year 1976 starts from the initialization, every later year from the checkpoint of the year
before. A year is trained for one epoch on the abstracts of that year only; nothing from earlier years is replayed. The
optimizer, the learning-rate schedule and the `Trainer` are built anew every year, so the warmup and the decay restart with
each cohort. There is no validation set and no selection of checkpoints: the checkpoint of a year is the state at the end of
its epoch.

The paper loader keeps the rows of a year's file whose publication date lies in that year and whose abstract is present, and
lower-cases the abstract. The patent corpora are lower-cased when they are built; the loader drops empty abstracts. Titles
are never model input.

The settings below are the same in all six chains (`records/training_settings.csv`: read from the `training_args.bin` stored
with every trained checkpoint, and from the parameters the trainer printed in its logs).

| Setting | Value | Meaning |
| --- | --- | --- |
| `max_length` | 256 | longest input in word pieces, with truncation (the first and last are `[CLS]` and `[SEP]`) |
| `mlm_prob` | 0.15 | share of the tokens drawn as targets, anew in each batch (`DataCollatorForLanguageModeling`) |
| `num_train_epochs` | 1 | passes over each annual corpus |
| `per_device_train_batch_size` | 32 | abstracts per batch |
| `gradient_accumulation_steps` | 1 | batches per optimizer step |
| `group_by_length` | True | batches of abstracts of similar length |
| `learning_rate` | 0.0001 | peak learning rate, the same every year |
| `lr_scheduler_type` | linear | decay after the warmup |
| `warmup_ratio` | 0.02 | share of a year's steps spent warming up (the schedule restarts every year) |
| `weight_decay` | 0.01 |  |
| `max_grad_norm` | 1.0 | gradient clipping |
| `optim` | adamw_torch_fused | optimizer |
| `bf16` | True | mixed precision (bfloat16) on the GPU |
| `seed` | 42 | the same for every chain and year |
| `eval_strategy` | no | no validation set: every abstract of a year is trained on |
| `load_best_model_at_end` | False | the checkpoint of a year is the state at the end of its epoch |
| `save_strategy` | epoch |  |
| `logging_strategy` | epoch |  |
| `min_samples_per_year` | 100 | a year with fewer abstracts is not trained: the weights are saved unchanged |
| `start_year` | 1976 | first cohort trained on |
| `end_year` | 2025 | last cohort |

One setting differs between chains: the loader lower-cases the abstracts for the four chains that start from
`bert-base-uncased` or SciBERT, and leaves them as they are for the two chains that start from BERT for Patents, whose
corpus is already lower-cased.

## Scoring

`kernel.py` scores one abstract. The abstract is cut into word pieces with the checkpoint's own tokenizer. Each word piece is
masked once, and the checkpoint's negative log-likelihood (NLL) of the original piece is recorded; `[CLS]` and `[SEP]` are
never masked. The score is the pseudo-perplexity, the exponential of the mean NLL over the scored pieces.

An abstract of at most 254 word pieces is scored in one window. A longer one is walked in windows of 254 pieces
(`[CLS]` + 254 + `[SEP]` = 256, the training length) that start every 127 pieces: the first window scores its 254 pieces, each later
window scores the pieces that no earlier window has scored, and the pieces before them in the window serve as context. Every
piece is scored exactly once. Abstracts of fewer than 10 words are not scored.

The scorers of the corpora and of the pairs load the checkpoint of the cohort year minus one and refuse any other
(`allow_previous=False`), so their score files have `model_year == year - 1` in every row. (With `NB_MODEL_LAG=0` the two
corpus scorers write an in-sample variant to a folder of its own.)

| Script | Documents | Cohort year of a document |
| --- | --- | --- |
| `score_paper_corpus.py` | every paper of the training corpus that has an identifier | the year of the corpus file it was trained in |
| `score_patent_corpus.py` | every patent of the training corpus | the year of the corpus file (filing year for `Pat_BERT_filing`) |
| `score_ppp.py`, `score_ppp_rev.py` | the papers and patents of the pair table | the publication year and the filing year that the pair table gives |
| `score_ppp_cross.py` | the same documents, scored by the other domain's chain | see below |
| `score_year_matrix.py` | a sample of the training corpora | scored by every checkpoint, not only the one before |

Three things to know when reading the scores:

- A paper of the training corpus has an identifier when its title matches exactly one OpenAlex work of its year
  (`build_paper_corpus.py attach-ids`). Papers without one were trained on and are not scored.
- `score_ppp_cross.py` scores a document with the other chain's checkpoint of the year before the document or before its
  earliest paired document, whichever is earlier, so that the checkpoint has seen neither.
- `score_year_matrix.py` scores only the first 254 word pieces of an abstract (no windows). `score_patent_corpus.py` runs matrix
  products in TF32 on a GPU unless `NB_TF32=0`; the other scorers use full single precision.

A score file is one parquet per cohort with one row per document: `doc_id`, `tokens` and `nll` (the word pieces and their
NLLs), `pppl`, `n_tokens`, `mean_nll`, `year`, `model_year`, `n_windows`, and `pppl_head` and `n_head` (the score of the
first 254 pieces alone).

## Where the paper's statements are in the code

Sections and tables are those of the Supplementary Materials; "Methods" is the Materials and Methods of the main text.

| Statement | In the paper | In the code | In the records |
| --- | --- | --- | --- |
| One checkpoint per year and domain, 1976 to 2025; each year starts from the year before and is trained once on its own abstracts | Methods; S2.1 | `train_chain.train`; `SHARED` | `training_runs.csv`, `chains.csv` |
| The primary chains start from BERT-base; other chains from SciBERT and BERT for Patents | Methods; S2.4, table S12; S9 | `scitech/chains.py` | `chains.csv` |
| Inputs limited to 256 tokens; dynamic masking of 15% of the tokens | Methods; table S13 | `SHARED["max_length"]`, `SHARED["mlm_prob"]`; `tokenize_fn` and the collator in `train_chain.train` | `training_settings.csv` |
| Batch size, learning rate, warmup, weight decay, precision, seed, no validation | table S13 | `train_chain.training_args_kwargs` | `training_settings.csv` |
| Papers: English OpenAlex works from 1970 on with an abstract; no filter on the document type; identifiers by title and year | S2.2, table S9 | `build_paper_corpus.py`: `extract`, `attach_ids` | `training_runs.csv` (abstracts per year) |
| Patents: U.S. utility patents with an abstract, grouped by filing year | S2.2, table S10; S2.3 | `build_patent_corpus.py`: `PATENT_TYPES`, `--clock filing` | `training_runs.csv` (abstracts per year) |
| A document is scored by the checkpoint of the year before it | Methods; S2.1, S2.7 | `MODEL_LAG` and `load_year(..., allow_previous=False)` in each scorer | the example checks `model_year == year - 1` |
| Each token other than the special tokens is masked once; the pseudo-perplexity is the exponential of the mean NLL | Methods; S2.5 | `kernel.token_nll`, `kernel.score_row` | `kernel_check.csv` |
| Longer abstracts: windows of 256 tokens (254 of the abstract) that move by 127 | Methods; S2.6 | `kernel.WINDOW`, `kernel.STRIDE`, `kernel.windows` | `kernel_check.csv` (documents in several windows) |
| The same document scored against the other domain's chain | S6.4 | `score_ppp_cross.py` |  |
| A sample of documents scored by every annual checkpoint | S2.10, S9.1 | `build_year_matrix_sample.py`, `score_year_matrix.py` |  |

The steps after the scores (the exclusion of placeholder and repeated abstracts, the standardization within year and field or
CPC section, the deciles) are not part of this pipeline; the tables of the replication folder hold their results.

## Records of the production runs

`records/` holds four small tables. Nothing in them is typed: each value is read from a log or a file of the runs.

| File | One row | Columns | Read from |
| --- | --- | --- | --- |
| `chains.csv` | a chain | label, training key, checkpoint folder, domain, cohort year of its corpus, initialization, layers, hidden size, attention heads, vocabulary, number of checkpoints, first and last year, years trained and not trained, abstracts trained on, hours, GPU, number of submissions, versions of Python, PyTorch and transformers | `config.json` and the tokenizer's vocabulary of every checkpoint; the training logs |
| `training_runs.csv` | a chain and year | `abstracts` (in the cohort), `trained` (yes or no), `training_loss` (mean masked-token loss of the epoch), `seconds` (the year's wall time) | the lines the trainer printed for each year |
| `training_settings.csv` | a chain and setting | `value`, `read_from` | `training_args.bin` of every trained checkpoint (the same in all years of a chain); the parameters printed in the logs |
| `kernel_check.csv` | a document | chain, cohort and checkpoint year, tokens, windows, whether the word pieces are the same, the stored mean NLL and the one scored again | see the next section |

The cohorts that the trainer reports are the annual corpora that the notebook `SI_S02_improbability` describes: for all
300 chain-years, `abstracts` equals the number of abstracts of the corpus table of the replication folder
(`data/si/s02_improbability/training_corpus_by_year.parquet`).

## Checks of this copy of the code

The code of this folder is a cleaned copy of the scripts that were run: the paths are moved into `paths.local.yaml`, the
site settings of Slurm are variables, comments are reworded, and the scoring steps that the scorers share are gathered in
`kernel.py`. Three checks tie it to the production outputs.

1. **Training settings.** The arguments that `train_chain.training_args_kwargs` builds were compared with the
   `training_args.bin` stored with a production checkpoint of each chain: no difference in any of the six chains.
2. **Scores.** 22 documents (11 papers of 2000, 11 patents filed in 1990; 6 of them longer than one window) were scored
   again on a CPU with `kernel.py` and the production checkpoint of the year before, and compared with the stored scores
   (`records/kernel_check.csv`). The word pieces and the windows are the same in all 22. The mean NLL differs by at most
   5e-6 for the papers and 2e-4 for the patents, whose stored scores were computed in TF32.
   `score_ppp_cross.py --selftest` makes the same comparison for documents of the pairs.
3. **The example** below runs the trainer and three scorers from end to end on synthetic text.

The sampler of the year matrix was also run again on the training corpora, in the two steps in which the stored samples
were drawn (100 papers and 100 grant-year patents first, then 1,000 on each of the three sides): each of the three samples holds the same 1,000 documents as the stored one, with the same years and abstracts (24 or 25 documents in each of the 41 cohort years).

## Running the pipeline

**Requirements.** Python with the packages of `requirements.txt` (the versions of the production runs):

```
accelerate==1.12.0
datasets==4.4.2
numpy==1.26.4
pandas==2.2.3
pyarrow==22.0.0
PyYAML==6.0.3
safetensors==0.7.0
torch==2.9.1
tqdm==4.67.1
transformers==4.57.3
```

**Paths.** Copy `paths.example.yaml` to `paths.local.yaml` and fill in the keys (or name another file with the environment
variable `SCITECH_PATHS`). All commands run from this folder. The Slurm scripts take the partition and the account from
`NB_PARTITION` (GPU jobs), `NB_CPU_PARTITION` (CPU jobs) and `NB_ACCOUNT`; `SCITECH_PYTHON` names the interpreter.

```bash
# 1. the corpora (CPU)
python src/training/build_patent_corpus.py --clock both
python src/training/build_paper_corpus.py all

# 2. the chains (one GPU job per chain)
src/training/submit_training.sh plan all                     # the resolved plan; submits nothing
src/training/submit_training.sh paper_bert                   # OA_BERT
src/training/submit_training.sh patent_bert_filing           # Pat_BERT_filing
NB_RESUME_YEAR=auto src/training/submit_training.sh paper_bert   # continue after a walltime cut

# 3. the scores of the corpora
src/scoring/submit_patent_corpus.sh submit                   # every filing cohort with Pat_BERT_filing
src/scoring/submit_paper_corpus.sh submit 1980 2020          # every publication cohort with OA_BERT, in chunks

# 4. the scores of the pairs
python src/scoring/score_ppp.py --build-docs
src/scoring/submit_ppp.sh paper OA_BERT
src/scoring/submit_ppp.sh patent Pat_BERT_filing
src/scoring/submit_ppp_rev.sh docs && src/scoring/submit_ppp_rev.sh paper OA_BERT
src/scoring/submit_ppp_cross.sh docs && src/scoring/submit_ppp_cross.sh submit

# 5. the year matrix
python src/scoring/build_year_matrix_sample.py
src/scoring/submit_year_matrix.sh submit
```

The Slurm scripts are those of the cluster on which the runs were made: the GPU feature names in them (`H200`, `H100`), the
memory and the time limits are that site's and need adapting elsewhere.

A chain refuses to retrain a year that already has a checkpoint (`NB_OVERWRITE=1` forces it) and to start a year whose
predecessor is missing. Every scorer writes its parts as it goes and continues from them after an interruption. When a long
abstract is tokenized, the tokenizer warns that the sequence is longer than the model's maximum; the kernel then scores it in
windows, so the warning can be ignored.

## The synthetic example

`src/training/example_data/` is a small corpus written by `make_example_data.py` from fixed word lists (no real abstract), in
the layout of the real inputs: four years of papers and of patents (1976 to 1979) and fifteen pairs. It includes the cases
the loaders and scorers must handle: a missing abstract, a row dated in another year, a paper without an identifier, an
abstract of fewer than ten words, an abstract longer than one window, and a year with fewer than 100 abstracts (the papers of
1979).

```bash
python src/training/run_example.py                 # needs bert-base-uncased in the local Hugging Face cache (--hf-cache)
```

The script trains `paper_bert` and `patent_bert_filing` over 1976 to 1979 with the trainer unchanged, scores the cohorts of
1977 to 1979 with `score_patent_corpus.py`, `score_paper_corpus.py` and `score_ppp.py`, and checks the results: the layout of
the score files, `model_year == year - 1` in every row, the pseudo-perplexity equal to the exponential of the mean NLL, one
NLL per word piece, the same score for a document scored by two scorers, a direct re-score of one document with a reloaded
checkpoint, and the 1979 paper checkpoint equal to that of 1978. It writes its checkpoints and scores to
`src/training/example_runs/` (or `--run-dir`).

One run of the example with this copy of the code, on 8 CPU cores, took 19 minutes (1.4 and 1.9 minutes for the two
chains, the rest for the scoring) and passed every check. Its median pseudo-perplexities by cohort:

|  | 1977 by checkpoint 1976 | 1978 by checkpoint 1977 | 1979 by checkpoint 1978 |
| --- | --- | --- | --- |
| papers (`OA_BERT`) | 2.68 (110 documents) | 1.73 (110 documents) | 1.43 (38 documents) |
| patents (`Pat_BERT_filing`) | 1.86 (107 documents) | 1.58 (107 documents) | 1.42 (107 documents) |

The text is synthetic and repetitive, so the scores fall quickly as a chain adapts to it: they test the pipeline and measure
nothing. Another machine can give slightly different numbers.
