# 📘 High-impact technologies build on improbable discoveries that science discounts

Replication materials for the paper and its Supplementary Materials.

## 🔍 Overview

This repository redraws every figure of the paper and of its Supplementary Materials from small tables, rebuilds the
supplementary tables, and prints the numbers the text quotes for them. It stands on its own: the notebooks read only what
is in `data/`, `static/` and `src/`.

- 📈 **Main figures**: one notebook per figure (Figures 1 to 4)
- 📑 **Supplementary Materials**: one notebook per section (S1 to S10, two for S5), figure by figure and table by table
- 🔢 **Numbers in the text**: each notebook ends a part with the numbers the text gives for that figure or table
- ⚙️ **Pipeline**: the code that built the two training corpora, trained the annual model chains and scored the abstracts

The populations behind the figures are large (45.7 million papers and 6.8 million patents in Figure 2 C and G), so `data/` holds what the
figures draw (means by decile, contrasts, coefficients, counts), not the documents. The abstracts, the model checkpoints
and the score files are not included.

## 📁 Repository Structure

```
├── notebooks/                      # One notebook per main figure and per supplementary section
│   ├── Figure1.ipynb … Figure4.ipynb
│   └── SI_S01_data.ipynb … SI_S10_robustness.ipynb
│
├── data/                           # The tables the notebooks read (parquet); data/README.md describes every file and column
│   ├── figure1/ … figure4/         # Tables of the main figures
│   └── si/                         # Tables of the Supplementary Materials, one folder per section
│
├── src/                            # The code the notebooks call
│   ├── style.py                    # Fonts, colours, type sizes; helpers to lay a figure out in millimetres
│   ├── stats.py                    # Small statistics (decile contrasts, curvature exponent, stars)
│   ├── figure1.py … figure4.py     # Drawing code of each main figure, one function per panel
│   ├── si_s01.py … si_s10.py       # The same for each supplementary section (S2, S4, S5, S6, S10: more than one module)
│   ├── citation_tree.py            # The citation tree of a document (Figure 1 C)
│   ├── pair_rows.py                # Panels that follow the pairs along an improbability (Figure 1 D to G; section S10)
│   ├── pair_model.py               # The model behind Figure 3 C and D
│   ├── figure1_pptx.py             # Writes static/Figure1_panels_AB.pptx from the marks of figure1.py
│   ├── release_check.py            # Compares the tables of data/ with the document scores to be deposited (see Data)
│   └── fonts/                      # Nimbus Sans, the typeface of the figures
│
├── static/                         # A schematic panel (the three citation types) and Figure1_panels_AB.pptx,
│                                   # panels A and B of Figure 1 as editable PowerPoint shapes
├── output/                         # What the notebooks write, under the names the paper gives its figures and tables
│   ├── figures/                    # Figure1.pdf … Figure4.pdf; SM/S<nn>.pdf for fig. S<nn>; each as PDF and PNG;
│   │                               # panels/: every lettered panel alone (Figure1A.pdf …, SM/S01A.pdf …)
│   └── tables/                     # SM/S<nn>.csv for table S<nn>; static/manuscript_files.tsv lists every file
│
├── pipeline/                       # Corpus building, annual training and scoring; a synthetic example that runs on a
│                                   # CPU; tables that record the production runs (pipeline/README.md)
│
├── environment.yml                 # Conda environment of the notebooks
└── README.md                       # This file
```

To change how a figure looks, start in `src/style.py` (colours, type sizes) or in the figure's function in
`src/figure<k>.py` or `src/si_s<nn>.py`. Figure 1 and the panels that repeat its panels D to G take their type sizes from
`src/pair_rows.py`. Each of those modules has a function per panel or figure, which the notebook calls with the tables it
needs.

## 💻 Environment

The notebooks were run with:

- Python 3.12 and the package versions of `environment.yml`
- OS: Linux
- Recommended: a Conda environment

To recreate the environment and open the notebooks:

```bash
conda env create -f environment.yml
conda activate scitech-replication
cd notebooks
jupyter lab
```

The notebooks need only the packages of `environment.yml`. Two other parts of the repository have needs of their own:
python-pptx, only to write `static/Figure1_panels_AB.pptx` again (`python -m src.figure1_pptx`, run from the top folder),
and the packages of `pipeline/requirements.txt`, only for the pipeline.

With another version of matplotlib a label may land a fraction of a millimetre elsewhere; the numbers do not depend on it.

## ▶️ Running the Notebooks

Every notebook runs from top to bottom in a minute or two. The section *Estimating the lines of C and D* of
`Figure3.ipynb` fits a model on 245,874 pairs and needs under 3 GB of memory.

Each notebook follows the same order: load the tables, look at them, draw the figure panel by panel, save the whole
figure to `output/figures/` (PDF and PNG) and each lettered panel alone to `output/figures/panels/`, and compute the
numbers quoted in the text.

| Notebook | Figure |
| --- | --- |
| `notebooks/Figure1.ipynb` | How improbability is measured and how citations are classified; the citation trees of one patent-paper pair; the pairs along the improbability of the paper, on three citation windows and at the top of the distribution |
| `notebooks/Figure2.ipynb` | Words that are probable in papers or in patents; citations across the improbability deciles |
| `notebooks/Figure3.ipynb` | Patent-paper pairs: the outcomes of the paper and of the patent along each improbability |
| `notebooks/Figure4.ipynb` | Who writes improbable documents and who cites them; citations added by patent examiners |

The Supplementary Materials have one notebook per section (two for section S5). Each goes through the figures and tables
of its section in the order of the text: a short part per figure or table, which ends with the figure drawn or the table
written and the numbers the text gives for it. A figure or a table is saved under its number in the Supplementary
Materials (`output/figures/SM/S12.pdf` is fig. S12, `output/tables/SM/S17.csv` is table S17).

| Notebook | Supplementary section |
| --- | --- |
| `notebooks/SI_S01_data.ipynb` | S1. The observations behind each figure, two counts of citations compared, the patent-paper pairs |
| `notebooks/SI_S02_improbability.ipynb` | S2. The training corpora, the raw scores of the two language-model chains, the check for leakage across years |
| `notebooks/SI_S03_other_measures.ipynb` | S3. Improbability against established measures: citations, novelty, disruption, team size |
| `notebooks/SI_S04_timing.ipynb` | S4. The arrival of the three citation types: the pace at which citations accumulate (the first figure of the section), curvature and size across fields and sections, OpenAlex subfields and topics, CPC subclasses and main groups, other weightings and clocks |
| `notebooks/SI_S05_reception.ipynb` | S5.1 to S5.6. Figure 2 by field and section, hits and failures, other samples and clocks, hits by citation type, the citation types over ten years, the cohorts after 2018 |
| `notebooks/SI_S05_words_and_terms.ipynb` | S5.7 to S5.9. Words written as one WordPiece, pairs read word by word, terms that became probable |
| `notebooks/SI_S06_pairs.ipynb` | S6. The pairs: the two improbabilities of a pair, paired against other documents, Figure 3 under other samples, clocks and readings, by field |
| `notebooks/SI_S07_careers.ipynb` | S7. Who writes and who cites improbable work: teams, career stages, funders |
| `notebooks/SI_S08_examiners.ipynb` | S8. Citations added by patent examiners |
| `notebooks/SI_S09_encoders.ipynb` | S9. Other language-model chains |
| `notebooks/SI_S10_robustness.ipynb` | S10. Citation windows, token statistics, patent families, citations among granted patents, incomplete filing windows, Figure 3 C under three objections, the pairs among all papers, Figure 1 D to G on three windows and along the improbability of the patent, the background sections of citing patents, the top 5% taken among paired documents |

The supplementary tables that describe sources and design (the data sources, the composition of the training corpora, the
model families and their settings) hold no estimates and are not rebuilt; the notebooks say where they stand.

## 📊 Data

`data/` holds 243 tables (46 MB). They were computed from the public sources named below, as the Materials and
Methods and the Supplementary Materials describe. A few tables are at the level of single documents, all on the
patent-paper pairs:

- `data/figure3/pairs.parquet`: one row per pair of Figure 3 C and D, so that the model behind those panels can be estimated here
- `data/si/s06_pairs/two_readings.parquet` and `data/si/s09_encoders/paired_documents_by_chain.parquet`: scores without identifiers
- `data/figure1/example_tree_*.parquet`: the documents that cite the example pair of Figure 1 C and the citations
  among them, from which its citation trees are drawn

The scores of the documents themselves are not in this folder. They will be deposited at Zenodo when the paper is
published, as three tables: `paper_master.parquet` and `patent_master.parquet` (one row per scored document: its year,
its field or CPC section, and the raw score of its abstract) and `PPP_master.parquet` (the patent-paper pairs). Until
then, they are available to the editors and reviewers on request. With the three tables in one folder,
`python -m src.release_check <folder of the three tables>`, run from the top folder, computes the standardized scores of
the paper from those raw scores and compares them with the tables of this folder: the cells of the standardization, the
pairs of Figure 3 C and D, and the example documents. The run needs about 14 GB of memory. The tables to be deposited
(1.6 GB, 167 MB and 3.4 MB) have these SHA-256 checksums:

```
62fcbe98dd24d350126f692be59d43ffd96f3979f46ac8e65aa0600755c7aa0f  paper_master.parquet
41f2c4f8042b592f27c2cb0678d170b4dffaf5bde83f60efef038721dec340fa  patent_master.parquet
3d01396c03a1e9b5ed9cfe1ba5e9ecf80a02f36830f0e7d872bd10ad8acb2672  PPP_master.parquet
```

The papers leave out the records of the abstract service ChemInform, which reprinted summaries of chemistry papers
published in other journals as works of their own (835,129 OpenAlex works; Supplementary Materials, section S1); the
patent-paper pairs whose paper is such a record are left out too.

Ranks and shares are on a 0 to 1 scale unless a column says otherwise (`data/README.md` gives the scale of every column);
differences of ranks are quoted in the text in percentile points, 100 times the difference on the 0 to 1 scale.
Improbability is in standard deviations within year and field for papers, within filing year and CPC section for patents.

## 📚 Sources

- 📄 Papers: [OpenAlex](https://openalex.org) (CC0)
- 📜 Patents: [PatentsView](https://patentsview.org) (CC BY 4.0, with attribution to PatentsView)
- 🔗 Patent-paper pairs and patent citations to papers: [Reliance on Science](https://relianceonscience.org) (Marx and
  Fuegi 2020, 2022; Marx and Scharfmann 2024). Its data are provided under CC BY-NC 4.0, as the project's site and its
  latest release on Zenodo (v66, 25 September 2026) state; the first releases, of 2020, were under ODC-By 1.0.
- 🧑‍🔬 Scientist-inventor links: Scharfmann, Marx and Fleming (2025)

The typeface in `src/fonts/` is Nimbus Sans (URW), distributed under the licence in that folder.
