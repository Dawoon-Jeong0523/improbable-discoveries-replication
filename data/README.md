# Data

Every file is a parquet table small enough to open in memory. For each one this page says what a row is, what the
columns hold, and which notebooks of this folder read it.

The tables were computed from OpenAlex, PatentsView and Reliance on Science as the Materials and Methods and the
Supplementary Materials of the paper describe. They hold what the figures and tables draw: means by decile,
contrasts, coefficients, counts.

A few words are used throughout. `domain` is `paper` or `patent`. `group` is `all`, a scientific field (papers) or a
CPC section letter (patents), unless the table says otherwise. Improbability deciles run from 1 (most probable) to
10. Ranks and shares are on a 0 to 1 scale; a column whose name ends in `_percent` or `_points` is in percent or in
percentage points. `se` is a standard error and `p` a two-sided P value.

## figure1

### `figure1/example_bylines.parquet`

7 rows. One row: one person on the byline of the example paper (its authors) or of its paired patent (its inventors).

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper (an author) or patent (an inventor) |
| `position` | place on the byline, in the order of the source (1 = first) |
| `name` | the name as the source prints it |
| `person` | OpenAlex author id (paper) or PatentsView inventor id (patent) |
| `same_person` | the id of the person on the other byline whom the one-to-one author-inventor mapping identifies as the same person (empty: nobody) |

### `figure1/example_documents.parquet`

2 rows. One row: the paper or the patent of the example pair (the pair of Figure 2 A).

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `id` | OpenAlex work id of the paper, US patent number of the patent |
| `name` | the document as the figure names it |
| `improbability_decile` | its improbability decile among the paired documents of its year and field or CPC section (1 = most probable) |
| `citing_documents` | citing papers (paper) or citing patents (patent) to the end of the data |

### `figure1/example_tree_links.parquet`

10,926 rows. One row: one citation from a citing document of a tree to another document of the tree (every such citation, also one to a citing patent filed later).

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `document` | the tree: that of the paper or of the patent of the pair |
| `citing` | the citing document (a node of the tree) |
| `cited` | the document it cites |
| `cited_role` | what the cited document is in the tree: a citing document of the focal document, or one of the focal document's references |

### `figure1/example_tree_nodes.parquet`

663 rows. One row: one document of the citation tree of the example paper or of its paired patent.

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `document` | the tree: that of the paper or of the patent of the pair |
| `node` | OpenAlex work id (papers) or US patent number (patents) |
| `role` | focal document, citing document, or reference (a document the focal document cites) |
| `year` | publication year (papers) or filing year (patents) |
| `citation_type` | of a citing document: foundation (it cites more of the other citing documents than of the references), extension (fewer), generalization (none of either), or foundation and extension (as many of each, and at least one: half a citation of each type) |
| `references_cited` | of a citing document: how many of the focal document's references it cites |
| `citing_documents_cited` | of a citing document: how many of the other documents citing the focal document it cites (for a citing patent, also those filed after it) |

### `figure1/pair_lines.parquet`

120 rows. One row: one line of panels E and G at one decile of paper improbability.

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the percentile of the number of citations received within the window, among all documents of the same field or technology sector and year) or foundation citations (the number of Foundation citations received within the window, as a percentile among the documents of the same publication year and field (papers) or filing year and CPC section (patents) that were cited within the window) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `window_years` | the citation window: 3, 5 or 10 years |
| `pairs` | pairs with both documents cited within the window, on which the model is fitted |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `change` | change of the outcome from decile 1, in percentile points, under the model of Figure 3 C fitted on the pairs of the window: the outcome on indicators of the 100 cells of the two improbability deciles, with a fixed effect for each year-by-field cell of the paper and each filing-year-by-section cell of the patent; a line is the mean of its ten cells over the deciles of the patent. The five-year citation rows are the lines of Figure 3 C, which notebooks/Figure3.ipynb estimates again from data/figure3/pairs.parquet; the other rows cannot be estimated again from this folder |
| `se` | its standard error in percentile points, clustered by paper and by patent: the two one-way cluster covariances added and the pair-level one taken off, without a finite-sample correction (data/figure3/mirror_contrasts.parquet applies one: its standard errors are 0.2% larger) |
| `ci_low` | lower end of the 95% interval, in percentile points (the change minus 1.96 standard errors) |
| `ci_high` | upper end of the 95% interval, in percentile points (the change plus 1.96 standard errors) |
| `p` | two-sided P value of the change, from the normal distribution (none at decile 1, the reference) |

### `figure1/pair_tops.parquet`

160 rows. One row: one line of panels F and H at one decile of paper improbability.

Read by `notebooks/Figure1.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the number of five-year citations) or foundation citations (the number of five-year Foundation citations) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `top` | the top of the reference population: Top 25%, Top 10%, Top 5% or Top 1%, a percentile of at least 75, 90, 95 or 99 (citations: among all documents of the same field or technology sector and year; Foundation citations: among the documents of the same publication year and field (papers) or filing year and CPC section (patents) that were cited within five years) |
| `pairs` | pairs of the five-year window |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `rate_percent` | share of the pairs of the decile whose document is in that top, in percent (as observed: no model) |
| `ratio` | that share over the share in decile 1 |
| `se` | standard error of the ratio: the delta method on the two shares, their covariance clustered by paper and by patent |
| `ci_low` | lower end of its 95% interval (the ratio minus 1.96 standard errors) |
| `ci_high` | upper end of its 95% interval (the ratio plus 1.96 standard errors) |

## figure2

### `figure2/decile_contrasts.parquet`

80 rows. One row: one group of documents and one outcome: deciles 8-10 against deciles 1-3.

Read by `notebooks/Figure2.ipynb` and `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (the five-year citation percentile on a 0-1 scale: the rank of the document's five-year citation count among all OpenAlex works of its field and publication year, or among the patents of its WIPO technology sector and filing year, tied documents taking the lowest rank they share), foundation, extension or generalization (the rank on a 0-1 scale of that type's share among the document's five-year citations, within publication year and field or filing year and CPC section, tied documents taking their mean rank) |
| `group` | "all" (every document of the domain; for papers also those outside the ten fields the figure draws), one of ten scientific fields (papers) or a CPC section letter (patents) |
| `mean_deciles_1_3` | mean of the outcome over the documents of deciles 1-3 (0-1) |
| `mean_deciles_8_10` | mean of the outcome over the documents of deciles 8-10 (0-1) |
| `difference` | the second minus the first (x 100 = percentile points) |
| `se` | standard error of the difference (the documents taken as independent) |
| `z` | difference over its standard error |
| `p` | two-sided P value |
| `n_deciles_1_3` | documents in deciles 1-3 |
| `n_deciles_8_10` | documents in deciles 8-10 |
| `mean_decile_1` | mean of the outcome in decile 1 |
| `mean_decile_10` | mean of the outcome in decile 10 |

### `figure2/decile_profiles.parquet`

800 rows. One row: one improbability decile of one group of documents, for one outcome.

Read by `notebooks/Figure2.ipynb` and `notebooks/SI_S05_reception.ipynb` and `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (the five-year citation percentile on a 0-1 scale: the rank of the document's five-year citation count among all OpenAlex works of its field and publication year, or among the patents of its WIPO technology sector and filing year, tied documents taking the lowest rank they share), foundation, extension or generalization (the rank on a 0-1 scale of that type's share among the document's five-year citations, within publication year and field or filing year and CPC section, tied documents taking their mean rank) |
| `group` | "all" (every document of the domain; for papers also those outside the ten fields the figure draws), one of ten scientific fields (papers) or a CPC section letter (patents) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile with the outcome |
| `mean` | mean of the outcome among the documents of the decile (0-1; the axis "Mean percentile" of the figure) |
| `se` | its standard error (the documents taken as independent) |

### `figure2/example_abstracts.parquet`

287 rows. One row: one word or punctuation mark of the abstract of the paper or of the patent of Figure 2 A, in reading order.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper (Haluska, Whistler and Calfee, Pacing and Clinical Electrophysiology 1986) or patent (US 4,830,006) |
| `position` | position of the word in the abstract |
| `word` | the word, or a punctuation mark (31 of the 287 rows) |
| `nll` | negative log-likelihood (NLL) of the word under the model of the year before, summed over its WordPieces |
| `z` | the NLL standardized within the abstract, over all its rows (the punctuation marks among them) |
| `outlined` | True when z is at least 2 |

### `figure2/example_documents.parquet`

2 rows. One row: the paper or the patent of Figure 2 A: what the two lines under its header give.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `id` | OpenAlex work id of the paper, US patent number of the patent |
| `improbability` | improbability of the document among the documents of the pairs (SD within publication year and field, or filing year and CPC section) |
| `decile` | its decile among the paired documents of that cell (1 = most probable); the note under the header prints it as the decile "of its year and field" (or CPC Section) |
| `cell_documents` | paired documents of the cell: the papers of the pairs of its publication year and field, or the patents of the pairs of its filing year and CPC section |
| `citations_5` | citing papers (paper) or citing patents (patent) within five years |
| `citations_all` | the same to the end of the data |
| `foundation_share` | share of the citations to the patent that are of the Foundation type, to the end of the data (0-1; empty for the paper) |

### `figure2/example_headers.parquet`

7 rows. One row: one line of the header that panel A prints over the abstract of the paper or of the patent.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `line` | the line of the header, from the top |
| `left` | the words at the left of the line, from the bibliographic record of the document: the journal, the title and the authors of the paper; "United States Patent", the first inventor, the title and the filing date of the patent |
| `right` | the words at the right of the line (empty where the line has none): the month of publication of the paper; the number, the date of grant and the assignee of the patent |

### `figure2/example_standing.parquet`

3 rows. One row: the paper or the patent of Figure 2 A among the documents of one group and year.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `id` | OpenAlex work id of the paper, US patent number of the patent |
| `population` | the documents it is set among: the scored papers of its field and publication year (all, or those with at least one reference), or the utility patents of its CPC section and filing year |
| `group_documents` | documents of that population |
| `citations_all` | citing papers (paper) or citing patents (patent) of the document to the end of the data |
| `citations_all_rank` | its rank in the population by that number (1 = most cited; documents with more, plus one) |
| `group_median_citations_all` | median of that number in the population |
| `group_share_with_fewer` | share of the population with fewer citing documents (0-1) |

### `figure2/word_selection.parquet`

2 rows. One row: one step of the selection of the shared vocabulary.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `step` | the condition |
| `words` | words left |

### `figure2/words.parquet`

7,444 rows. One row: one word used at least once per million words in both corpora and written as a single WordPiece.

Read by `notebooks/Figure2.ipynb`.

| column | meaning |
| --- | --- |
| `word` | the word (lower case) |
| `uses_in_papers` | occurrences in the scored paper abstracts |
| `uses_in_patents` | occurrences in the patent abstracts of the same years |
| `improbable_use_rate_papers` | share of its occurrences in papers whose NLL is at least 2 SD above the mean of their abstract |
| `improbable_use_rate_patents` | the same in patents |
| `probable_in` | both, papers only, patents only or neither: where the rate is at or below the median rate of the domain |
| `example_rank` | 1-10 for the ten example words of its group (panel B lists two groups; panel K names ranks 1-5), else missing. The examples are a choice made for the figure, not the result of a rule this folder holds |
| `corner_example` | True for the five words named in the lower left corner of panel K: words probable in both domains, among those with the lowest rates in both (also a choice made for the figure) |

## figure3

### `figure3/improbability_histograms.parquet`

400 rows. One row: one bin of 0.1 SD of improbability, from -4 to 6 (improbability standardized within year and field or section over all scored documents of the domain).

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | pairs (the paired documents, one observation per pair) or all documents (every document of the domain with at least one reference) |
| `bin_low` | lower edge (SD) |
| `bin_high` | upper edge (SD) |
| `count` | observations in the bin; a value below -4 or above 6 is counted in the first or in the last bin, so the last bin (5.9 to 6.0) holds every observation above 5.9 |
| `density` | share of the observations per SD |

### `figure3/improbability_summary.parquet`

4 rows. One row: one domain and one population.

Read by `notebooks/Figure3.ipynb` and `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | pairs (the paired documents, one observation per pair) or all documents (every document of the domain with at least one reference) |
| `n` | observations |
| `mean` | mean improbability (SD); not 0 for all papers, because the standardization is over all scored papers and the population is those with a reference |
| `sd` | its standard deviation |

### `figure3/mirror_contrasts.parquet`

32 rows. One row: one line of panels C and D and one contrast between its ends.

Read by `notebooks/Figure1.ipynb` and `notebooks/Figure3.ipynb` and `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the five-year citation percentile of the document on a 0-1 scale: the rank of its five-year citation count among all OpenAlex works of its field and publication year, or among the patents of its WIPO technology sector and filing year), foundation, extension or generalization (the rank, 0-1, of that type's share among the document's five-year citations, among the documents of its publication year and field or filing year and CPC section that have at least one reference and were cited within five years) |
| `document` | paper or patent |
| `ordered_by` | paper or patent improbability |
| `contrast` | decile 10 minus decile 1 (the end labels of the figure) or deciles 8-10 minus deciles 1-3 |
| `difference` | on the 0-1 rank scale (x 100 = percentile points) |
| `se` | standard error, clustered by paper and by patent: the two one-way cluster covariances added and the pair-level one taken off, each multiplied by G/(G - 1) x (n - 1)/(n - k), with G clusters, n pairs and k estimated coefficients (the fixed effects among them) |
| `p` | two-sided P value, from the t distribution with one degree of freedom less than the smaller number of clusters |
| `pairs` | pairs of the sample |

### `figure3/mirror_linear_trends.parquet`

16 rows. One row: one line of panels C and D as a straight line: the outcome of the pairs regressed on the two deciles entered as numbers, with the fixed effects of the model of the figure (a regression on the pairs, not a line through the ten points of mirror_profiles).

Read by `notebooks/Figure3.ipynb` and `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the five-year citation percentile of the document on a 0-1 scale: the rank of its five-year citation count among all OpenAlex works of its field and publication year, or among the patents of its WIPO technology sector and filing year), foundation, extension or generalization (the rank, 0-1, of that type's share among the document's five-year citations, among the documents of its publication year and field or filing year and CPC section that have at least one reference and were cited within five years) |
| `document` | paper or patent |
| `ordered_by` | paper or patent improbability: the decile whose slope the row gives |
| `slope_per_decile` | change of the outcome (0-1) per decile |
| `se` | standard error of the slope, clustered by paper and by patent |
| `p` | two-sided P value |
| `change_decile_1_to_10` | nine times the slope |
| `se_change` | its standard error (nine times that of the slope) |
| `pairs` | pairs of the sample |

### `figure3/mirror_profiles.parquet`

160 rows. One row: one line of panels C and D at one decile.

Read by `notebooks/Figure1.ipynb` and `notebooks/Figure3.ipynb` and `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the five-year citation percentile of the document on a 0-1 scale: the rank of its five-year citation count among all OpenAlex works of its field and publication year, or among the patents of its WIPO technology sector and filing year), foundation, extension or generalization (the rank, 0-1, of that type's share among the document's five-year citations, among the documents of its publication year and field or filing year and CPC section that have at least one reference and were cited within five years) |
| `document` | whose outcome: the paper or the patent of the pair |
| `ordered_by` | whose improbability orders the pairs: paper (panel C) or patent (panel D) |
| `improbability_decile` | decile of that improbability among the paired documents |
| `mean_rank` | adjusted mean of the outcome at that decile (0-1) under the model of the figure: the outcome on indicators of the 100 cells of the two improbability deciles, with a fixed effect for each year-by-field cell of the paper and each filing-year-by-section cell of the patent; the adjusted means of the ten cells of the decile are averaged, each decile of the other document weighing the same |

### `figure3/pair_density.parquet`

1,296 rows. One row: one point of a 36 x 36 grid over the raw scores of the paper and of the patent of a pair (the central 99% of each).

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `paper_log_pseudo_perplexity` | log pseudo-perplexity of the paper's abstract under the model of papers (the raw score behind improbability) |
| `patent_log_pseudo_perplexity` | log pseudo-perplexity of the patent's abstract under the model of patents |
| `pairs_per_bin` | the height of the surface at that point: the pairs counted in the cell of the grid around it, smoothed over the neighbouring cells (a Gaussian filter with a standard deviation of one cell) and multiplied by four, so that it reads as pairs per bin of an 18 x 18 grid. The smoothing spreads a part of the pairs beyond the border of the grid, so the heights sum to a little less than four times the pairs drawn |

### `figure3/pair_selection.parquet`

7 rows. One row: one step of the selection of the pairs, each applied after the ones above it.

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `step` | the condition |
| `pairs` | pairs left |
| `papers` | distinct papers among them |
| `patents` | distinct patents among them |

### `figure3/pairs.parquet`

245,876 rows. One row: one patent-paper pair of the sample of panels C and D (both five-year windows closed, both documents cited).

Read by `notebooks/Figure3.ipynb` and `notebooks/SI_S01_data.ipynb` and `notebooks/SI_S06_pairs.ipynb` and `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `paper_id` | OpenAlex id of the paper |
| `patent_id` | USPTO number of the patent |
| `paper_year` | publication year |
| `paper_field` | OpenAlex field of the paper |
| `paper_improbability` | improbability of the paper (SD), standardized within publication year and field among the paired papers |
| `patent_filing_year` | filing year |
| `patent_cpc_section` | CPC section (letter) |
| `patent_improbability` | improbability of the patent (SD), standardized within filing year and CPC section among the paired patents |
| `paper_improbability_decile` | decile of paper_improbability among the paired papers of its publication year and field, 1 = most probable |
| `patent_improbability_decile` | decile of patent_improbability among the paired patents of its filing year and CPC section, 1 = most probable |
| `paper_citations` | the paper's five-year citation percentile on a 0-1 scale: the rank of its five-year citation count among all OpenAlex works of its field and publication year, tied documents taking the lowest rank they share |
| `paper_foundation` | rank (0-1) of the foundation share among the paper's five-year citations, among the documents of its publication year and field that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `paper_extension` | rank (0-1) of the extension share among the paper's five-year citations, among the documents of its publication year and field that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `paper_generalization` | rank (0-1) of the generalization share among the paper's five-year citations, among the documents of its publication year and field that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `patent_citations` | the patent's five-year citation percentile on a 0-1 scale: the rank of its five-year citation count among the patents of its WIPO technology sector and filing year, tied documents taking the lowest rank they share |
| `patent_foundation` | rank (0-1) of the foundation share among the patent's five-year citations, among the documents of its filing year and CPC section that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `patent_extension` | rank (0-1) of the extension share among the patent's five-year citations, among the documents of its filing year and CPC section that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `patent_generalization` | rank (0-1) of the generalization share among the patent's five-year citations, among the documents of its filing year and CPC section that have at least one reference and were cited within five years, tied documents taking their mean rank |
| `paper_training_year` | year of the training file in which the paper chain was trained on the paper: its publication year in the OpenAlex snapshot from which the training corpus was cut. paper_year is the publication year of the record with which the pairs were assembled, a later one; the two differ where OpenAlex moved the publication date in between. Missing when the training corpus does not hold the paper under its identifier |

### `figure3/ppp_citation_percentiles.parquet`

4 rows. One row: PPP or non-PPP documents of a domain.

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | PPP (documents of a patent-paper pair) or non-PPP |
| `n` | documents |
| `mean_percentile` | mean five-year citation percentile, 0-100: the mid-rank percentile of a document among the PPP and non-PPP documents of its publication year and field (papers) or filing year and CPC section (patents), so that all documents of a cell average 50. It is not the citation percentile of panels C and D and of Figure 2, which ranks among all works of the field or the patents of the technology sector |
| `mean_ci_low` | lower end of its 95% interval, 0-100 (t distribution, year-by-field or year-by-section clusters) |
| `mean_ci_high` | upper end, 0-100 |
| `mean_difference` | PPP minus non-PPP mean percentile, in percentile points (on the PPP row) |
| `mean_difference_ci_low` | lower end of its 95% interval, in percentile points (the clusters shared by the two groups) |
| `mean_difference_ci_high` | upper end, in percentile points |
| `mean_difference_p` | two-sided P of the difference (t, clusters - 1 degrees of freedom) |

### `figure3/ppp_citation_shares.parquet`

12 rows. One row: PPP or non-PPP documents of a domain, one citation type.

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | PPP or non-PPP |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `n` | documents with a citation within five years |
| `mean` | mean share of the type among a document's five-year citations (0-1) |
| `ci_low` | lower end of its 95% interval |
| `ci_high` | upper end |

### `figure3/ppp_share_tests.parquet`

6 rows. One row: one domain and one citation type: PPP minus non-PPP.

Read by `notebooks/Figure3.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `difference_points` | difference of the mean shares in percentage points |
| `se_points` | its standard error (clustered by year and field or section) |
| `p` | two-sided P value |

## figure4

### `figure4/citing_team_age_shares.parquet`

820 rows. One row: the citing teams of one median career age (years), 0 to 40, among the documents of one improbability decile (each document's share of its citing teams, averaged over the decile).

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent (the cited documents) |
| `improbability_decile` | decile of the cited document |
| `career_age` | median career age of the citing team, in years (the whole years: 15 holds medians from 15 up to 16) |
| `share_percent` | mean over the decile's documents of the share of a document's five-year citing teams with a known career age that have this median career age, in percent |

### `figure4/citing_team_age_shift.parquet`

82 rows. One row: citing teams of one median career age (years), 0 to 40; older citing teams are not in the table, so the differences of a domain need not sum to zero.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent (the cited documents) |
| `career_age` | median career age of the citing team, in years |
| `difference_points` | share of the citing teams at that age among documents of deciles 8-10 minus the share among deciles 1-3, in percentage points |

### `figure4/citing_team_stages.parquet`

60 rows. One row: the citing teams of the documents of one improbability decile, one career stage.

Read by `notebooks/Figure4.ipynb` and `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper (papers cited by papers) or patent (patents cited by patents) |
| `improbability_decile` | decile of the cited document |
| `career_stage` | early (median career age of the citing team up to 5 years), mid, or senior (20 years or more) |
| `share_percent` | percent of the citing teams (five-year citations) at that stage |

### `figure4/citing_team_tests.parquet`

8 rows. One row: one outcome of the citing teams regressed on the cited document's improbability.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent (the cited documents) |
| `outcome` | median career age of the citing teams, or the share of them at one career stage |
| `estimate` | change of the outcome per SD of improbability, within year and field or section |
| `se` | standard error, clustered by year and field or section |
| `p` | two-sided P value |
| `n` | cited documents |
| `clusters` | year-by-field or year-by-section cells |
| `unit` | unit of the estimate |

### `figure4/examiner_citations.parquet`

120 rows. One row: the patents of one group in one decile of their own improbability, one type of citation.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `group` | PPP patents, non-PPP patents citing papers, or other patents |
| `citation_type` | all types, or the type of the citation for the cited patent (foundation, extension, generalization) |
| `improbability_decile` | decile of the cited patent |
| `patents` | patents filed 2001-2020 in the group and decile, cited or not |
| `mean` | examiner-added citations per patent within five years of filing |
| `se` | its standard error |

### `figure4/examiner_share.parquet`

30 rows. One row: the patents of one group in one decile that received a citation of recorded source.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `group` | PPP patents, non-PPP patents citing papers, or other patents |
| `improbability_decile` | decile of the cited patent |
| `patents` | patents with at least one five-year citation whose source (examiner or applicant) is recorded |
| `citations` | their citations of recorded source |
| `share_percent` | percent of those citations added by examiners: the pooled share of the group and decile (all its examiner-added citations over all its citations of recorded source), not the mean of the patents' shares |
| `se` | its standard error |

### `figure4/examiner_share_paired_paper.parquet`

5 rows. One row: one coefficient of a model of the examiner-added share among PPP patents.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `model` | what the model holds: the patent's improbability, the paired paper's, both, or the paired paper's among patents with the same total number of citations of recorded source |
| `term` | patent improbability or paired paper improbability |
| `estimate` | percentage points of the examiner-added share (five years) per SD |
| `se` | standard error, clustered by filing year and CPC section |
| `p` | two-sided P value |
| `pairs` | pairs in the model (a patent's citations are split among its paired papers) |

### `figure4/examiner_slopes.parquet`

56 rows. One row: the slope of one group of patents, or the difference of two slopes.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `filing_years` | 2001-2020 (the figure) or 2001-2013 (the filing years whose five-year window is complete) |
| `citation_type` | all types, foundation, extension or generalization |
| `term` | a group of patents, or "A minus B" for the difference of the slopes of two groups |
| `estimate` | examiner-added citations per patent (five years) per SD of the patent's improbability, within filing year and CPC section |
| `se` | standard error, clustered by filing year and CPC section |
| `p` | two-sided P value |
| `n` | patents in the model |

### `figure4/team_contrasts.parquet`

16 rows. One row: one bracket of panels A-F: two groups of teams compared within year and field or section.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents or PPP documents |
| `attribute` | career age, team size or scientist-inventors |
| `contrast` | the two groups: early career (median age up to 5 years) or senior (20 or more) against mid career; the two largest size bins against sizes 1 and 2; three or more scientist-inventors against one or two (teams with at least one) |
| `estimate` | difference of mean improbability (SD) between the two groups, from a regression with a fixed effect for each year-by-field or year-by-section cell (for career age and scientist-inventors, on the improbability with the team's size held fixed); it is not the difference of the bin means that the panels plot, which compare documents across cells |
| `se` | standard error, clustered by year and field or section |
| `p` | two-sided P value |
| `n` | documents in the regression: for career age every document of the population (early-career and senior teams are compared with mid-career teams in one model), for team size the documents of the four bins compared, for scientist-inventors the teams with at least one |
| `n_first_group` | documents of the group named first |

### `figure4/team_improbability.parquet`

92 rows. One row: the documents of one domain whose team falls in one bin of one attribute.

Read by `notebooks/Figure4.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents or PPP documents |
| `attribute` | career age (median of the team, years since first publication or patent), team size, or scientist-inventors (members who both publish and patent) |
| `bin` | career age: lower edge of a three-year bin (30 = 30 or more); team size: members (10 = 10 or more for papers, 6 = 6 or more for patents); scientist-inventors: their number, among the teams with at least one (4 = 4 or more) |
| `n` | documents |
| `mean` | mean improbability (SD) of the documents of the bin, after centring: the mean of the document's year-by-field or year-by-section cell is subtracted and the mean of the population is added back, so the bins of a population average its mean (not zero); for career age and scientist-inventors the mean of the team's size is removed in the same way (the team's size held fixed) |
| `se` | its standard error (the documents taken as independent) |

## si/s01_data

### `si/s01_data/abstract_service_by_cohort.parquet`

41 rows. One row: one publication cohort: the papers with a score and, among them, the records of the abstract service.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `cohort` | publication year |
| `papers_with_a_score` | papers of the cohort that the paper chain scored, before any exclusion |
| `abstract_service_records` | of them, records of the abstract service (set aside before any sample is drawn) |

### `si/s01_data/citation_rank_contrasts.parquet`

66 rows. One row: the papers of one group under one five-year count: improbability deciles 8-10 against 1-3.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `citation_count` | which five-year count ranks the papers, and over which papers the row is taken: "this study" (the citation percentile of the main figures, ranked over all OpenAlex works of the field and year; all papers of Figure 2C); "this study, papers SciSciNet holds" (the same percentile, over the papers SciSciNet v2 holds); "this study, ranked over SciSciNet's works" (the count of this study ranked again over the works SciSciNet holds; the same papers); "SciSciNet v2" (its count, ranked over the works it holds; the same papers); and, on the cohorts before 2020 only, whose five-year window SciSciNet observes in full, "this study, held, cohorts before 2020" (the percentile of the main figures over the papers SciSciNet holds) and "SciSciNet v2, cohorts before 2020" |
| `group` | "all" or one of the ten fields of Figure 2, which group eleven of the OpenAlex fields (Materials and Methods); they are not the 26 OpenAlex fields of paired_documents_by_field |
| `mean_low` | mean citation percentile (0-1) over deciles 1-3 |
| `mean_high` | mean over deciles 8-10 |
| `difference` | mean_high minus mean_low |
| `se` | standard error of the difference |
| `p` | two-sided P value |
| `n_low` | papers in deciles 1-3 |
| `n_high` | papers in deciles 8-10 |

### `si/s01_data/citation_rank_profiles.parquet`

660 rows. One row: one improbability decile of the papers of one group, under one five-year count.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `citation_count` | which five-year count ranks the papers, and over which papers the row is taken: "this study" (the citation percentile of the main figures, ranked over all OpenAlex works of the field and year; all papers of Figure 2C); "this study, papers SciSciNet holds" (the same percentile, over the papers SciSciNet v2 holds); "this study, ranked over SciSciNet's works" (the count of this study ranked again over the works SciSciNet holds; the same papers); "SciSciNet v2" (its count, ranked over the works it holds; the same papers); and, on the cohorts before 2020 only, whose five-year window SciSciNet observes in full, "this study, held, cohorts before 2020" (the percentile of the main figures over the papers SciSciNet holds) and "SciSciNet v2, cohorts before 2020" |
| `group` | "all" or one of the ten fields of Figure 2, which group eleven of the OpenAlex fields (Materials and Methods); they are not the 26 OpenAlex fields of paired_documents_by_field |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | papers of the decile |
| `mean` | mean five-year citation percentile (0-1) |
| `se` | standard error |

### `si/s01_data/citation_results_two_counts.parquet`

20 rows. One row: one citation result of the main figures that concerns papers, with the count of this study and with SciSciNet's.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the panel of the main figures |
| `result` | the result: for Figure 2C, the mean five-year citation percentile of improbability deciles 8-10 minus that of deciles 1-3 (all papers; the cohorts before 2020, whose window SciSciNet observes in full, on the papers it holds; each of the ten fields); for Figure 3B, the mean percentile of the papers in a patent-paper pair (PPP) and of the others; for Figure 3C, D, the paper's citation rank along the paper's or the patent's improbability: the linear change from decile 1 to 10 (nine times the slope on the decile), deciles 8-10 minus 1-3 of the adjusted line, and the linear change on the pairs whose two five-year windows are closed whether or not the documents were cited ("cited or not") |
| `unit` | percentile points (differences of the rank, times 100) or percentile (the mean percentiles of Figure 3B): these two columns are not on the 0-1 scale |
| `ours` | the estimate with the count of this study, on all documents of the figure (the row of the cohorts before 2020: on the papers SciSciNet holds) |
| `ours_stars` | its significance: * P < 0.05, ** P < 0.01, *** P < 0.001 (empty for the mean percentiles of Figure 3B) |
| `sciscinet` | the estimate with SciSciNet's count, over the documents it holds |
| `sciscinet_stars` | its significance: * P < 0.05, ** P < 0.01, *** P < 0.001 (empty for the mean percentiles of Figure 3B) |

### `si/s01_data/count_coverage_by_cohort.parquet`

42 rows. One row: one publication cohort of the papers of Figure 2C; the last row is all cohorts.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `cohort` | publication year, or "all" |
| `papers` | papers of Figure 2C in the cohort |
| `share_held` | share of them that SciSciNet v2 holds (0-1) |
| `share_same_year` | of the papers held, the share with the same publication year in SciSciNet |
| `share_equal_count` | of the papers held, the share whose two five-year counts are equal |
| `share_within_one` | of the papers held, the share whose two counts differ by at most one citation |
| `rho_counts` | Spearman's correlation of the two counts |
| `mean_count_ours` | mean five-year count of this study over the papers held |
| `mean_count_sciscinet` | mean of SciSciNet's five-year count over the same papers |
| `share_uncited_ours` | share of the papers held without a citation in the count of this study |
| `share_uncited_sciscinet` | the same in SciSciNet's count |
| `rho_percentiles` | Spearman's correlation of the citation percentiles built from the two counts |
| `mean_absolute_difference_points` | mean absolute difference of the two percentiles, in percentile points |

### `si/s01_data/count_difference.parquet`

18 rows. One row: one value of SciSciNet's five-year count minus the count of this study, for one group of cohorts.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `cohorts` | "through 2019" (the cohorts whose window SciSciNet observes in full) or "2020" |
| `sciscinet_minus_ours` | the difference in citations; -4 stands for -4 or less and 4 for 4 or more |
| `percent_of_papers` | percent of the papers held with that difference |

### `si/s01_data/count_histogram.parquet`

1,141 rows. One row: one cell of the joint distribution of the two five-year counts that holds at least one paper.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `our_count_from` | lower edge of the cell of the study's five-year count: one cell per count from 0 to 9 (-0.5 to 0.5 holds the papers without a citation), one cell for 10 to 12, then cells of equal width on the logarithmic scale of the count |
| `our_count_to` | upper edge of that cell |
| `sciscinet_count_from` | lower edge of the cell of the SciSciNet's five-year count: one cell per count from 0 to 9 (-0.5 to 0.5 holds the papers without a citation), one cell for 10 to 12, then cells of equal width on the logarithmic scale of the count |
| `sciscinet_count_to` | upper edge of that cell |
| `papers` | papers of Figure 2C that SciSciNet holds with both counts in the cell |

### `si/s01_data/example_pairs.parquet`

8 rows. One row: one of the eight example pairs, two from each corner of the joint distribution of the two improbabilities (without the abstracts).

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `corner` | the corner: each improbability in deciles 1-2 (probable) or 9-10 (improbable) |
| `paper_id` | OpenAlex work id |
| `journal` | journal of the paper (empty when OpenAlex names none) |
| `publication_year` | publication year of the paper |
| `field` | the paper's field (OpenAlex) |
| `paper_improbability` | the paper's improbability among the papers of the pairs (SD within publication year and field), as in the pair table of Figure 3 |
| `paper_improbability_decile` | its decile within that cell (1 = most probable) |
| `paper_citation_percentile` | five-year citation percentile of the paper among all OpenAlex works of its field and year (0-1) |
| `patent_id` | US patent number |
| `assignee` | first assignee |
| `filing_year` | filing year of the patent |
| `cpc_section` | CPC section letter |
| `patent_improbability` | the patent's improbability among the patents of the pairs (SD within filing year and CPC section), as in the pair table of Figure 3 |
| `patent_improbability_decile` | its decile within that cell |
| `patent_citation_percentile` | five-year citation percentile of the patent on the filing clock (0-1) |

### `si/s01_data/measure_agreement.parquet`

7 rows. One row: one measure that both this study and SciSciNet v2 compute for the papers of Figure 2.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `measure` | the measure |
| `papers` | papers with the measure in both sources |
| `rho` | Spearman's correlation of the two versions, both ranked within publication year x field |
| `share_equal` | share of the papers with the same value (counts only) |
| `share_within_one` | share within one of each other (counts only) |
| `share_same_sign` | share of the papers on the same side of zero (signed indices only) |
| `median_ours` | median of the version of this study |
| `median_sciscinet` | median of SciSciNet's version |

### `si/s01_data/pair_line_slopes.parquet`

16 rows. One row: one line of Figure 3C, D for the paper's citations as a straight line, under one five-year count and on one sample of pairs.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `pair_sample` | the pairs: "both documents cited (Figure 3C, D)" (the sample of Figure 3C, D) or "both windows closed, cited or not" (the pairs whose two five-year windows are closed, without the requirement that both documents were cited) |
| `citation_count` | which five-year count ranks the paper: "this study" (all pairs of the sample), "this study, papers SciSciNet holds", "this study, ranked over SciSciNet's works" or "SciSciNet v2" (the last three on the pairs whose paper SciSciNet holds) |
| `ordered_by` | paper or patent improbability |
| `slope_per_decile` | coefficient of that improbability's decile, entered as a number from 1 to 10, in the regression of the paper's citation rank (0-1) on the two deciles over the pairs, with both cohort cells held fixed (not a line fitted to the ten adjusted means) |
| `se` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |
| `change_decile_1_to_10` | nine times the slope |
| `se_change` | its standard error |
| `pairs` | pairs of the sample |

### `si/s01_data/pair_lines.parquet`

40 rows. One row: one line of Figure 3C, D for the paper's citations at one decile, under one five-year count.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `citation_count` | "this study" (the line of Figure 3C, D, on its 245,876 pairs) or "SciSciNet v2" (its count, over the pairs whose paper it holds) |
| `ordered_by` | whose improbability orders the pairs: paper (Figure 3C) or patent (Figure 3D) |
| `improbability_decile` | decile of that improbability among the paired documents |
| `mean_rank` | adjusted mean of the paper's five-year citation rank (0-1) at that decile (the other document's decile and both cohort cells held fixed) |

### `si/s01_data/pair_sample_steps.parquet`

8 rows. One row: one condition on the way from the pairs of the main text to the sample of Figure 3C, D; each row adds a condition to the row above.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `condition` | the condition added (the last row: the pairs of the sample whose patent has a complete five-year window) |
| `pairs` | pairs |
| `papers` | distinct papers of these pairs |
| `patents` | distinct patents of these pairs |

### `si/s01_data/pair_table.parquet`

2 rows. One row: the patent-paper pairs before the sample of the main text is drawn.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `pairs_of` | which pairs: the pairs of the linked table (Reliance on Science) whose paper is not a record of the abstract service, or, of those, the pairs with a score on both sides whose paper was published and whose patent was filed in 1980-2020 |
| `pairs` | pairs |
| `papers` | distinct papers of these pairs |
| `patents` | distinct patents of these pairs |

### `si/s01_data/pair_text_similarity.parquet`

2 rows. One row: a random sample of pairs: how close the abstract of the paper is to the abstract of its patent (TF-IDF cosine).

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the pairs sampled. A paired paper has two abstracts on file: the one that comes with the list of pairs and the one of the training corpus of the paper chain. The first row samples the pairs for which the two are the same text, the second those for which they differ |
| `pairs` | pairs sampled |
| `cosine_between_versions` | median cosine between the paper's two abstracts (1 when they are the same text) |
| `cosine_with_paired_patent` | mean cosine between the paper's abstract (the one that comes with the list of pairs) and the abstract of its patent |
| `cosine_corpus_version_with_patent` | the same with the paper's abstract of the training corpus |
| `cosine_with_unrelated_patents` | mean cosine with the patent abstracts of other sampled pairs |
| `share_under_half_as_long` | share of the pairs whose first abstract of the paper is less than half as long as the one of the training corpus |

### `si/s01_data/paired_documents_by_field.parquet`

68 rows. One row: the documents of one field (papers) or one CPC section (patents), all of them or the paired ones.

Read by `notebooks/SI_S01_data.ipynb` and `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `documents` | "all" (the scored documents of Figure 2 with a reference) or "paired" (those in a patent-paper pair) |
| `field_or_section` | the paper's OpenAlex field (26 fields) or the patent's CPC section letter |
| `n` | documents |
| `share` | share of the documents of that kind in the domain (0-1) |
| `mean_improbability` | mean improbability (SD within year and field, or filing year and CPC section, over all scored documents) |
| `se` | standard error of the mean |

### `si/s01_data/panel_observations.parquet`

49 rows. One row: one count behind a panel, or a group of panels, of a main figure or of the first figure of section S4.

Read by `notebooks/Figure3.ipynb` and `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the figure: a main figure, or the first figure of section S4 (the pace at which citations accumulate) under its number in the Supplementary Materials |
| `panels` | its panel or panels |
| `observations` | what is counted |
| `count` | the count |

### `si/s01_data/source_counts.parquet`

7 rows. One row: one count of the records of a source, as the table of sources and the text of the section quote them.

Read by `notebooks/SI_S01_data.ipynb`.

| column | meaning |
| --- | --- |
| `source` | the source: Reliance on Science (the patent-paper pairs), the scientist-inventor links, or OpenAlex |
| `records` | what is counted; the abstract service reprints abstracts of chemistry papers published elsewhere, under two journal names |
| `count` | the count |

## si/s02_improbability

### `si/s02_improbability/documents_by_unreadable_pieces.parquet`

10 rows. One row: the documents of one domain with a given number of pieces the tokenizer could not read.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `unreadable_pieces` | number of pieces of the abstract that the tokenizer could not read (0, 1, 2-3, 4-9, 10 or more) |
| `documents` | documents of Figure 2 with that number |
| `share` | their share of the documents of the domain (0-1) |
| `mean_improbability` | their mean improbability |
| `share_in_decile_10` | share of them in the tenth decile (0-1) |
| `share_of_decile_10` | their share of the tenth decile (0-1) |

### `si/s02_improbability/figure2_contrasts_net_of_text.parquet`

24 rows. One row: one pooled contrast of Figure 2 (deciles 8-10 against 1-3 of one outcome in one domain) under one way of forming the deciles.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (five-year citation percentile), foundation, extension or generalization (percentile of the share of that type among the five-year citations) |
| `deciles_of` | what the deciles are cut on, within the cell: improbability (Figure 2), improbability net of the text features (its residual from the regression on length, vocabulary and characters), or improbability on the documents without an unreadable piece |
| `mean_low` | mean of the outcome (0-1) over deciles 1-3 |
| `mean_high` | mean over deciles 8-10 |
| `difference` | mean_high minus mean_low |
| `se` | standard error of the difference |
| `p` | two-sided P value |
| `n_low` | documents in deciles 1-3 |
| `n_high` | documents in deciles 8-10 |

### `si/s02_improbability/laureate_papers.parquet`

8 rows. One row: one group of papers that SciSciNet v2 links to Nobel laureates and one measure: its mean against zero, the mean of the cells.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `papers_of` | the papers, among those of Figure 2: the laureates' prize-winning papers (all records; those dated through 2016, the last prize the laureate records cover; those of the cohort of 2000) or the laureates' other papers |
| `measure` | improbability (SD within publication year and field), or improbability less the mean of the papers of the same journal, year and field (journals with at least 20 such papers) |
| `papers` | papers with the measure |
| `mean` | mean of the measure |
| `se` | standard error |
| `median` | its median |
| `p` | two-sided P value of the one-sample t test of the mean against zero |
| `share_in_deciles_8_10` | share of the papers in improbability deciles 8-10 (0-1; improbability rows only) |
| `share_in_deciles_1_3` | share in deciles 1-3 |
| `mean_citation_percentile` | mean five-year citation percentile of the papers (0-1; improbability rows only) |

### `si/s02_improbability/paper_document_types_2000.parquet`

13 rows. One row: one OpenAlex document type among the records of the paper corpus of 2000.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `document_type` | the type OpenAlex gives the work |
| `records` | records of that type in the training file of 2000 |

### `si/s02_improbability/primary_chains.parquet`

2 rows. One row: one of the two primary chains on its training clock: the break of the adjusted score when the document's own cohort enters training.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `chain` | OA_BERT (PaperBERT, cohorts by publication year) or Pat_BERT_filing (PatentBERT, cohorts by filing year) |
| `clock` | the document's year used for the distance |
| `jump` | gap of the adjusted score at distance 0 between two straight lines, one fitted to the distances -8 to -1 and one to the distances 0 to 8 (log pseudo-perplexity) |
| `slope_before` | slope of the line before 0, per year |
| `slope_after` | slope of the line from 0 on, per year |
| `pseudo_perplexity_change_percent` | the jump as a relative change of the pseudo-perplexity, 100 (exp(jump) - 1) |
| `jump_in_sd_analysed` | the jump divided by the standard deviation of log pseudo-perplexity in the population the paper analyses |
| `correlation_with_checkpoint_year` | correlation, over checkpoint years, of the mean document-centred log pseudo-perplexity with the checkpoint year |

### `si/s02_improbability/raw_pppl_by_cell.parquet`

1,394 rows. One row: one cell of the standardization (year x field, filing year x CPC section): the distribution of log PPPL.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `year` | publication year (papers) or filing year (patents) |
| `group` | first level-0 field (papers) or CPC section letter (patents) |
| `documents` | documents of the standardization: the scored documents of 1980-2020 without placeholder abstracts, abstracts shared by many documents (boilerplate) and the records of the abstract service |
| `mean_log_pppl` | mean of the natural logarithm of PPPL |
| `sd_log_pppl` | its standard deviation (sample) |
| `log_pppl_p10` | 10th percentile of log PPPL |
| `log_pppl_p25` | 25th percentile of log PPPL |
| `log_pppl_p50` | 50th percentile of log PPPL |
| `log_pppl_p75` | 75th percentile of log PPPL |
| `log_pppl_p90` | 90th percentile of log PPPL |

### `si/s02_improbability/raw_pppl_by_cohort.parquet`

82 rows. One row: one cohort (publication year of papers, filing year of patents): the distribution of log PPPL over every field or section.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `year` | publication year (papers) or filing year (patents) |
| `documents` | documents of the standardization: the scored documents of 1980-2020 without placeholder abstracts, abstracts shared by many documents (boilerplate) and the records of the abstract service |
| `mean_log_pppl` | mean of the natural logarithm of PPPL |
| `sd_log_pppl` | its standard deviation (sample) |
| `log_pppl_p10` | 10th percentile of log PPPL |
| `log_pppl_p25` | 25th percentile of log PPPL |
| `log_pppl_p50` | 50th percentile of log PPPL |
| `log_pppl_p75` | 75th percentile of log PPPL |
| `log_pppl_p90` | 90th percentile of log PPPL |

### `si/s02_improbability/raw_pppl_by_group.parquet`

34 rows. One row: one field (papers) or CPC section (patents): the distribution of log PPPL over every cohort.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | first level-0 field (papers) or CPC section letter (patents) |
| `documents` | documents of the standardization: the scored documents of 1980-2020 without placeholder abstracts, abstracts shared by many documents (boilerplate) and the records of the abstract service |
| `mean_log_pppl` | mean of the natural logarithm of PPPL |
| `sd_log_pppl` | its standard deviation (sample) |
| `log_pppl_p10` | 10th percentile of log PPPL |
| `log_pppl_p25` | 25th percentile of log PPPL |
| `log_pppl_p50` | 50th percentile of log PPPL |
| `log_pppl_p75` | 75th percentile of log PPPL |
| `log_pppl_p90` | 90th percentile of log PPPL |

### `si/s02_improbability/raw_pppl_histograms.parquet`

4,079 rows. One row: one field (papers) or CPC section (patents) and one bin of log PPPL: how many of its documents fall in it.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | first level-0 field (papers) or CPC section letter (patents) |
| `bin` | the bin's number (120 equal bins between the domain's 0.1st and 99.9th percentiles) |
| `log_pppl_from` | the bin's lower edge (log PPPL) |
| `log_pppl_to` | its upper edge |
| `documents` | documents of the group in the bin |
| `share_of_group` | their share of the group's documents (0-1) |

### `si/s02_improbability/raw_pppl_top_decile.parquet`

464 rows. One row: one domain, one score, and one field (section) or cohort: its documents in the top decile of the score against its share of all documents.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `score` | raw log PPPL pooled over the cells, or its z within the cohort only, within the field or section only, or within the cell (improbability) |
| `dimension` | "field or Section" or "cohort": what the rows are |
| `group_or_cohort` | the field, CPC section letter or year |
| `documents` | documents of the group or cohort |
| `in_top_decile` | of them, in the top decile of the score (at or above its 90th percentile over every document of the domain) |
| `cut` | the 90th percentile of the score |
| `share_of_documents` | the group's share of the domain's documents (0-1) |
| `share_of_top_decile` | its share of the top decile (0-1) |
| `ratio` | share of the top decile over share of the documents (1: as many as its size) |

### `si/s02_improbability/raw_pppl_variance.parquet`

6 rows. One row: one domain and one partition: the share of the variance of log PPPL between its groups.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `between` | fields or Sections, cohorts, or cells (year x field or section) |
| `share` | between-group sum of squares over the total sum of squares of log PPPL (0-1) |

### `si/s02_improbability/text_features_explained_variance.parquet`

22 rows. One row: one domain and one set of features of an abstract: the share of the variance of improbability within cells that goes with them.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `features` | the features: length (the logarithm of the number of WordPieces), vocabulary (WordPieces per word and the share of rare pieces), characters (the shares of pieces with a digit, of symbol pieces and of pieces the tokenizer could not read), "text features" (the three together), references (the logarithm of one plus the number of references), venue (the journal of a paper, the CPC subclass of a patent), and their combinations; two rows repeat the text features on the documents with a venue and on the documents without an unreadable piece |
| `documents` | documents in the regression (those of Figure 2 with a reference and a decile that have the features) |
| `share_of_variance` | R2 of the regression of improbability on the features, every variable taken as its deviation from the mean of the cell (publication year x field, filing year x CPC section); with the venue, the means of the venues within the cell count as explained (0-1) |
| `adjusted_share` | the same adjusted for the number of groups and coefficients |
| `groups` | groups whose means are taken out: the cells, or with the venue the venues within cells |

### `si/s02_improbability/training_corpus_by_year.parquet`

150 rows. One row: one year of one training corpus: the abstracts that the checkpoint of that year is trained on.

Read by `notebooks/SI_S02_improbability.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `clock` | the event that dates a document in the corpus: publication (papers), filing (patents, the primary chain) or grant (patents, the alternative chain) |
| `year` | year of that event |
| `records` | abstracts in the annual training file |
| `placeholder_abstracts` | of them, abstracts that are a placeholder text (such as "no abstract available") |
| `records_with_openalex_id` | papers only: records to which an OpenAlex work id could be attached by title and year (empty for patents) |

## si/s03_other_measures

### `si/s03_other_measures/improbability_correlations.parquet`

31 rows. One row: one measure of one domain, built in this study or taken from SciSciNet v2 or from Kogan et al..

Read by `notebooks/SI_S03_other_measures.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `family` | what the measure describes (citation impact, citation context, disruption, novelty, delayed recognition, team, document, links outside science) |
| `measure` | the measure set against improbability (five-year citations, the share of each citation type among the citers, the CD index, pair z-scores, the sleeping-beauty coefficient, team size, references, abstract length, links outside science) |
| `source` | "this study" (computed here from OpenAlex and PatentsView), "SciSciNet v2" (the number of institutions and the links outside science, papers only) or "Kogan et al." (the stock-market value of the patents of listed firms) |
| `documents` | documents of the population of Figure 2 that have the measure (for five-year citations, the count: every document has one, while the citation percentile that Figure 2 draws is missing for one patent) |
| `rho` | Spearman's correlation of improbability with the measure, both ranked within publication year x field (papers) or filing year x CPC section (patents) |
| `rho_squared` | its square: the share of the variance of one rank that goes with the other (0-1) |
| `rho_lowest_year` | the smallest correlation within one cohort year (years with at least 1,000 documents) |
| `rho_highest_year` | the largest correlation within one cohort year |
| `cohort_years` | cohort years with at least 1,000 documents |
| `cohort_years_same_sign` | of them, the years whose correlation has the sign of the pooled one |

### `si/s03_other_measures/improbability_correlations_by_year.parquet`

1,271 rows. One row: one measure of one domain in one cohort year.

Read by `notebooks/SI_S03_other_measures.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `measure` | the measure set against improbability (five-year citations, the share of each citation type among the citers, the CD index, pair z-scores, the sleeping-beauty coefficient, team size, references, abstract length, links outside science) |
| `source` | "this study", "SciSciNet v2" or "Kogan et al." |
| `year` | publication year (papers) or filing year (patents) |
| `documents` | documents of the year that have the measure |
| `rho` | Spearman's correlation of improbability with the measure within the fields or sections of that year |

### `si/s03_other_measures/measure_correlations.parquet`

200 rows. One row: a pair of measures in one domain (every ordered pair of ten measures, improbability first).

Read by `notebooks/SI_S03_other_measures.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `first_measure` | one of ten measures built in this study, under its name in improbability_correlations: improbability, five-year citations, the three citation-type shares, the CD index, the median pair z-score (journal pairs for papers, CPC pairs for patents), the sleeping-beauty coefficient, the number of authors or inventors, the number of references |
| `second_measure` | the other measure of the pair |
| `rho` | Spearman's correlation within year x field or filing year x CPC section, over the documents that have both (1 on the diagonal) |
| `documents` | documents that have both measures |

### `si/s03_other_measures/novelty_and_disruption_contrasts.parquet`

100 rows. One row: one group of documents for one measure: improbability deciles 8-10 against 1-3.

Read by `notebooks/SI_S03_other_measures.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `measure` | what is followed across the deciles: the median, 10th percentile or minimum of a document's pair z-scores (journal pairs among a paper's references; CPC subclass pairs of a patent), each as the document's percentile within its cell; the five-year CD index, as its value or as its percentile within the cell |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `mean_low` | mean over deciles 1-3 |
| `mean_high` | mean over deciles 8-10 |
| `difference` | mean_high minus mean_low |
| `se` | standard error of the difference |
| `p` | two-sided P value |
| `n_low` | documents in deciles 1-3 |
| `n_high` | documents in deciles 8-10 |

### `si/s03_other_measures/novelty_and_disruption_profiles.parquet`

1,000 rows. One row: one improbability decile of one group of documents for one measure.

Read by `notebooks/SI_S03_other_measures.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `measure` | what is followed across the deciles: the median, 10th percentile or minimum of a document's pair z-scores (journal pairs among a paper's references; CPC subclass pairs of a patent), each as the document's percentile within its cell; the five-year CD index, as its value or as its percentile within the cell |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile that have the measure |
| `mean` | mean of the measure in the decile (percentiles on the 0-1 scale) |
| `se` | standard error |

## si/s04_timing

### `si/s04_timing/application_only_links.parquet`

4 rows. One row: one period of citing years in the same sample: the links found only among the citations of the citing patent's published application.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citing_years` | filing years of the citing patents: to 2000, 2001-2008, 2009-2018, or 2001-2018 (the two later periods together) |
| `citations` | citations of the sample that arrive in the period, three to seven years after the cited patent was filed |
| `application_only_share_of_links` | share of the citing patents' links to earlier citers that are application-only links (not computed for 2001-2018) |
| `examiner_share` | share of the application-only links whose PatentsView category is "cited by examiner" or empty, among the links with a category (the others: "cited by applicant" or "cited by other"; links without a category record are left out) |
| `own_assignee_share` | share of the application-only links that lead to a patent of the citing patent's own first assignee |

### `si/s04_timing/arrival_paths.parquet`

1,722 rows. One row: one curve at one year since publication (papers) or filing (patents).

Read by `notebooks/SI_S04_timing.ipynb` and `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization; "all citations", the three together; or "citation record" (group "all" only), the citing documents that the citation record counts year by year, which the small panel of all citations in panel B draws: for papers the same as all citations, for patents a count that holds a few citations fewer |
| `group` | "all", a scientific field (papers) or a CPC section letter (patents) |
| `year` | years since publication or filing, 0-20 |
| `cumulative_share` | share of the group's 20-year citations of that type received by that year |

### `si/s04_timing/clock_paths.parquet`

336 rows. One row: one arrival curve of patents at one year, on one clock.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `clock` | the date that starts a patent's clock and dates its citing patents: filing (the main analysis), grant, public (the first publication of the patent: its published application, or its grant when there is none), or grant with the citations among granted patents only |
| `citation_type` | foundation, extension or generalization, or "all citations", the three together |
| `n` | patents with a citation of the type within twenty years on that clock |
| `year` | years since the clock's start, 0-20 |
| `cumulative_share` | share of the twenty-year citations of that type received by that year |

### `si/s04_timing/cohort_citation_shares.parquet`

204 rows. One row: one domain, cohort and citation type: its share of the citations received within five years.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `cohort` | publication year (papers) or filing year (patents), 1980-2013 (the last filing cohort whose five-year window is complete) |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `share` | the type's share of the citations the cohort's documents received within five years, pooled over the documents (0-1) |

### `si/s04_timing/curvature.parquet`

54 rows. One row: one field or CPC section and one citation type.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `group` | a scientific field (papers) or a CPC section letter (patents) |
| `documents` | documents of the field or section in the 20-year sample |
| `gamma` | curvature exponent of the group's arrival curve (1 = constant rate; below 1 early, above 1 late) |

### `si/s04_timing/curvature_cpc_classes.parquet`

339 rows. One row: one CPC class of the patents and one citation type.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `parent` | the CPC section letter of the class |
| `group` | a CPC class (the first three characters of the primary code, such as H04) |
| `documents` | patents of the class in the 20-year sample, cited or not |
| `cited_documents` | those with at least one citation of the type within 20 years (a class is kept for a type when they are at least 1,000) |
| `gamma` | curvature exponent of the class's arrival curve (1 = constant pace) |

### `si/s04_timing/curvature_subgroups.parquet`

1,485 rows. One row: one OpenAlex subfield (papers) or CPC subclass (patents) and one citation type.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `parent` | the scientific field (papers) or CPC section letter (patents) of the group's documents; a group is a field and a subfield together (three subfield names occur under two fields) |
| `group` | an OpenAlex subfield (the subfield of the paper's primary topic) or a CPC subclass (first four characters of the primary code, such as H04N) |
| `documents` | documents of the group in the 20-year sample, cited or not |
| `cited_documents` | those with at least one citation of the type within 20 years (a group is kept for a type when they are at least 1,000) |
| `gamma` | curvature exponent of the group's arrival curve (1 = constant pace); the curves of the subgroups are not among the tables |

### `si/s04_timing/curvature_topics_groups.parquet`

7,041 rows. One row: one OpenAlex topic (papers) or CPC main group (patents) and one citation type.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `parent` | the field (papers) or CPC section letter (patents) the group belongs to |
| `group` | an OpenAlex topic (the paper's primary topic) or a CPC main group (the primary code before the slash, such as H04N21) |
| `documents` | documents of the group in the 20-year sample, cited or not |
| `cited_documents` | those with at least one citation of the type within 20 years (a group is kept for a type when they are at least 1,000) |
| `gamma` | curvature exponent of the group's arrival curve (1 = constant pace) |

### `si/s04_timing/early_arrival_by_citation_minimum.parquet`

48 rows. One row: one arrival curve of the twenty-year sample under one weighting.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization, or "all citations", the three together |
| `weighting` | pooled (the citations of all documents together, as in Figure S12) or mean of documents (each document's own curve, averaged) |
| `minimum_citations` | mean of documents: the documents with at least this many citations of the type within twenty years; pooled: 0 |
| `n` | documents behind the curve |
| `early_arrival` | mean height of the cumulative arrival curve above the straight line of a constant rate (D): larger means earlier |
| `share_by_year_10` | share of the twenty-year citations received by year ten |

### `si/s04_timing/field_traits.parquet`

18 rows. One row: one scientific field or CPC section of the twenty-year sample of Figure S12.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | a scientific field (papers) or a CPC section letter (patents) |
| `documents` | documents of the field or section with at least one reference, cited or not (N) |
| `mean_references` | mean number of references per document |
| `median_abstract_tokens` | median length of the abstract in tokens of the domain's own tokenizer, among the documents of the group with a scored abstract |
| `citations_per_document` | twenty-year citations that the group's documents receive, from any document, per document (L / N) |
| `citations_per_possible_pair` | the same citations per possible pair of the group's documents, L / (N (N - 1)); it can exceed 1 in a very small group |
| `local_closure` | share of the twenty-year citations that are foundation or extension |

### `si/s04_timing/filing_characteristics_at_cutoffs.parquet`

180 rows. One row: one characteristic of the patents at one cutoff in the filing date, under one specification.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `characteristic` | a characteristic of the patent that uses no citation (abstract length, claims, figures, inventors, assignees, CPC codes, combination novelty) |
| `cutoff` | the filing date at which the jump is estimated: 29 November 2000 (applications filed from that day are published at eighteen months) or 29 November of another year |
| `placebo` | True for the dates of the other years |
| `specification` | the patents filed within 12 months of the cutoff (the main specification); for 29 November 2000 also within 24 months, without the 31 days on each side, and with CPC subclass fixed effects |
| `jump_sd` | jump of the characteristic at the cutoff (local linear regression in the filing date on each side, CPC section and calendar-month fixed effects), in standard deviations of the characteristic before the cutoff |
| `se_sd` | its standard error, clustered by filing week |
| `patents` | patents in the regression |
| `filing_weeks` | filing weeks (clusters) |

### `si/s04_timing/foundation_delay_lead.parquet`

14 rows. One row: one domain under one model.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `model` | observed, permutation null, pool only, or "opportunity, ≥ k earlier citers" (only the citations that arrive once the document already has at least k citers) |
| `early_arrival_foundation` | mean height of the cumulative arrival curve above the straight line of a constant rate (D): larger means earlier, foundation curve |
| `early_arrival_extension` | the same, extension curve |
| `extension_lead` | early_arrival_extension minus early_arrival_foundation |
| `share_of_observed_lead` | the lead as a share of the observed lead |

### `si/s04_timing/foundation_delay_paths.parquet`

252 rows. One row: one arrival curve at one year, observed or under a model.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `model` | observed; permutation null (each document keeps its yearly citations and its totals of each type, the types assigned at random); pool only (the type of a citation depends only on how many citers the document already has) |
| `citation_type` | foundation or extension |
| `year` | years since publication or filing, 0-20 |
| `cumulative_share` | share of the twenty-year citations of that type received by that year |

### `si/s04_timing/foundation_share_by_citing_years.parquet`

54 rows. One row: the citations of a sample of patents that arrive in one period of citing years, typed with one set of links: the share of one citation type.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citing_years` | filing years of the citing patents: to 2000, 2001-2008 or 2009-2018 |
| `links_counted` | the links from a citing patent to the earlier citers of the same patent that enter its type: all links; without the links found only among the citations of the citing patent's published application (application-only links); without the links to applications still pending when the citing patent was filed; without either; without the application-only links to other assignees' patents; or the citations among granted patents only |
| `citation_type` | foundation, extension or generalization |
| `share` | share of the type among the citations that arrive three to seven years after the cited patent was filed (one cited patent in twenty of those filed 1990-2008 with a reference), 0-1 |
| `ci_low` | lower end of the 95% interval (delete-a-group jackknife over 100 groups of cited patents) |
| `ci_high` | upper end |

### `si/s04_timing/foundation_share_by_earlier_citers.parquet`

378 rows. One row: the citations arriving in one year to documents with a given number of earlier citers.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `earlier_citers` | citing documents (citers) the document already had before that year (0, 1, 2-4, ..., 200+) |
| `year` | the document's age when the citation arrives, 0-20 |
| `arriving_citations` | citations arriving in that year to such documents |
| `foundation_share` | share of them that are foundation citations (missing where no citation arrives) |

### `si/s04_timing/groups.parquet`

82 rows. One row: one curve of arrival_paths: the documents and citations behind it.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization; "all citations", the three together; or "citation record" (group "all" only), the citing documents that the citation record counts year by year, which the small panel of all citations in panel B draws: for papers the same as all citations, for patents a count that holds a few citations fewer |
| `group` | "all", a scientific field (papers) or a CPC section letter (patents) |
| `documents` | documents of the group with at least one reference, cited or not |
| `cited_documents` | those with at least one citation of the type within 20 years |
| `citations` | their citations of the type within 20 years (a citation tied between foundation and extension counts half for each) |

### `si/s04_timing/pre_grant_publication_by_filing_month.parquet`

168 rows. One row: the patents filed in one month, January 1995 to December 2008.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `filing_month` | year and month of filing (YYYY-MM) |
| `published_before_grant` | share of the patents filed in the month (CPC sections A to H) whose application was published before the grant (0-1) |
| `foundation_share` | share of Foundation among the citations those patents received within five years, pooled over the patents (0-1) |
| `extension_share` | the same for Extension |
| `generalization_share` | the same for Generalization |

### `si/s04_timing/size_curvature_correlation.parquet`

9 rows. One row: one citation type and one set of groups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `sample` | papers (10 fields), patents (8 sections) or both domains (size and curvature ranked within domain) |
| `groups` | number of fields and sections |
| `rho` | Spearman correlation of size and curvature exponent |
| `p` | its two-sided P value |

### `si/s04_timing/size_curvature_correlation_cpc_classes.parquet`

9 rows. One row: one citation type and one set of groups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `sample` | papers (subfields), patents (CPC classes, the first three characters of the primary code) or both domains (size and curvature ranked within domain) |
| `groups` | number of subfields or classes |
| `rho` | Spearman correlation of size and curvature exponent |
| `p` | its two-sided P value (t on groups - 3 degrees of freedom for both domains) |

### `si/s04_timing/size_curvature_correlation_subgroups.parquet`

9 rows. One row: one citation type and one set of subgroups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `sample` | papers (subfields), patents (CPC subclasses) or both domains (size and curvature ranked within domain) |
| `groups` | number of subfields and subclasses |
| `rho` | Spearman correlation of size and curvature exponent |
| `p` | its two-sided P value (t on groups - 3 degrees of freedom for both domains) |

### `si/s04_timing/size_curvature_correlation_topics_groups.parquet`

9 rows. One row: one citation type and one set of groups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `citation_type` | foundation, extension or generalization (the type of a citation; see the main text) |
| `sample` | papers (OpenAlex topics), patents (CPC main groups) or both domains (size and curvature ranked within domain) |
| `groups` | number of topics or main groups |
| `rho` | Spearman correlation of size and curvature exponent |
| `p` | its two-sided P value (t on groups - 3 degrees of freedom for both domains) |

### `si/s04_timing/subgroup_trait_correlations.parquet`

54 rows. One row: one trait, one citation type and one set of subgroups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `trait` | a column of subgroup_traits.parquet |
| `citation_type` | foundation, extension or generalization: the curve whose curvature exponent is correlated |
| `sample` | papers (the subfields), patents (the subclasses) or both domains (exponent and trait ranked within domain) |
| `groups` | number of subgroups with at least 1,000 documents cited by the type within twenty years |
| `rho` | Spearman correlation of the curvature exponent with the trait |
| `p` | its two-sided P value (t on groups - 3 degrees of freedom for both domains) |

### `si/s04_timing/subgroup_traits.parquet`

796 rows. One row: one OpenAlex subfield (papers) or CPC subclass (patents) of the twenty-year sample of Figure S12.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `parent` | the scientific field (papers) or CPC section letter (patents) of the group's documents; a group is a field and a subfield together (three subfield names occur under two fields) |
| `group` | an OpenAlex subfield (of the paper's primary topic) or a CPC subclass (the first four characters of the primary code, such as H04N) |
| `documents` | documents of the group with at least one reference, cited or not (N) |
| `mean_references` | mean number of references per document |
| `median_abstract_tokens` | median length of the abstract in tokens of the domain's own tokenizer, among the documents of the group with a scored abstract |
| `citations_per_document` | twenty-year citations that the group's documents receive, from any document, per document (L / N) |
| `citations_per_possible_pair` | the same citations per possible pair of the group's documents, L / (N (N - 1)); it can exceed 1 in a very small group |
| `local_closure` | share of the twenty-year citations that are foundation or extension (missing for one subclass of four patents) |

### `si/s04_timing/ten_year_paths.parquet`

88 rows. One row: one arrival curve at one year, on a ten-year window.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization, or "all citations", the three together |
| `n` | documents with a citation of the type within ten years, among the cohorts with a ten-year window (papers published and patents filed 1980-2015) |
| `year` | years since publication or filing, 0-10 |
| `cumulative_share` | share of the ten-year citations of that type received by that year |

### `si/s04_timing/trait_correlations.parquet`

54 rows. One row: one trait, one citation type and one set of groups.

Read by `notebooks/SI_S04_timing.ipynb`.

| column | meaning |
| --- | --- |
| `trait` | a column of field_traits.parquet |
| `citation_type` | foundation, extension or generalization: the curve whose curvature exponent is correlated |
| `sample` | papers (10 fields), patents (8 sections) or both domains (exponent and trait ranked within domain) |
| `groups` | number of fields and sections |
| `rho` | Spearman correlation of the curvature exponent with the trait |
| `p` | its two-sided P value |

## si/s05_reception

### `si/s05_reception/check_contrasts.parquet`

157 rows. One row: one outcome of one domain under one check: improbability deciles 8-10 against deciles 1-3 (pooled).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `check` | the sample, clock, decile rule or period under which Figure 2 C-J is repeated; "main" is the estimate of Figure 2 (documents with at least one reference; patents on the filing clock); the notebook lists what each of the others changes |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `mean_deciles_1_3` | mean over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/check_profiles.parquet`

1,570 rows. One row: one improbability decile of one outcome of one domain under one check.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `check` | the sample, clock, decile rule or period under which Figure 2 C-J is repeated; "main" is the estimate of Figure 2 (documents with at least one reference; patents on the filing clock); the notebook lists what each of the others changes |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile |
| `mean` | mean percentile of the outcome in the decile (0-1) |
| `se` | standard error |

### `si/s05_reception/chemistry_by_decile.parquet`

10 rows. One row: one improbability decile of Chemistry's papers: with the records of an abstract service among the papers (the deciles cut with them), and in the main analysis, which leaves them out.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `papers` | Chemistry's papers of the decile, the records of the abstract service among them |
| `abstract_service_share` | share of them that are records of an abstract service (ChemInform), 0-1 |
| `mean` | mean five-year citation percentile of the decile, all records (0-1) |
| `se` | its standard error |
| `papers_without_services` | papers of the decile that are not abstract-service records |
| `mean_without_services` | mean five-year citation percentile of the same decile without the abstract-service records (the deciles are not cut again) |
| `se_without_services` | its standard error |
| `papers_main` | Chemistry's papers of the decile in the main analysis (the records left out; improbability, deciles and percentiles formed without them) |
| `mean_main` | their mean five-year citation percentile (0-1) |
| `se_main` | its standard error |

### `si/s05_reception/chemistry_contrasts.parquet`

81 rows. One row: one set of cohorts, one group of fields, and one version (with the abstract-service records, the same deciles without them, or the main analysis): the citation contrast of Figure 2C.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `cohorts` | publication cohorts of the papers ("all cohorts" = 1980-2020) |
| `fields` | Chemistry, the other nine fields, or all papers |
| `records` | "all records" (the abstract-service records among the papers, the deciles cut with them), "without the abstract-service records" (the same deciles, the records dropped), or "main analysis" (the records left out; improbability, deciles and percentiles formed without them) |
| `papers` | papers behind the row |
| `abstract_service_records` | abstract-service records among the papers of the cohorts and fields |
| `abstract_service_share` | their share of the papers (0-1) |
| `abstract_service_share_deciles_1_3` | their share of the papers of improbability deciles 1-3 |
| `abstract_service_share_deciles_8_10` | their share of the papers of deciles 8-10 |
| `abstract_service_mean_percentile` | mean five-year citation percentile of the abstract-service records (0-1) |
| `mean_deciles_1_3` | mean five-year citation percentile over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean five-year citation percentile over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/citation_quantiles_by_decile.parquet`

70 rows. One row: one quantile of the five-year citations of the papers of one improbability decile.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `citation_quantile` | the quantile (0.1 to 0.99) |
| `difference_from_cell` | that quantile of log(1 + citations) in the decile minus the same quantile of the papers' cells, pooled over the cells |

### `si/s05_reception/citation_type_transitions.parquet`

7,200 rows. One row: one cell of the percentile at the shorter window by the percentile at the longer window, per type and domain.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization: the share of that type among the citers of a document |
| `shorter_window` | the shorter of the two windows compared (years after publication or filing) |
| `longer_window` | the longer window (years) |
| `cell_shorter` | twentieth of the percentile of the share at the shorter window (1-20) |
| `cell_longer` | twentieth of its percentile at the longer window |
| `documents` | documents in the cell |
| `percentile_longer_sum` | sum of their percentiles at the longer window (over documents: the mean of a column) |

### `si/s05_reception/citation_type_windows.parquet`

18 rows. One row: one citation type of one domain at two observation windows.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization: the share of that type among the citers of a document |
| `shorter_window` | the shorter of the two windows compared (years after publication or filing) |
| `longer_window` | the longer window (years) |
| `documents` | documents with a complete ten-year window and a citer in every window, the same documents for the three pairs of windows |
| `mean_share_shorter` | mean share of the type among the citers of the shorter window (0-1) |
| `mean_share_longer` | the same on the longer window |
| `rank_correlation` | Spearman's correlation, within cells, of the percentile of the share at the shorter window with its percentile at the longer one |
| `top_tenth` | share of the documents above the 90th percentile of the share at the shorter window (0.1 unless documents are tied at the cut: far below it where many documents share the highest value) |
| `top_tenth_stays` | of those documents, the share above the 90th percentile at the longer window |
| `top_tenth_in_top_three_tenths` | of those documents, the share above the 70th percentile at the longer window |
| `top_tenth_to_lower_half` | of those documents, the share at or below the median at the longer window |
| `later_citers_documents` | the documents behind later_citers_rho: those with citers in the shorter window and citers that arrive after it, within the longer one (no citer changes type between the two) |
| `later_citers_rho` | Spearman's correlation between the share among the citers of the shorter window and the share among the citers that arrive after it |

### `si/s05_reception/citation_type_windows_by_group.parquet`

162 rows. One row: one citation type at two observation windows, for one field (papers) or CPC section (patents).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `group` | a scientific field (papers) or a CPC section letter (patents) |
| `citation_type` | foundation, extension or generalization: the share of that type among the citers of a document |
| `shorter_window` | the shorter of the two windows compared (years after publication or filing) |
| `longer_window` | the longer window (years) |
| `documents` | documents of the group |
| `rank_correlation` | Spearman's correlation within cells, as in citation_type_windows |

### `si/s05_reception/citation_windows_by_decile.parquet`

270 rows. One row: one improbability decile of one set of cohorts, with citations counted over one window.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `cohorts` | publication cohorts of the papers, or the filing years of the patents |
| `window` | citations counted over the first three, five or ten years or over all observed years (patents: to 2025, or to 2018 on complete windows) |
| `quantity` | "rank within the cell" (mean rank of the count within the cell, 0-1) or "top 5% of the cell, observed over expected" |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `value` | the quantity in the decile |
| `se` | its standard error |

### `si/s05_reception/citations_behind_shares_by_decile.parquet`

20 rows. One row: one improbability decile of the documents with citation-type shares (the documents of the hit probabilities of the three types).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `documents` | documents of the decile with the three shares |
| `median_citations` | median number of their five-year citations |
| `sd_foundation_percentile` | standard deviation of the percentile of their Foundation share within the cell (0-1 scale) |
| `sd_extension_percentile` | the same for the Extension share |
| `sd_generalization_percentile` | the same for the Generalization share |

### `si/s05_reception/citations_by_decile.parquet`

140 rows. One row: one improbability decile of one sample of documents, for one summary of its five-year citations.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `quantity` | "citation percentile" (the y of Figure 2C and 2g), "rank within the cell" (the count ranked within year x field or filing year x CPC section, 0-1), "count relative to the cell" (mean count over the cell mean), "SD of the rank within the cell", "log count minus the cell mean" (log(1 + count)), "SD of the log count" |
| `population` | the documents: all papers, articles, articles with at least ten references and one hundred tokens, articles of the journals that OpenAlex marks as core sources ("core-journal articles"), all patents |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile |
| `value` | the quantity in the decile |
| `se` | its standard error (the two SDs: across cells) |

### `si/s05_reception/citations_by_fiftieth.parquet`

100 rows. One row: one fiftieth of improbability within the cell, papers or patents.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `fiftieth` | fiftieth of improbability within the cell, 1 = the most probable 2% |
| `mean_improbability` | mean improbability (z within the cell) of its documents |
| `mean_citation_percentile` | mean five-year citation percentile (0-1) |
| `mean_rank_in_cell` | mean rank of the five-year count within the cell (papers) |

### `si/s05_reception/delayed_recognition_by_decile.parquet`

30 rows. One row: one improbability decile of papers, for one measure of late citation.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `quantity` | "late share (years 6–10) minus the cell mean": the share of the first ten years' citations that arrive in years 6-10, less the cell's mean; "top 5% beauty coefficient, observed over expected": papers in the top 5% of the cell by sleeping-beauty coefficient; "never cited, observed over expected": papers without a citation by the end of the data |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | papers of the decile |
| `value` | the quantity in the decile |
| `se` | its standard error, clustered by cell |

### `si/s05_reception/hit_probability_contrasts.parquet`

80 rows. One row: one group of documents for one outcome: the hit probability of improbability deciles 8-10 against deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `mean_deciles_1_3` | mean over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/hit_probability_profiles.parquet`

800 rows. One row: one improbability decile of one group of documents for one outcome: the probability of a hit.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile |
| `hit_probability` | probability of a hit: the top 5% of the cell on the outcome, documents tied at the cut sharing the remaining places in expectation (0-1) |
| `se` | its standard error |

### `si/s05_reception/hit_rate_contrasts.parquet`

5 rows. One row: one tail of the citation distribution of papers: the rate of improbability deciles 8-10 against that of deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_tail` | "top 1%", "top 5%", "top 10%": the five-year citation count in that part of the cell (documents tied at the threshold share the remaining places in expectation); "bottom 10%"; "uncited in 5 years" |
| `rate_deciles_1_3` | observed over expected rate of the papers of deciles 1-3 |
| `rate_deciles_8_10` | observed over expected rate of the papers of deciles 8-10 |
| `ratio` | rate_deciles_8_10 over rate_deciles_1_3 |
| `ratio_se` | standard error of the ratio, clustered by cell |

### `si/s05_reception/hit_rates_by_decile.parquet`

100 rows. One row: one tail of the citation distribution in one improbability decile of one domain.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_tail` | "top 1%", "top 5%", "top 10%": the five-year citation count in that part of the cell (documents tied at the threshold share the remaining places in expectation); "bottom 10%"; "uncited in 5 years" |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `observed_over_expected` | documents of the decile in the tail over the number expected from the rates of their cells (1 = the cell's rate) |
| `se` | standard error, clustered by cell |

### `si/s05_reception/hit_strata_contrasts.parquet`

24 rows. One row: one stratum of five-year citations and one citation type: deciles 8-10 against deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | foundation, extension or generalization |
| `citations_5y` | five-year citations of the document: 1-4, 5-9, 10-24 or 25 or more |
| `documents` | documents of the citing-profile sample in the stratum |
| `mean_deciles_1_3` | mean over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/hit_strata_profiles.parquet`

240 rows. One row: one improbability decile of one stratum of five-year citations for one citation type: the probability of a hit on the share of that type.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | foundation, extension or generalization (the share of that type among the five-year citers) |
| `citations_5y` | five-year citations of the document: 1-4, 5-9, 10-24 or 25 or more |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile in the stratum |
| `hit_probability` | probability of a hit: the top 5% of the cell on the outcome, documents tied at the cut sharing the remaining places in expectation (0-1), ranked in the whole cell |
| `se` | its standard error |

### `si/s05_reception/hit_types.parquet`

8 rows. One row: one outcome of one domain: the share of documents in the top 5% of their cell on that outcome.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (the five-year citation count) or the share of Foundation, Extension or Generalization citations (five years) |
| `rate_decile_1` | share of the documents of improbability decile 1 in the top 5% of their cell (documents tied at the cut share the remaining places in expectation) |
| `rate_decile_10` | the same, decile 10 |
| `rate_deciles_1_3` | the same, deciles 1-3 |
| `rate_deciles_8_10` | the same, deciles 8-10 |
| `difference` | rate_deciles_8_10 minus rate_deciles_1_3 |
| `se` | its standard error |
| `p` | two-sided P value |

### `si/s05_reception/kpss_contrasts.parquet`

8 rows. One row: one contrast of the stock-market value of patents (Kogan et al.) among the patents of listed firms.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `contrast` | improbability deciles 8-10 against 1-3, or PPP patents against the other patents |
| `measure` | "raw": the value percentile within the grant year; "within firm × grant year": net of the firm-by-grant-year mean; "… and net of patents per firm-day": also net of the logarithm of the number of patents the firm was granted that day; "top 10%": the share in the top 10% of value |
| `mean_low` | mean of the lower group (deciles 1-3, or the other patents), as a share (x 100 = percentile points or percent) |
| `mean_high` | mean of the upper group (deciles 8-10, or PPP patents) |
| `difference` | mean_high minus mean_low |
| `se` | standard error, clustered by firm |
| `p` | two-sided P value |
| `firms` | firms in the comparison |

### `si/s05_reception/median_percentile_contrasts.parquet`

80 rows. One row: one group of documents for one outcome: the median of improbability deciles 8-10 against that of deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `median_deciles_1_3` | median over the documents of deciles 1-3 |
| `median_deciles_8_10` | median over the documents of deciles 8-10 |
| `difference` | median_deciles_8_10 minus median_deciles_1_3 |
| `se` | standard error of the difference (the two medians taken as independent) |
| `p` | two-sided P value (missing when both medians sit on the same tie) |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/median_percentile_profiles.parquet`

800 rows. One row: one improbability decile of one group of documents for one outcome: the median in place of the mean of Figure 2.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile |
| `median` | median percentile of the outcome in the decile (0-1) |
| `se` | standard error of the median, from its order statistics |

### `si/s05_reception/outcome_classes_by_decile.parquet`

50 rows. One row: one class of five-year citation outcomes in one improbability decile of papers.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `outcome_class` | uncited; cited and below the median of the cell; median to 90th percentile; 90th to 99th; top 1% |
| `share` | share of the decile's papers in the class (0-1) |

### `si/s05_reception/paper_composition_by_decile.parquet`

20 rows. One row: one improbability decile of the papers of one population.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `population` | "papers with ≥ 1 reference" (the population of Figure 2C) or "every paper"; the deciles are cut within each population |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `papers` | papers of the decile |
| `share_articles` | share that are articles (0-1) |
| `share_without_references` | share without a reference in the data |
| `share_uncited` | share without a citation in five years |
| `share_in_citing_profile_sample` | share with at least five references and five citing or co-citing documents |
| `mean_references` | mean number of references |
| `mean_tokens` | mean number of tokens of the abstract |

### `si/s05_reception/post_bert_contrasts.parquet`

156 rows. One row: one outcome of one group of documents in one period: improbability deciles 8-10 against deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations, foundation, extension or generalization. Papers: the outcomes of Figure 2. Patents: the citation count and the three shares over the three years after grant, each ranked within filing year and CPC section, for the patents granted within three years of filing |
| `period` | "before BERT" (papers of the cohorts before 2019; patents filed 2010-2018) or "after BERT" (papers of 2019-2020; patents filed in 2019) |
| `group` | "all", one of the ten scientific fields of Figure 2 (papers) or a CPC section letter (patents); a group has a row in a period when at least 2,000 of its documents have the outcome there |
| `mean_deciles_1_3` | mean over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/post_bert_profiles.parquet`

160 rows. One row: one improbability decile of one outcome of one domain, before or after the release of BERT-base (pooled).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations, foundation, extension or generalization. Papers: the outcomes of Figure 2. Patents: the citation count and the three shares over the three years after grant, each ranked within filing year and CPC section, for the patents granted within three years of filing |
| `period` | "before BERT" (papers of the cohorts before 2019; patents filed 2010-2018) or "after BERT" (papers of 2019-2020; patents filed in 2019) |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents of the decile |
| `mean` | mean percentile of the outcome in the decile (0-1) |
| `se` | standard error |

### `si/s05_reception/quadratic_fits.parquet`

3 rows. One row: one quadratic of a citation outcome in improbability, fitted within cells.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | "citation percentile" (the y of Figure 2) or "rank within the cell" |
| `n` | documents |
| `linear` | coefficient of improbability (z within the cell) |
| `quadratic` | coefficient of its square (positive: convex) |
| `t_quadratic` | t statistic of the quadratic coefficient, clustered by cell |
| `turning_point` | improbability at which the fitted curve turns (-linear / (2 quadratic)) |
| `share_below_turning_point` | share of the documents below that value |

### `si/s05_reception/token_statistic_contrasts.parquet`

48 rows. One row: one outcome of one domain with improbability formed from one summary of the token scores: deciles 8-10 against 1-3 (pooled).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `statistic` | the summary of an abstract's token-level negative log-likelihoods from which improbability is formed: the mean (the manuscript's) or a percentile |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `mean_deciles_1_3` | mean over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `n_deciles_1_3` | documents of deciles 1-3 |
| `n_deciles_8_10` | documents of deciles 8-10 |

### `si/s05_reception/token_statistic_profiles.parquet`

480 rows. One row: one improbability decile of one outcome of one domain, with improbability formed from one summary of the token scores (pooled).

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `statistic` | the summary of an abstract's token-level negative log-likelihoods from which improbability is formed: the mean (the manuscript's) or a percentile |
| `domain` | paper or patent |
| `outcome` | citations (percentile of the five-year citation count among the documents of the same field and publication year, for patents of the same WIPO technology sector and filing year) or foundation, extension, generalization (percentile of the share of that type among the five-year citers, within the cell of improbability) |
| `improbability_decile` | decile of the improbability formed from that statistic, within the same cells, 1 = most probable |
| `n` | documents of the decile |
| `mean` | mean percentile of the outcome in the decile (0-1) |
| `se` | standard error |

### `si/s05_reception/window_contrasts.parquet`

22 rows. One row: one set of cohorts and one citation window: improbability deciles 8-10 against deciles 1-3.

Read by `notebooks/SI_S05_reception.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `cohorts` | publication cohorts of the papers, or the filing years of the patents ("complete windows": filings of 1980-2008 with the citing years through 2018) |
| `window` | citations counted over the first three, five or ten years or over all observed years (patents: to 2025, or to 2018 on complete windows) |
| `documents` | documents of the cohorts with that window |
| `mean_deciles_1_3` | mean rank within the cell over improbability deciles 1-3 (0-1 scale) |
| `mean_deciles_8_10` | mean rank within the cell over improbability deciles 8-10 |
| `difference` | mean_deciles_8_10 minus mean_deciles_1_3 |
| `se` | standard error of the difference (documents taken as independent) |
| `p` | two-sided P value of the difference |
| `top5_rate_deciles_1_3` | top 5% of the cell on that window, observed over expected, in deciles 1-3 |
| `top5_rate_deciles_8_10` | the same in deciles 8-10 |
| `top5_ratio` | top5_rate_deciles_8_10 over top5_rate_deciles_1_3 |
| `top5_ratio_se` | its standard error, clustered by cell |

## si/s05_words_and_terms

### `si/s05_words_and_terms/abstract_words_pair_1_indexing_linkers.parquet`

335 rows. One row: one word of one of the two abstracts of pair 1, in reading order (the paper is read on its abstract in the training corpus).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `position` | position of the word in the abstract (0 = first) |
| `word` | the word as the model read it (lower case; WordPieces joined; punctuation marks are words) |
| `surprisal` | sum of the negative log-likelihoods of the word's WordPieces under the model of the document's domain |
| `z` | the surprisal standardized within the abstract |
| `outlined` | z of at least 2 |

### `si/s05_words_and_terms/abstract_words_pair_2_both_conventional.parquet`

346 rows. One row: one word of one of the two abstracts of pair 2, in reading order (the paper is read on its abstract in the training corpus).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `position` | position of the word in the abstract (0 = first) |
| `word` | the word as the model read it (lower case; WordPieces joined; punctuation marks are words) |
| `surprisal` | sum of the negative log-likelihoods of the word's WordPieces under the model of the document's domain |
| `z` | the surprisal standardized within the abstract |
| `outlined` | z of at least 2 |

### `si/s05_words_and_terms/abstract_words_pair_3_paper_atypical.parquet`

245 rows. One row: one word of one of the two abstracts of pair 3, in reading order (the paper is read on its abstract in the training corpus).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `position` | position of the word in the abstract (0 = first) |
| `word` | the word as the model read it (lower case; WordPieces joined; punctuation marks are words) |
| `surprisal` | sum of the negative log-likelihoods of the word's WordPieces under the model of the document's domain |
| `z` | the surprisal standardized within the abstract |
| `outlined` | z of at least 2 |

### `si/s05_words_and_terms/abstract_words_pair_4_patent_atypical.parquet`

267 rows. One row: one word of one of the two abstracts of pair 4, in reading order (the paper is read on its abstract in the training corpus).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `position` | position of the word in the abstract (0 = first) |
| `word` | the word as the model read it (lower case; WordPieces joined; punctuation marks are words) |
| `surprisal` | sum of the negative log-likelihoods of the word's WordPieces under the model of the document's domain |
| `z` | the surprisal standardized within the abstract |
| `outlined` | z of at least 2 |

### `si/s05_words_and_terms/abstract_words_pair_5_both_atypical.parquet`

119 rows. One row: one word of one of the two abstracts of pair 5, in reading order (the paper is read on its abstract in the training corpus).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `position` | position of the word in the abstract (0 = first) |
| `word` | the word as the model read it (lower case; WordPieces joined; punctuation marks are words) |
| `surprisal` | sum of the negative log-likelihoods of the word's WordPieces under the model of the document's domain |
| `z` | the surprisal standardized within the abstract |
| `outlined` | z of at least 2 |

### `si/s05_words_and_terms/corner_pairs.parquet`

5 rows. One row: a corner of the joint distribution of the two improbabilities (deciles 1-2 or 9-10 of each); the last row is every main pair.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `corner` | the corner |
| `pairs` | main pairs with both scores in the corner |
| `pairs_meeting_the_conditions` | of them, the pairs that meet the conditions of the table of example pairs of Supplementary section S1: the paper is read on its abstract in the training corpus, both documents have a five-year citation percentile, each abstract has at least 40 words and is the abstract of no other document of the main pairs (in each corner the example is the pair with the highest sum of the two citation percentiles) |

### `si/s05_words_and_terms/example_pair_citations.parquet`

2 rows. One row: one of the two example pairs (the pair of Figure 2a; the first pair of the figures), cited in three directions.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `example` | which pair |
| `paper_id` | OpenAlex work id of the paper |
| `patent_id` | US patent number |
| `papers_citing_paper` | papers that cite the paper, to the end of the data (OpenAlex) |
| `patents_citing_paper` | granted US utility patents that cite the paper on their front page or in their text (Reliance on Science) |
| `patents_citing_patent` | patents that cite the patent, to the end of the data (PatentsView) |
| `foundation_share` | share of the citations to the patent that are of the Foundation type (0-1) |
| `patents_citing_both` | patents that cite both the paper and the patent |
| `patents_citing_paper_only` | patents that cite the paper and not the patent |
| `patents_citing_patent_only` | patents that cite the patent and not the paper |

### `si/s05_words_and_terms/example_pair_rule.parquet`

7 rows. One row: a condition of the rule from which the two example pairs were chosen, added to those above it.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `condition_added` | the condition (the first row: every main pair, which the Supplementary Materials call the eligible pairs) |
| `pairs` | pairs left |
| `papers` | their papers |
| `patents` | their patents |

### `si/s05_words_and_terms/example_pairs.parquet`

5 rows. One row: one of the five patent-paper pairs drawn word by word.

Read by `notebooks/SI_S01_data.ipynb` and `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pair` | number of the pair in the figures (1 = the pair on indexing linkers, which the text follows through its citing documents) |
| `corner` | the corner of the joint distribution of the two improbabilities the pair stands for |
| `paper_id` | OpenAlex work id |
| `paper_title` | title of the paper |
| `journal` | journal of the paper (empty when OpenAlex names none) |
| `publication_year` | publication year of the paper |
| `field` | the paper's field (OpenAlex) |
| `paper_improbability` | the paper's improbability among the papers of the pairs (SD within publication year and field) |
| `paper_improbability_decile` | its decile within that cell (1 = most probable) |
| `paper_citation_percentile` | five-year citation percentile of the paper (0-1) |
| `paper_checkpoint` | year of the PaperBERT checkpoint that scored the paper (the year before publication) |
| `paper_scored_again` | True where the abstract the pair list gave for the paper differed from the paper's abstract in the training corpus, and the paper was scored again on the latter (every paper of the five is read on the abstract of the training corpus) |
| `patent_id` | US patent number |
| `patent_title` | title of the patent |
| `assignee` | first assignee |
| `filing_year` | filing year of the patent |
| `cpc_section` | CPC section letter |
| `patent_improbability` | the patent's improbability among the patents of the pairs (SD within filing year and CPC section) |
| `patent_improbability_decile` | its decile within that cell |
| `patent_citation_percentile` | five-year citation percentile of the patent on the filing clock (0-1) |
| `patent_checkpoint` | year of the PatentBERT checkpoint that scored the patent (the year before filing) |

### `si/s05_words_and_terms/example_tree_documents.parquet`

10 rows. One row: the paper or the patent of one of the five pairs: what the head of its citation tree gives.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pair` | number of the pair (as in example_pairs) |
| `panel` | the panel of the pair in the figure of the trees (A to E) |
| `pair_name` | the name of the panel: the corner of the two improbabilities the pair stands for |
| `document` | paper or patent |
| `id` | OpenAlex work id of the paper, US patent number of the patent |
| `name` | the document as the figure names it |
| `year` | publication year (paper) or filing year (patent) |
| `improbability_decile` | its improbability decile among the paired documents of its year and field or CPC section (1 = most probable) |

### `si/s05_words_and_terms/example_tree_links.parquet`

136,304 rows. One row: one citation from a citing document of a tree to another document of the tree.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pair` | number of the pair |
| `document` | the tree: that of the paper or of the patent of the pair |
| `citing` | the citing document (a node of the tree) |
| `cited` | the document it cites |
| `cited_role` | what the cited document is in the tree: a citing document of the focal document, or one of the focal document's references |

### `si/s05_words_and_terms/example_tree_nodes.parquet`

9,051 rows. One row: one document in one role in the citation tree of the paper or of the patent of one of the five pairs (a patent that the focal patent cites and that cites it in turn has two rows, as a reference and as a citing document: 20 patents).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pair` | number of the pair (as in example_pairs) |
| `document` | the tree: that of the paper or of the patent of the pair |
| `node` | OpenAlex work id (papers) or US patent number (patents) |
| `role` | focal document, citing document, or reference (a document the focal document cites; references without a year are left out) |
| `year` | publication year (papers) or filing year (patents) |
| `citation_type` | of a citing document: foundation, extension, generalization, or foundation and extension (it cites as many of the other citing documents as references: half a citation of each type) |
| `references_cited` | of a citing document: how many of the focal document's references it cites |
| `citing_documents_cited` | of a citing document: how many of the other documents citing the focal document it cites |

### `si/s05_words_and_terms/figure_2a_pair.parquet`

2 rows. One row: the paper or the patent of the pair of Figure 2A: its improbability under two populations of its cell.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `id` | OpenAlex work id of the paper, US patent number of the patent |
| `cell` | its cell: publication year x field (the paper), filing year x CPC section (the patent) |
| `improbability_among_main_pairs` | its improbability among the documents of the main pairs of the cell (pairs of 1980-2020 whose paper and patent each have a reference; each document once): the rule of the table of example pairs and of the headers of Figure 2A |
| `decile_among_main_pairs` | its decile among them |
| `documents_of_main_pairs` | documents of the main pairs in the cell |
| `improbability_among_scored_pair_documents` | its improbability among every scored document of the pairs of 1980-2020 in the cell, each once, the abstracts shared verbatim by 20 or more documents dropped |
| `scored_pair_documents` | those documents in the cell |

### `si/s05_words_and_terms/function_words.parquet`

88 rows. One row: a function word: one of the words left out of the words that the two abstracts of a pair share.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `word` | the word (lower case) |
| `dropped_from_pairs` | the pairs (1 to 5) in which both abstracts use the word, so that the list drops it there (empty: in none) |

### `si/s05_words_and_terms/ppp_word_rates.parquet`

6,469 rows. One row: a single-piece word used at least 50 times in the abstracts of the main pairs' papers and of their patents (in alphabetical order).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `word` | the word (lower case; a word the tokenizer keeps whole in both corpora) |
| `uses_in_papers` | its uses in the abstracts of the main pairs' papers (Figure 2k's years) |
| `improbable_uses_in_papers` | of them, uses at least 2 SD above the mean word of their abstract |
| `improbable_use_rate_papers` | improbable uses over uses |
| `abstracts_papers` | paper abstracts that use the word |
| `uses_in_patents` | its uses in the abstracts of the pairs' patents |
| `improbable_uses_in_patents` | of them, improbable uses |
| `improbable_use_rate_patents` | improbable uses over uses |
| `abstracts_patents` | patent abstracts that use the word |
| `quadrant` | probable (rate at or below the corpus's median) in papers only, in patents only, in both or in neither |
| `stop_word` | True for a word of the list of English stop words of scikit-learn (ENGLISH_STOP_WORDS), which the figure does not name |
| `name_rank` | the order in which the figure names the word within its quadrant (0: not named); named are, among the words that are not stop words and whose two rates lie at least 0.2 decades (a factor of 1.58) from the two medians, those with the most uses in the corpus that uses them less (ties: more uses in papers first): four in each quadrant of words probable in one corpus only, three in each of the other two |

### `si/s05_words_and_terms/ppp_word_summary.parquet`

1 rows. One row: the words of the pairs (a single row).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `paper_abstracts` | abstracts of the main pairs' papers in Figure 2k's years |
| `patent_abstracts` | abstracts of the pairs' patents |
| `paper_word_uses` | uses of lexical words in them (a lexical word: three or more letters a to z, strings of the letters of nucleotides left out) |
| `patent_word_uses` | the same in the patent abstracts |
| `min_uses_in_each` | the floor: uses a word needs in each corpus |
| `shared_words` | lexical words at the floor in both corpora |
| `single_piece_words` | of them, the words the tokenizer keeps whole in both (the words drawn) |
| `median_rate_papers` | median improbable-use rate of the words drawn in the papers |
| `median_rate_patents` | the same in the patents |
| `rank_correlation` | Spearman correlation of the two rates over the words drawn |
| `words_without_improbable_use_papers` | words drawn without an improbable use in the papers (drawn on the edge of the axis) |
| `words_without_improbable_use_patents` | the same in the patents |
| `shared_words_at_20_uses` | shared lexical words at a floor of 20 uses |
| `shared_words_at_100_uses` | at a floor of 100 uses |

### `si/s05_words_and_terms/shared_words.parquet`

52 rows. One row: a word that both abstracts of a pair use (letters only, at least three letters, the words of function_words left out).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pair` | number of the pair |
| `word` | the word |
| `z_paper` | mean z of the word's occurrences in the paper's abstract |
| `z_patent` | the same in the patent's |
| `uses_in_paper` | occurrences in the paper's abstract |
| `uses_in_patent` | occurrences in the patent's |
| `difference` | z_paper minus z_patent |

### `si/s05_words_and_terms/term_changes.parquet`

80 rows. One row: one of the ten words or collocations of a domain whose standing moved furthest in one direction between 1980-1991 and 2010-2020.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `direction` | towards improbable or towards probable |
| `rank` | rank within the list |
| `term` | the term |
| `early_period` | the early years |
| `late_period` | the late years |
| `uses_early` | occurrences in the early period |
| `uses_late` | in the late period |
| `standing_early` | standing in the early period |
| `standing_late` | standing in the late period |
| `change` | late minus early |
| `change_se` | its standard error |

### `si/s05_words_and_terms/term_corpus_by_year.parquet`

82 rows. One row: one domain and year of the text the terms were counted in (the abstracts of the yearly corpora; a larger set than the scored abstracts of Figure 2).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `year` | publication year (papers) or filing year (patents) |
| `records` | scored records of the year |
| `web_page_records` | of them, records that hold the text of a web page in place of an abstract (they are set aside) |
| `abstracts` | abstracts read: the records less the web-page records |
| `words` | words in the abstracts read |

### `si/s05_words_and_terms/term_crossings.parquet`

72 rows. One row: one of the 36 terms fixed in advance in one domain: whether and when it became probable.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `term` | the term |
| `domain` | paper or patent |
| `status` | probable throughout, became probable, became improbable, improbable throughout, back and forth (two kinds), or too few uses |
| `first_year` | first year with a reliable point |
| `last_year` | last such year |
| `previous_year` | last year before the crossing with a reliable point |
| `crossing_year` | first year from which the standing stays at or below zero (or above it, for a term that became improbable) |
| `clear_crossing` | the standing is at least 0.1 from zero on both sides of the crossing, beyond the 95% intervals |
| `standing_peak` | highest standing before the crossing |
| `standing_last` | standing in the last year |
| `uses` | occurrences of the term |

### `si/s05_words_and_terms/term_first_domain.parquet`

18 rows. One row: a set of terms that changed status in both domains, by kind of term: which domain crossed first.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `terms_counted` | which terms are counted |
| `term_kind` | word, collocation or all |
| `terms_followed_in_both` | terms followed in both domains |
| `terms` | terms in the set |
| `papers_first` | terms that crossed first in papers |
| `patents_first` | first in patents |
| `same_year` | in the same year |
| `median_lead_of_papers_years` | median of the patent crossing year minus the paper crossing year |
| `sign_test_p` | two-sided sign test of papers first against patents first |
| `order_unknown` | terms whose order cannot be told (the four counts add up to `terms`) |

### `si/s05_words_and_terms/term_standing_2010_2020.parquet`

13,122 rows. One row: a scientific or technical term in one domain over 2010-2020 (terms used at least once per million words).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `term` | the term |
| `domain` | paper or patent |
| `uses` | occurrences of the term |
| `uses_per_million` | occurrences per million words |
| `standing` | the term's mean within-abstract surprisal z less that of the median term of its WordPiece count in the same domain and period (at or below 0: probable) |
| `standing_low` | lower end of the 95% interval of the standing |
| `standing_high` | upper end |
| `probable` | standing at or below zero |

### `si/s05_words_and_terms/term_standing_against_frequency.parquet`

16 rows. One row: a regression of the standing of a term in a year on the logarithm (base 2) of its frequency, with term and year effects.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `regressor` | frequency of the same year or of the year before |
| `measure` | the standing of the main analysis ("mean z (main)") or a second measure of it ("check measure": for a word, log2 of its improbable-use rate over that of the median term; for a two-word term, the mean of the z of its two words less that of the median term) |
| `terms` | terms in the regression |
| `term_years` | observations |
| `slope` | change of the standing when the frequency doubles |
| `se` | standard error |
| `p` | two-sided P value |

### `si/s05_words_and_terms/term_standing_between_domains.parquet`

2 rows. One row: words or collocations used at least once per million words in both domains over 2010-2020.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `terms` | terms compared |
| `rank_correlation` | Spearman correlation of the standing in papers and in patents |
| `improbable_in_both` | share of the terms above zero in both |
| `probable_in_both` | share at or below zero in both |
| `improbable_in_papers_only` | share above zero in papers only |
| `improbable_in_patents_only` | share above zero in patents only |

### `si/s05_words_and_terms/term_standing_by_year.parquet`

2,135 rows. One row: one of the 36 terms fixed in advance, in one domain and year (three-year windows).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `term` | the term |
| `domain` | paper or patent |
| `year` | publication year (papers) or filing year (patents): the middle year of the three-year window |
| `uses` | occurrences of the term in the three years of the window |
| `uses_per_million` | occurrences per million words of the three years |
| `reliable` | at least 50 uses in the window and, for papers, less than a fifth of them possibly from abstracts of recent papers misfiled in the cohort |
| `standing` | the term's mean within-abstract surprisal z less that of the median term of its WordPiece count in the same domain and period (at or below 0: probable) |
| `standing_low` | lower end of the 95% interval of the standing |
| `standing_high` | upper end |
| `figure_panel` | position of the term among the twenty panels of the figure (0: not drawn) |

### `si/s05_words_and_terms/top_terms_2010_2020.parquet`

120 rows. One row: one of the fifteen most improbable or most probable words or collocations of a domain over 2010-2020.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `term_kind` | word (a single word) or collocation (a two-word term) |
| `list` | most improbable or most probable |
| `rank` | rank within the list (1 = the most) |
| `term` | the term |
| `uses` | occurrences of the term |
| `uses_per_million` | occurrences per million words |
| `standing` | the term's mean within-abstract surprisal z less that of the median term of its WordPiece count in the same domain and period (at or below 0: probable) |
| `standing_low` | lower end of the 95% interval of the standing |
| `standing_high` | upper end |

### `si/s05_words_and_terms/word_kind_families.parquet`

3 rows. One row: one family of the lexicon of technical function words.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `family` | action and process, enabling and purpose, or structure and relation |
| `stems` | stems of the family |
| `forms` | their forms (stem and inflections) |
| `words_drawn` | forms among the single-piece words of Figure 2b,k |
| `most_frequent` | its eight most frequent words |

### `si/s05_words_and_terms/word_kind_frequent.parquet`

60 rows. One row: one of the fifteen most frequent single-piece words of a named kind.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `kind` | the kind of word |
| `rank` | rank within the kind by the mean uses per million words (1 = the most frequent) |
| `word` | the word |
| `uses_in_papers` | its uses in the abstracts of the papers published 1980-2020 |
| `uses_in_patents` | its uses in the patent abstracts of the same years |
| `uses_per_million_papers` | uses per million words of the paper abstracts |
| `uses_per_million_patents` | the same in the patent abstracts |
| `uses_per_million_mean` | the mean of the two |
| `improbable_use_rate_papers` | share of its uses in papers that are improbable (z of at least 2 within the abstract) |
| `improbable_use_rate_patents` | the same in patents |
| `probable_in` | the domains in which its rate is at or below the median (papers only, patents only, both, neither) |
| `family` | the family of the lexicon, as word_kind_families names it (technical function words only; empty for the other kinds) |
| `heaviest_wordnet_file` | the WordNet lexicographer file with most of the word's sense weight |

### `si/s05_words_and_terms/word_kind_rules.parquet`

5 rows. One row: one kind of word: the rule that assigns it (the first rule a word meets, in this order).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `order` | the place of the rule (a word takes the first kind whose rule it meets) |
| `kind` | the kind of word |
| `rule` | the rule; sense weight: the first three WordNet senses of each part of speech, weighted 1, 1/2 and 1/3 (a relational adjective in the file of the noun it pertains to) |
| `source` | where the rule looks the word up: the lexicon of technical function words, or WordNet 3.0 (— for the kind that is left) |
| `words` | single-piece words of Figure 2b,k of the kind |
| `share_of_words` | their share of the single-piece words (0-1) |
| `most_frequent` | its eight most frequent words (mean uses per million words of the two corpora) |

### `si/s05_words_and_terms/word_kinds.parquet`

12 rows. One row: one kind of word under one way of scoring a word (the sum of its WordPieces, or the largest piece).

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `piece_score` | how a word is scored from its WordPieces: sum (the main text) or maximum |
| `word_kind` | a lexicon of technical function words, three groups of WordNet lexicographer classes, other words, and every single-piece word |
| `words` | single-piece words of the kind |
| `median_rate_paper` | median improbable-use rate of the kind in papers |
| `median_rate_patent` | the same in patents |
| `median_log2_rate_ratio` | median over the words of log2(paper rate / patent rate) |
| `share_probable_in_papers_only` | share of the words whose rate is at or below the median in papers and above it in patents |
| `share_probable_in_neither` | share above the median in both domains |
| `share_probable_in_both` | share at or below the median in both |
| `share_probable_in_patents_only` | share at or below the median in patents and above it in papers |
| `p_against_other_words` | two-sided Mann-Whitney P of the kind's log2 rate ratios against the other words |

### `si/s05_words_and_terms/word_quadrants_under_both_scores.parquet`

16 rows. One row: a pair of quadrants: where a single-piece word lies under the summed score and under the largest piece.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `quadrant_sum_score` | quadrant of Figure 2k under the summed score (main text) |
| `quadrant_max_score` | quadrant under the largest piece |
| `words` | single-piece words |

### `si/s05_words_and_terms/word_rates_by_piece_count.parquet`

5 rows. One row: the shared words written in a given number of WordPieces.

Read by `notebooks/SI_S05_words_and_terms.ipynb`.

| column | meaning |
| --- | --- |
| `pieces` | WordPieces per word (1 to 4, 5+) |
| `words` | words used at least once per million words in each corpus |
| `median_rate_paper` | median improbable-use rate in papers |
| `median_rate_patent` | the same in patents |
| `rank_correlation_sum_score` | Spearman correlation of the paper and patent rates, word score = sum of the pieces |
| `rank_correlation_max_score` | the same with the largest piece as the word score |

## si/s06_pairs

### `si/s06_pairs/additive_model_check.parquet`

32 rows. One row: one of the sixteen lines on all pairs and one contrast, under the two models.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by |
| `contrast` | decile 10 minus decile 1, or deciles 8-10 minus deciles 1-3 |
| `cell_model_points` | the contrast under Figure 3's model (the 100 cells of the two deciles), percentile points |
| `cell_model_p` | its P value |
| `additive_model_points` | the contrast under the additive model used within the groups |
| `additive_p` | its P value |
| `gap_points` | absolute difference between the two models |

### `si/s06_pairs/contrasts_by_group.parquet`

640 rows. One row: one of the sixteen lines of Figure 3 c, d within one group, and one contrast between its ends.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | all pairs, field of the paper (the ten fields of Figure 2 and "Other fields") or CPC section of the patent |
| `group` | the field or the section letter ("All pairs" for all pairs) |
| `pairs` | pairs of the group |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `contrast` | decile 10 minus decile 1, or deciles 8-10 minus deciles 1-3 |
| `difference_points` | the contrast in percentile points (empty for a group with fewer than 300 pairs) |
| `se_points` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s06_pairs/cross_coefficients.parquet`

144 rows. One row: one coefficient of one model: a specification, an outcome of the pair and a term.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `specification` | the terms of the model: own domain only (the two improbabilities), other domain only (the two cross scores), own and other domain, own domain and the gap |
| `outcome` | the outcome regressed: a rank of the paper or of the patent (percentile points), or the share of the patent's citing patents from a citing group (percentage points) |
| `term` | the regressor: a document's improbability, its unfamiliarity to the other domain (standardized cross score) or its standardized gap |
| `estimate` | change of the outcome per standard deviation of the term, in points; the models hold both cohort fixed effects, the abstract lengths and the age of the cross checkpoints |
| `se` | standard error, clustered by paper and by patent |
| `p` | two-sided P value |
| `pairs` | pairs in the model |

### `si/s06_pairs/cross_kinds.parquet`

90 rows. One row: one of the nine kinds of a pair's paper (or patent) by its two readings, for one outcome.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `document` | whose two readings define the kinds: paper or patent |
| `outcome` | the outcome compared (as in cross_coefficients.parquet) |
| `own_level` | the document's improbability: low (deciles 1-3), middle (4-7) or high (8-10) |
| `cross_level` | its unfamiliarity to the other domain, in the same three levels |
| `estimate` | difference from the middle-middle kind, in points (0 for that kind); the other document's two readings, the fixed effects and the controls are held fixed |
| `se` | standard error, clustered by paper and by patent (empty for the middle-middle kind) |
| `p` | two-sided P value |
| `pairs` | pairs of the kind |

### `si/s06_pairs/decile_pairing.parquet`

100 rows. One row: one combination of the paper's and the patent's improbability decile.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `paper_improbability_decile` | decile of the paper's improbability among the paired papers of its year and field |
| `patent_improbability_decile` | decile of the patent's improbability among the paired patents of its filing year and CPC section |
| `observed_over_expected` | pairs in the combination divided by the number expected if the two deciles were unrelated (pairs with both deciles) |

### `si/s06_pairs/equal_slopes_tests.parquet`

32 rows. One row: one of the sixteen lines and one grouping: the test that the line has the same slope in every group.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | field of the paper or CPC section of the patent (the groups with at least 2,000 pairs) |
| `groups` | groups compared |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by |
| `f_statistic` | F statistic of the Wald test that the slopes on the decile are equal across the groups |
| `df_groups` | its numerator degrees of freedom |
| `p` | two-sided P value |
| `p_holm` | P value after Holm's adjustment over the sixteen lines |
| `pairs` | pairs in the pooled model |

### `si/s06_pairs/field_groups.parquet`

25 rows. One row: one OpenAlex field of the papers of the pairs of Figure 3 c, d, with the group it belongs to in the tables by field.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `paper_field` | the field of the paper, as pairs.parquet of Figure 3 names it |
| `group` | its group: one of the ten fields of Figure 2, or "Other fields" |
| `pairs` | pairs of Figure 3 c, d whose paper is of the field |

### `si/s06_pairs/groups.parquet`

20 rows. One row: all pairs, one field of the paper or one CPC section of the patent, within the sample of Figure 3 c, d.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | all pairs, field of the paper (the ten fields of Figure 2 and "Other fields") or CPC section of the patent |
| `group` | the field or the section letter ("All pairs" for all pairs) |
| `label` | the name printed in the figures |
| `pairs` | pairs of the group |
| `papers` | distinct papers |
| `patents` | distinct patents |
| `drawn` | True for the groups with at least 2,000 pairs, which have a panel of their own |
| `estimated` | True for the groups with at least 300 pairs, whose lines are estimated |

### `si/s06_pairs/improbability_correlation.parquet`

4 rows. One row: one set of pairs.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the pairs: all pairs whose two documents have an improbability decile, the sample of Figure 3 c, d, or one pair drawn at random per paper or per patent |
| `pairs` | pairs in the sample |
| `papers` | distinct papers |
| `patents` | distinct patents |
| `pearson` | Pearson correlation of the paper's improbability with its patent's |
| `spearman` | Spearman rank correlation of the two |
| `pearson_within_cells` | Pearson correlation after removing both cohort cells (publication year x field, filing year x CPC section) |

### `si/s06_pairs/improbability_correlation_by_group.parquet`

22 rows. One row: the pairs of one field, CPC section or filing period (among the pairs with both improbability deciles).

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | field of the paper (its OpenAlex field), CPC section of the patent, or filing period of the patent; a field or a section is listed when it has at least 2,000 pairs (12 fields; 6 sections, D and E falling short) |
| `group` | the field, the section letter or the filing years |
| `pairs` | pairs of the group |
| `pearson` | Pearson correlation of the paper's improbability with its patent's within the group |
| `spearman` | Spearman rank correlation |

### `si/s06_pairs/lag_group_differences.parquet`

16 rows. One row: one of Figure 3c's four lines and one lag group: the change of the pairs filed first as patents, or the difference of a later group's change from it.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `document` | paper or patent: whose rank |
| `lag_group` | the group of the lag |
| `estimate` | for the pairs filed first as patents: the fitted change of the rank (0-1) from decile 1 to decile 10 of the paper's improbability (nine times the slope); for a later group: the difference of its change from that one; all from one model of the four groups (both deciles by lag group, the fixed effects of both cohorts and of the lag group), so that the first is close to, and not the same as, the change of lines_by_timing_group |
| `se` | standard error |
| `p` | two-sided P value |
| `meaning` | change of the pairs filed first (the reference group), or difference from the pairs filed first |

### `si/s06_pairs/lag_groups_by_decile.parquet`

40 rows. One row: one decile of the paper's improbability and one of four groups of the lag: the group's share of the decile's pairs.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `lag_group` | patent filed first (lag of -1 or less), same year, patent 1-2 years later, patent 3+ years later |
| `share` | the group's share of the pairs of the decile (0-1) |
| `pairs` | pairs of the decile |

### `si/s06_pairs/lag_on_improbability.parquet`

4 rows. One row: one regression of the lag on both improbabilities: the fitted change of the lag (years) from decile 1 to decile 10 of one of them.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `fixed_effects` | the fixed effects of the regression |
| `improbability_of` | paper or patent: the improbability whose deciles the change runs along |
| `change_years` | fitted change of the lag (years) from decile 1 to decile 10 (nine times the slope) |
| `se` | standard error |
| `p` | two-sided P value |
| `n` | pairs |

### `si/s06_pairs/leave_one_group_out.parquet`

448 rows. One row: one of the sixteen lines and one contrast, estimated without the pairs of one group.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | field of the paper or CPC section of the patent |
| `left_out` | the field or section whose pairs are left out |
| `pairs` | pairs that remain |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by |
| `contrast` | decile 10 minus decile 1, or deciles 8-10 minus deciles 1-3 |
| `difference_points` | the contrast without the group, under Figure 3's model, percentile points |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `all_pairs_points` | the contrast on all pairs |
| `all_pairs_p` | its P value |

### `si/s06_pairs/lines_by_group.parquet`

3,040 rows. One row: one of the sixteen lines of Figure 3 c, d within one group, at one decile.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | all pairs, field of the paper (the ten fields of Figure 2 and "Other fields") or CPC section of the patent |
| `group` | the field or the section letter ("All pairs" for all pairs) |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `improbability_decile` | decile of that improbability |
| `change_points` | adjusted mean rank at the decile minus that at decile 1, in percentile points (additive model: the two deciles as two sets of indicators, with the fixed effects of both cohort cells) |

### `si/s06_pairs/lines_by_sample.parquet`

80 rows. One row: one of the sixteen lines of Figure 3 c, d on one sample of pairs.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the pairs: the common sample of Figure 3 c, d; every pair on which the outcome is observed (both improbabilities in the model, or one); every pair of 1980-2020 without the reference floor |
| `outcome` | the outcome of the line: citations, foundation, extension or generalization (percentile ranks) |
| `document` | whose outcome: paper or patent |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `pairs` | pairs in the estimation |
| `change_decile_1_to_10` | linear contrast from decile 1 to decile 10: nine times the slope of the outcome (0-1) on the decile, with both deciles in the model |
| `se` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s06_pairs/lines_by_timing_group.parquet`

64 rows. One row: one group of pairs by their timing and one of Figure 3c's four lines: the fitted change of the rank from decile 1 to decile 10 of the paper's improbability.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `row` | the group's row in the figure, from the top |
| `block` | the kind of grouping: all pairs, lag, filed within a year, disclosure, filing period, lag fixed effects, patent clock |
| `group` | the group of pairs |
| `pairs` | pairs of the group |
| `outcome` | citations or foundation |
| `document` | paper or patent: whose rank |
| `change` | fitted change of the rank (0-1) from decile 1 to decile 10 of the paper's improbability (nine times the slope of the line of Figure 3's model) |
| `se` | standard error of the change, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s06_pairs/lines_under_checks.parquet`

312 rows. One row: one of the sixteen lines of Figure 3 c, d under one check (a check may not define every line).

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `row` | order of the check in the figure, 1 = the main estimate |
| `kind` | what the check changes: main, population, sample, clock, controls, definition, weights, interaction |
| `check` | the check, as labelled in the figure (C5: the five-year citation percentile; F / E / G: the Foundation, Extension and Generalization ranks; CD-informative documents: at least five references and at least five documents citing the document or its references within five years) |
| `outcome` | the outcome of the line: citations, foundation, extension or generalization (percentile ranks) |
| `document` | whose outcome: paper or patent |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `pairs` | pairs in the estimation |
| `change_decile_1_to_10` | linear contrast from decile 1 to decile 10: nine times the slope of the outcome (0-1) on the decile, with both deciles in the model (with the paper x patent term: at the mean decile of the other improbability) |
| `se` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s06_pairs/pair_lags.parquet`

51 rows. One row: one lag in years, the patent's filing year minus the paper's publication year: the number of pairs of Figure 3c,d with that lag.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `lag_years` | the patent's filing year minus the paper's publication year |
| `pairs` | pairs of Figure 3c,d with that lag |

### `si/s06_pairs/patent_group_profiles.parquet`

100 rows. One row: the patents of one group in one decile of their own improbability.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | citation window in years (5: patents filed 1980-2020; 10: patents filed 1980-2015) |
| `group` | PPP patents, non-PPP patents citing papers, other patents (patents citing no paper); and the PPP patents split by whether they cite a paper other than their own |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | patents |
| `mean` | mean citation percentile (0-1) of the patents of the group in the decile, over all filing years and sections |
| `se` | its standard error |
| `change` | mean minus the mean of decile 1 |
| `change_se` | standard error of the change |

### `si/s06_pairs/patent_group_slope_differences.parquet`

6 rows. One row: two groups of patents and one citation window.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | citation window in years (5: patents filed 1980-2020; 10: patents filed 1980-2015) |
| `comparison` | the two groups whose slopes are compared |
| `difference` | difference of the two slopes per standard deviation (0-1 scale) in one model of the three groups together (the slope and the level of each group, one set of fixed effects for filing year x CPC section); it need not equal the difference of two slopes of patent_group_slopes, each of which is estimated on its group alone |
| `se` | its standard error, clustered by filing year x CPC section |
| `p` | two-sided P value |

### `si/s06_pairs/patent_group_slopes.parquet`

10 rows. One row: one group of patents and one citation window.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | citation window in years (5: patents filed 1980-2020; 10: patents filed 1980-2015) |
| `group` | as in patent_group_profiles.parquet |
| `n` | patents |
| `slope_per_sd` | change of the citation percentile (0-1) per standard deviation of improbability, within filing year x CPC section, in a regression on the group's patents alone |
| `se` | its standard error, clustered by filing year x CPC section |
| `p` | two-sided P value |

### `si/s06_pairs/patent_lines_by_clock.parquet`

56 rows. One row: one of the patent's eight lines of Figure 3 c, d with the patent's window on one clock.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `clock` | the clock of the patent's five-year window, as labelled in the figure: filing (main), grant, public (first publication), and grant with the citations of granted patents only; then the filing clock and the two grant clocks again on the pairs whose patent was filed by 2013 (complete five-year filing windows) |
| `outcome` | the outcome of the line: citations, foundation, extension or generalization (percentile ranks) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `pairs` | pairs in the estimation |
| `change_decile_1_to_10` | linear contrast from decile 1 to decile 10: nine times the slope of the outcome (0-1) on the decile, with both deciles in the model |
| `se` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |
| `difference_8_10_vs_1_3` | deciles 8-10 minus deciles 1-3 of the adjusted cell means (0-1); empty where not estimated |
| `se_difference` | its standard error |
| `p_difference` | its two-sided P value |

### `si/s06_pairs/ppp_crossing_tests.parquet`

8 rows. One row: one domain and one outcome: the least favourable decile of the PPP documents against the most favourable of the others.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ppp_on_average` | whether PPP documents stand higher or lower than the others on the outcome, on average |
| `ppp_decile` | the decile of the PPP documents compared: their lowest mean where they stand higher on average, their highest where they stand lower |
| `ppp_mean` | mean rank of the PPP documents of that decile (0-1) |
| `ppp_n` | PPP documents of that decile |
| `other_decile` | the decile of the other documents compared: their highest mean (or lowest) |
| `other_mean` | mean rank of the other documents of that decile (0-1) |
| `other_n` | other documents of that decile |
| `difference` | ppp_mean minus other_mean |
| `se` | standard error of the difference of two independent means |
| `p` | two-sided P value |
| `same_decile_difference_decile_1` | PPP minus other documents within improbability decile 1 |
| `same_decile_difference_decile_10` | the same within decile 10 |

### `si/s06_pairs/ppp_decile_profiles.parquet`

160 rows. One row: the PPP documents, or all other documents, of one improbability decile of Figure 2's population, for one outcome.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `group` | PPP (the document belongs to a patent-paper pair) or other |
| `improbability_decile` | decile of improbability within year and field (papers) or filing year and CPC section (patents), 1 = most probable |
| `n` | documents with the outcome |
| `mean` | mean percentile rank of the outcome (0-1) |
| `se` | its standard error |
| `median` | median percentile rank |

### `si/s06_pairs/ppp_share_differences.parquet`

153 rows. One row: one comparison of PPP with non-PPP documents: a domain, a citation type, the documents compared, the PPP membership and the clock.

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `citation_type` | foundation, extension or generalization: the share of that type among the five-year citers |
| `documents_compared` | which documents enter: at least one reference (as in Figure 3 b), every cited document, the CD-informative documents (at least five references and at least five documents that cite the document or its references within five years, the documents on which the disruption index is taken), at least five references, articles only |
| `ppp_membership` | which documents count as PPP: any original link (as in Figure 3 b), the scored pairs, the adjusted list |
| `patent_clock` | patents: the clock of the five-year window (filing, grant, first publication); empty for papers |
| `role` | main (the comparison of Figure 3 b), every cited document (the same comparison without the condition of a reference), or check (every other row) |
| `ppp_documents` | PPP documents compared |
| `other_documents` | non-PPP documents compared |
| `cohort_cells` | cohort cells (the clusters of the standard error) |
| `difference_points` | mean share of PPP documents minus that of non-PPP documents, percentage points |
| `se_points` | its standard error, clustered by cohort cell |
| `p` | two-sided P value of the difference |
| `difference_within_cells_points` | the same difference within cohort cells (year x field or section), percentage points |
| `se_within_cells_points` | its standard error |
| `p_within_cells` | its two-sided P value |

### `si/s06_pairs/two_readings.parquet`

410,327 rows. One row: one document of a patent-paper pair of Figure 3's population (205,307 papers and 205,020 patents; 49 of them without the two scores).

Read by `notebooks/SI_S06_pairs.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `improbability` | the document's improbability: its own-domain score standardized among the paired documents of its cell (year x field, or filing year x CPC section) |
| `improbability_decile` | decile of the improbability within the cell |
| `own_score` | log pseudo-perplexity of the abstract under its own domain's chain (nats per token), O |
| `cross_score` | log pseudo-perplexity of the same abstract under the other domain's chain, X; the gap G is cross_score minus own_score |
| `checkpoint_gap_years` | years between the document's year and the other domain's checkpoint that scored it (1 = the usual lag of one year; more when a document paired with it is older, since the checkpoint predates every document of its pairs) |
| `own_percentile` | the own score as a percentile (0-100) of the scores of the document's own cohort (all documents of the domain) |
| `cross_percentile` | the cross score as a percentile (0-100) of the other domain's own scores of the cohort after the checkpoint |
| `cross_z` | unfamiliarity to the other domain: the cross score, with the age of the checkpoint taken out, standardized within the cell |
| `gap_z` | the gap G, with the age of the checkpoint taken out, standardized within the cell |
| `cross_decile` | decile of cross_z within the cell |

## si/s07_careers

### `si/s07_careers/agency_means.parquet`

18 rows. One row: the documents of one domain in one group (an agency or a kind of assignees), one measure.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `grouping` | funding agency (documents supported by exactly one of the NIH, the NSF and DARPA) or assignee (patents by the kinds of their assignees) |
| `group` | NIH, NSF or DARPA; Firms only, Universities only, or Firm and university |
| `measure` | log pseudo-perplexity (the natural logarithm of the pseudo-perplexity of the document's abstract, PPPL; the exponential of its mean is the geometric mean) or improbability (SD) |
| `n` | documents in the group |
| `mean` | mean of the measure over the group |
| `se` | its standard error, clustered by year and field or CPC section |

### `si/s07_careers/agency_tests.parquet`

18 rows. One row: two groups of one domain compared on one measure.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `grouping` | funding agency (documents supported by exactly one of the NIH, the NSF and DARPA) or assignee (patents by the kinds of their assignees) |
| `measure` | log pseudo-perplexity (the natural logarithm of the pseudo-perplexity of the document's abstract, PPPL; the exponential of its mean is the geometric mean) or improbability (SD) |
| `contrast` | the two groups, "A minus B" |
| `difference` | difference of the two means |
| `se` | its standard error, clustered by year and field or CPC section |
| `p` | two-sided P value |
| `difference_within` | the difference within year and field or CPC section (cell fixed effects) |
| `se_within` | its standard error, clustered by cell |
| `p_within` | its two-sided P value |
| `clusters` | cells (clusters) |

### `si/s07_careers/citing_team_checks.parquet`

112 rows. One row: one estimate of Figure 4 G, H under one sample or window choice: the change in an outcome of the citing teams per SD of improbability.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `check` | the sample or window choice, under the name the figure prints; the check that starts with "Main" is the estimate of Figure 4 G, H |
| `outcome` | early-career share, mid-career share or senior share of a document's five-year citing teams (points), or their median career age (years) |
| `estimate` | change per SD of improbability, within publication year x field or filing year x CPC section |
| `se` | standard error, clustered by cell |
| `p` | two-sided P value |
| `n` | cited documents in the regression (the slopes of PPP and of non-PPP documents come from one regression on the main sample and both carry its number) |

### `si/s07_careers/funded_citation_percentile.parquet`

20 rows. One row: the papers of the cohorts 2010-2020 in one decile of improbability that acknowledge a funder, or that acknowledge none.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `funding` | funded (the paper acknowledges at least one funder) or not funded |
| `improbability_decile` | decile of improbability within publication year and field, 1 = most probable |
| `n` | papers with a five-year citation percentile |
| `mean` | mean five-year citation percentile, on the 0-1 scale (the outcome of Figure 2 C) |
| `se` | its standard error |

### `si/s07_careers/funder_means.parquet`

35 rows. One row: the papers of the cohorts 2010-2020 that acknowledge one funder or group of funders, or one of two reference sets.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `funder` | the funder as OpenAlex names it, a group of funders (NIH with its institutes, NSF, DOE, DARPA, DoD research offices, HHMI, ERC, NSFC), or a reference set (Any funder, No funder) |
| `kind` | funder (one of the 25 funders outside the groups that the most papers acknowledge), group, or reference |
| `papers` | papers that acknowledge the funder |
| `mean` | mean improbability of those papers (SD within publication year and field) |
| `se` | its standard error |

### `si/s07_careers/funder_rates_by_decile.parquet`

90 rows. One row: the papers of the cohorts 2010-2020 in one decile of improbability, for one group of funders.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `funder` | a group of funders (NIH with its institutes, NSF, DOE, DARPA, DoD research offices, HHMI, ERC, NSFC) or Any funder |
| `improbability_decile` | decile of improbability within publication year and field, 1 = most probable |
| `papers` | papers in the decile |
| `observed_over_expected` | papers of the decile that acknowledge the funder, over the number expected from the rate of acknowledging it in each paper's year and field (1: as often as expected) |
| `se` | its standard error, clustered by year and field |

### `si/s07_careers/population_means.parquet`

4 rows. One row: the scored documents of one domain that have at least one reference, one measure: the dashed line of the figure.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `measure` | log pseudo-perplexity (the natural logarithm of the pseudo-perplexity of the document's abstract, PPPL; the exponential of its mean is the geometric mean) or improbability (SD) |
| `n` | documents (Figure 2 C, G draw those of them that have a five-year citation percentile, a few fewer) |
| `mean` | mean of the measure over these documents |

### `si/s07_careers/team_age_contrasts.parquet`

72 rows. One row: one contrast of Figure 4 A, D under one summary of the career age of the writing team, for one group of documents.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `summary` | how the team's career age is summarized: the median of its members (Figure 4), their mean, the youngest or the oldest member, the first or the last author or inventor |
| `contrast` | early-career or senior teams against mid-career teams, or the slope per ten years of the summary |
| `estimate` | difference in improbability (SD), within the cell, with the team size held fixed |
| `se` | standard error, clustered by cell |
| `p` | two-sided P value |
| `n` | documents in the regression |
| `n_group` | documents of the first kind of team (early career or senior); all documents for the slope |

### `si/s07_careers/team_age_curves.parquet`

264 rows. One row: one three-year bin of a summary of the career age of the writing team (30 years and more together), for one group of documents.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `summary` | how the team's career age is summarized: the median of its members (Figure 4), their mean, the youngest or the oldest member, the first or the last author or inventor |
| `career_age` | lower end of the bin (years); 30 holds 30 years and more |
| `n` | documents in the bin (every bin has at least 1,000, or 200 for PPP documents) |
| `mean` | mean improbability (SD), centred within the cell, with the team size held fixed |
| `se` | standard error |

### `si/s07_careers/team_age_summaries.parquet`

12 rows. One row: one summary of the career age of the writing team in one domain.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `summary` | how the team's career age is summarized: the median of its members (Figure 4), their mean, the youngest or the oldest member, the first or the last author or inventor |
| `documents` | documents for which the summary exists |
| `share_of_documents` | their share of the documents with a team career age |
| `mean_career_age` | mean of the summary over the documents (years) |
| `early_career_share` | share of teams the summary calls early-career (5 years or less) |
| `senior_share` | share it calls senior (20 years or more) |
| `rank_correlation_with_median` | Spearman correlation with the median of the team's members |
| `single_member_share` | share of the documents with one author or inventor |

### `si/s07_careers/team_trait_densities.parquet`

4,800 rows. One row: one point of a Gaussian kernel density estimate of a trait of the writing teams.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `trait` | the team's median career age (years), its size (members) or the share of its members who are scientist-inventors |
| `value` | value of the trait |
| `density` | estimated density; for the scientist-inventor share, estimated on the teams whose share lies strictly between 0 and 1 (the teams with none and with only scientist-inventors are counted in team_trait_notes) |

### `si/s07_careers/team_trait_histograms.parquet`

410 rows. One row: one bar of a histogram of a trait of the writing teams.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `trait` | the team's median career age (years), its size (members) or the share of its members who are scientist-inventors |
| `bin_left` | left edge of the bar |
| `bin_width` | width of the bar |
| `density` | share of the documents in the bar divided by its width; for the scientist-inventor share, the share among the teams whose share lies strictly between 0 and 1 (the teams with none and with only scientist-inventors are counted in team_trait_notes) |

### `si/s07_careers/team_trait_notes.parquet`

6 rows. One row: one panel of the figure of the distributions: its axis and the two lines printed in it.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `trait` | the team's median career age (years), its size (members) or the share of its members who are scientist-inventors |
| `axis_label` | label of the horizontal axis |
| `axis_minimum` | left end of the axis |
| `axis_maximum` | right end of the axis |
| `note_all_documents` | the line on all documents: the share beyond the axis (empty when there is none), or the shares of teams without and with only scientist-inventors |
| `note_ppp_documents` | the same for PPP documents |

### `si/s07_careers/writing_team_contrasts.parquet`

28 rows. One row: one contrast of Figure 4 A-F for one group of documents: a difference in mean improbability between two kinds of writing teams.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `attribute` | the trait of the team: career age, team size or scientist-inventors (their number on the team, among the teams with at least one) |
| `contrast` | the two kinds of teams compared (early career: median career age of 5 years or less; senior: 20 or more) |
| `estimate` | difference in improbability (SD), within publication year x field or filing year x CPC section; for career age and scientist-inventors with the team size held fixed |
| `se` | standard error, clustered by cell |
| `p` | two-sided P value |
| `n` | documents in the regression: every document with a team career age (career age), the teams in the two smallest and in the two largest bins of team size (team size), the teams with at least one scientist-inventor (scientist-inventors) |
| `n_first_group` | documents of the kind of team named first |

### `si/s07_careers/writing_teams_fine_bins.parquet`

211 rows. One row: one bin of a trait of the writing team for one group of documents: the mean improbability of its documents.

Read by `notebooks/SI_S07_careers.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `population` | all documents, or PPP documents (those of a patent-paper pair) |
| `attribute` | career age, team size or scientist-inventor share (the share of the members who are scientist-inventors, over every team; Figure 4 C, F count the scientist-inventors of the teams with at least one) |
| `value` | the bin: the centre of a two-year bin of the team's median career age (1: under two years; ages under 50), the number of members, or the centre of a 0.2-wide bin of the share of the members who are scientist-inventors (0.1: under 0.2, the teams with none included; 0.9: 0.8 and more) |
| `n` | documents in the bin (at least 1,000 for all documents and 200 for PPP documents; team sizes up to the first size with fewer) |
| `mean` | mean improbability (SD), centred within the cell; along career age and the share with the team size held fixed |
| `se` | standard error |

## si/s08_examiners

### `si/s08_examiners/examiner_citations.parquet`

150 rows. One row: the patents of one group in one decile of their own improbability, one window and one type of citation.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `citation_type` | all types, or foundation, extension or generalization (by type for five years only) |
| `group` | PPP patents (those of a patent-paper pair), non-PPP patents citing papers, or other patents (citing no linked paper) |
| `improbability_decile` | decile of the cited patent's own improbability within filing year and CPC section, 1 = most probable |
| `patents` | patents filed in the years of the window, cited or not |
| `mean` | examiner-added citations per patent within the window |
| `se` | its standard error, clustered by filing year and CPC section |

### `si/s08_examiners/examiner_clock_slopes.parquet`

12 rows. One row: the slope of the examiner-added share on the patent's own improbability on one patent clock, for one group of patents or the difference of two.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `clock` | the date that starts the five-year window and dates the citing patents: filing (the main clock), grant or public (first publication) |
| `term` | all patents (one slope), non-PPP patents and PPP patents (one model with the interaction; here the patents of the pairs whose two documents are scored, a narrower group than the PPP patents of examiner_share and examiner_slopes, which are all patents with a paired paper), or their difference |
| `estimate` | percentage points of the examiner-added share of the five-year citations per SD of improbability, within year and CPC section, citation-weighted |
| `se` | standard error, clustered by year and CPC section |
| `p` | two-sided P value |
| `n` | patents with a five-year citation of recorded source |

### `si/s08_examiners/examiner_share.parquet`

60 rows. One row: the patents of one group in one decile that received a citation of recorded source in one window.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `group` | PPP patents (those of a patent-paper pair), non-PPP patents citing papers, or other patents (citing no linked paper) |
| `improbability_decile` | decile of the cited patent's own improbability within filing year and CPC section, 1 = most probable |
| `patents` | patents with at least one citation of recorded source in the window (a citation of recorded source is one whose source PatentsView records: the examiner, the applicant or another source) |
| `citations` | their citations of recorded source |
| `share_percent` | percent of those citations added by examiners (citation-weighted) |
| `se` | its standard error, clustered by filing year and CPC section |

### `si/s08_examiners/examiner_share_by_clock.parquet`

60 rows. One row: one decile of the patent's own improbability on one patent clock, for all patents or PPP patents.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `clock` | the date that starts the five-year window and dates the citing patents: filing (the main clock), grant or public (first publication) |
| `group` | all patents or PPP patents (here the patents of the pairs whose two documents are scored, a narrower group than the PPP patents of examiner_share and examiner_slopes, which are all patents with a paired paper) |
| `improbability_decile` | decile of the cited patent's own improbability within filing year and CPC section, 1 = most probable (year of the clock) |
| `difference_points` | examiner-added share of the five-year citations of recorded source against decile 1, within year and CPC section, citation-weighted (percentage points) |
| `se` | its standard error, clustered by year and CPC section (0 for decile 1) |
| `share_decile1_percent` | the examiner-added share in decile 1 (percent), repeated on the ten rows |

### `si/s08_examiners/examiner_slopes.parquet`

49 rows. One row: the slope of one group of patents on the patent's own improbability, or the difference of two slopes, for one measure, window and type of citation.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `measure` | examiner-added citations per patent (all patents with a window), or the examiner-added share of the citations of recorded source (citation-weighted) |
| `citation_type` | all types, or foundation, extension or generalization (by type for five years only) |
| `term` | a group of patents, or "A minus B" for the difference of the slopes of two groups |
| `estimate` | change per SD of the patent's improbability within filing year and CPC section, from one model interacting improbability with the three groups ('all patents': one slope) |
| `se` | standard error, clustered by filing year and CPC section |
| `p` | two-sided P value |
| `n` | patents in the model (counts: every patent of the window's filing years; share: those with a citation of recorded source); for the share, the row of a single group carries that group's patents |
| `unit` | citations per SD, or percentage points per SD |

### `si/s08_examiners/pair_share_by_decile.parquet`

40 rows. One row: the pairs in one decile of the improbability of the paired paper or of the patent, on one window.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `improbability` | whose improbability the deciles are of: the paired paper or the patent |
| `improbability_decile` | decile of that improbability among the pairs, 1 = most probable |
| `pairs` | pairs in the decile |
| `share_percent` | percent of the PPP patents' citations of recorded source added by examiners (citation-weighted) |
| `se` | its standard error |

### `si/s08_examiners/pair_share_slopes.parquet`

4 rows. One row: one coefficient of the model of the examiner-added share of the PPP patents with both improbabilities of the pair, on one window.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `term` | patent improbability or paired paper improbability (each standardized among the pairs) |
| `estimate` | percentage points of the examiner-added share per SD, within filing year and CPC section, weighted by the patent's citations of recorded source (counted in full for each of its pairs) |
| `se` | standard error, clustered by paper and patent |
| `p` | two-sided P value |
| `pairs` | pairs in the model |

### `si/s08_examiners/paired_paper_slopes.parquet`

10 rows. One row: one coefficient of a model of the examiner-added share among PPP patents, on one window.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `model` | the patent's improbability alone, the paired paper's alone, both in one model, or the paired paper's with the patent's number of citations held fixed (in bins) |
| `term` | patent improbability (on the scale of all patents) or paired paper improbability (standardized among the pairs) |
| `estimate` | percentage points of the examiner-added share of the citations of recorded source per SD, within filing year and CPC section |
| `se` | standard error, clustered by filing year and CPC section |
| `p` | two-sided P value |
| `pairs` | pair observations in the model (each pair once; a patent's citations are split equally among its paired papers) |

### `si/s08_examiners/premium_by_source.parquet`

6 rows. One row: the citations of the PPP patents from one source (who added the citation), on one window.

Read by `notebooks/SI_S08_examiners.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | years after filing in which the citations are counted: 5 (patents filed 2001-2020) or 10 (filed 2001-2015) |
| `source` | who added the citation, as PatentsView records it: examiner, applicant, or other (another recorded source); citations without a recorded source are not counted |
| `share_of_citations` | the source's share of the PPP patents' citations of recorded source (0 to 1; the three add up to 1) |
| `citations_per_sd` | additional citations from this source per SD of the paired paper's improbability, within filing year and CPC section |
| `citations_per_sd_se` | its standard error, clustered by paper and patent |
| `premium_share` | the source's share of the additional citations: its citations_per_sd over the sum of the three |
| `excess` | citations_per_sd minus share_of_citations times the sum of the three: above zero when the source adds more of the additional citations than of the citations of recorded source |
| `excess_se` | its standard error |
| `excess_p` | two-sided P value of the excess |
| `marginal_share` | the source's share of an additional citation in general: the slope of its citations on all citations of the patent, within filing year and CPC section |
| `marginal_share_se` | its standard error |
| `premium_minus_marginal` | premium_share minus marginal_share: above zero when the source adds more of the additional citations than of an additional citation in general |
| `premium_minus_marginal_se` | its standard error |
| `premium_minus_marginal_p` | its two-sided P value |
| `pairs` | pair observations in the model |
| `citations` | their citations of recorded source |

## si/s09_encoders

### `si/s09_encoders/breaks_at_zero.parquet`

10 rows. One row: one chain on one clock.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `chain` | the annual chain of checkpoints: OA_BERT and OA_SciBERT (papers), Pat_BERT and Pat_PatBERT (patents, cohorts by grant year), Pat_BERT_filing and Pat_PatBERT_filing (patents, cohorts by filing year) |
| `clock` | the document's year used for the distance |
| `training_clock` | True when the clock is the one the chain's cohorts were dated by |
| `jump` | gap of the adjusted score at distance 0 between two straight lines fitted to the 8 years before and the 9 years from 0 on (log pseudo-perplexity) |
| `slope_before` | slope of the line before 0, per year |
| `slope_after` | slope of the line from 0 on, per year |
| `pseudo_perplexity_change_percent` | the jump as a relative change of the pseudo-perplexity, 100 (exp(jump) - 1) |
| `jump_in_sd` | the jump divided by a standard deviation of log pseudo-perplexity among scored documents: one value for the paper chains (0.542) and one for the patent chains (0.443), not each chain's own |

### `si/s09_encoders/chain_contrasts.parquet`

96 rows. One row: one of the sixteen lines under one combination of chains: deciles 8-10 against deciles 1-3.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `specification` | the chains that supply the two improbabilities: the manuscript (the primary chains OA_BERT and Pat_BERT_filing; "Primary" in the table of the SI); BERT-base, grant-year patent chain (OA_BERT, Pat_BERT); domain models (OA_SciBERT, Pat_PatBERT); SciBERT for the papers alone (OA_SciBERT, Pat_BERT_filing); BERT for Patents alone (OA_BERT, Pat_PatBERT); and "the manuscript, all pairs" (the primary chains on the 245,876 pairs of Figure 3 C, D rather than on the 191,681 with a decile under every chain) |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `pairs` | pairs in the estimation |
| `difference_points` | deciles 8-10 minus deciles 1-3, percentile points |
| `se_points` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s09_encoders/chain_line_ends.parquet`

96 rows. One row: one of the sixteen lines under one combination of chains: decile 10 against decile 1.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `specification` | the chains that supply the two improbabilities: the manuscript (the primary chains OA_BERT and Pat_BERT_filing; "Primary" in the table of the SI); BERT-base, grant-year patent chain (OA_BERT, Pat_BERT); domain models (OA_SciBERT, Pat_PatBERT); SciBERT for the papers alone (OA_SciBERT, Pat_BERT_filing); BERT for Patents alone (OA_BERT, Pat_PatBERT); and "the manuscript, all pairs" (the primary chains on the 245,876 pairs of Figure 3 C, D rather than on the 191,681 with a decile under every chain) |
| `paper_chain` | the chain that scores the papers |
| `patent_chain` | the chain that scores the patents |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `pairs` | pairs in the estimation |
| `difference_points` | decile 10 minus decile 1, percentile points |
| `se_points` | its standard error, clustered by paper and by patent |
| `p` | two-sided P value |

### `si/s09_encoders/chain_lines.parquet`

960 rows. One row: one of the sixteen lines of Figure 3 C, D under one combination of chains, at one decile.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `specification` | the chains that supply the two improbabilities: the manuscript (the primary chains OA_BERT and Pat_BERT_filing; "Primary" in the table of the SI); BERT-base, grant-year patent chain (OA_BERT, Pat_BERT); domain models (OA_SciBERT, Pat_PatBERT); SciBERT for the papers alone (OA_SciBERT, Pat_BERT_filing); BERT for Patents alone (OA_BERT, Pat_PatBERT); and "the manuscript, all pairs" (the primary chains on the 245,876 pairs of Figure 3 C, D rather than on the 191,681 with a decile under every chain) |
| `document` | whose outcome: paper or patent |
| `outcome` | citations (five-year citation rank), foundation, extension or generalization (rank of the share of that type among five-year citations) |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `improbability_decile` | decile of that improbability |
| `change_points` | adjusted mean rank at the decile minus that at decile 1, percentile points (Figure 3's model) |

### `si/s09_encoders/paired_documents_by_chain.parquet`

806,902 rows. One row: one paired document under one chain: the papers and the patents of the patent-paper pairs (papers published and patents filed 1980-2020, both with a reference) that every one of these five chains scored, 157,097 papers and 164,236 patents.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `document` | a running number of the document within its domain |
| `year` | publication year (papers) or filing year (patents) |
| `chain` | the chain whose scores are used: OA_BERT or OA_SciBERT (papers); Pat_BERT_filing, Pat_BERT or Pat_PatBERT (patents) |
| `improbability` | the chain's score standardized among these paired documents within the cell (year x field, or filing year x CPC section); missing for 67 papers and 221 patents |
| `improbability_decile` | its decile within the cell, among these documents; missing for 1,151 papers and 358 patents |

### `si/s09_encoders/score_profiles.parquet`

510 rows. One row: one chain on one clock at one distance between the checkpoint and the document.

Read by `notebooks/SI_S02_improbability.ipynb` and `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `chain` | the annual chain of checkpoints: OA_BERT and OA_SciBERT (papers), Pat_BERT and Pat_PatBERT (patents, cohorts by grant year), Pat_BERT_filing and Pat_PatBERT_filing (patents, cohorts by filing year) |
| `clock` | the document's year used for the distance: publication (papers), grant or filing (patents) |
| `training_clock` | True when the clock is the one the chain's cohorts were dated by |
| `checkpoint_minus_document_year` | checkpoint year minus document year (Delta), from -25 to 25; at -1 the checkpoint is the one that scores the document in the paper |
| `scores` | scores averaged (a document is scored by every checkpoint) |
| `documents` | distinct documents among them (1,000 sampled documents per domain, 1980-2020) |
| `pseudo_perplexity` | geometric mean of the pseudo-perplexity |
| `mean_log_pseudo_perplexity` | mean log pseudo-perplexity (its logarithm) |
| `residual` | mean log pseudo-perplexity with the document and the checkpoint-year effects removed (the adjusted score) |

### `si/s09_encoders/year_matrix.parquet`

12,300 rows. One row: one chain, one cohort of documents and one checkpoint.

Read by `notebooks/SI_S09_encoders.ipynb`.

| column | meaning |
| --- | --- |
| `chain` | the annual chain of checkpoints: OA_BERT and OA_SciBERT (papers), Pat_BERT and Pat_PatBERT (patents, cohorts by grant year), Pat_BERT_filing and Pat_PatBERT_filing (patents, cohorts by filing year) |
| `document_year` | the documents' year on the chain's training clock |
| `checkpoint_year` | the year of the checkpoint that scores them |
| `residual` | mean log pseudo-perplexity of the cohort under the checkpoint, document and checkpoint-year effects removed |

## si/s10_robustness

### `si/s10_robustness/background_citation_model.parquet`

24 rows. One row: one model whose unit is a citation of a paired patent, once for each pair of that patent: a rate at decile 10 of an improbability against decile 1.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | whose improbability decile: that of the paired paper or of the patent itself (both sets of deciles are in the model) |
| `citing_patents` | all (every citation with a background) or outsiders |
| `rate` | the outcome of the citation, as in background_rates_by_decile |
| `controls` | what the model holds fixed besides the cited patent's cohort cell and the citing patent's filing year: none, or the logarithm of the length of the citing background and whether the applicant added the citation |
| `citations` | rows the model is fitted on: the citations with a background, each once for every pair of the cited patent (a patent paired with two papers gives two rows per citation, one in the decile of each paper) |
| `change` | change of the rate from decile 1 to decile 10, in percentage points |
| `change_se` | its standard error, clustered by paper and by cited patent |
| `change_ci_low` | lower end of the 95% interval |
| `change_ci_high` | upper end of the 95% interval |
| `change_p` | two-sided P value of the change |

### `si/s10_robustness/background_coverage.parquet`

11 rows. One row: one count of the citations to the paired patents of Figure 3 C and of the patents that make them (the background sections are those of the full text of U.S. patents in sections, the public dataset allenai/us-patents).

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `count` | what is counted: the pairs and their patents; the citations a paired patent receives within five years of filing, in all, from a citing patent whose background section is on record, from outsiders (citing patents that share no assignee and no inventor with it), with a background that names the paired patent by its number, with a background that names a limit where it names the patent; the citing patents; the paired patents cited or named |
| `n` | the count |

### `si/s10_robustness/background_coverage_by_decile.parquet`

10 rows. One row: the citations to the paired patents whose paper is in one decile of paper improbability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable); a patent with several papers is counted in the decile of its first pair |
| `citations` | citations within five years |
| `with_background_percent` | of them, the share whose citing patent has a background section on record, in percent |
| `median_background_words` | median length of those backgrounds, in words |
| `names_patent_percent` | share of those backgrounds that name the paired patent by its number, in percent |
| `limit_given_named_percent` | share of the backgrounds naming the patent that name a limit where they name it, in percent |
| `outsider_percent` | share of the citations with a background that come from outsiders, in percent |

### `si/s10_robustness/background_rates_by_decile.parquet`

120 rows. One row: the pairs of one improbability decile: one rate of the backgrounds of the patents citing the paired patent, over all citing patents or over outsiders.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | whose improbability decile: that of the paired paper or of the patent itself |
| `citing_patents` | all (every citing patent with a background) or outsiders (those that share no assignee and no inventor with the cited patent) |
| `rate` | names the paired patent (the share of the citations whose background names the paired patent by its number), names a limit where it names the patent (the share whose background names a limit in the sentence with the number or the three sentences after it), or names a limit, among backgrounds naming the patent (the second over the first) |
| `improbability_decile` | decile of that improbability among the paired documents (1 = most probable) |
| `pairs` | pairs of the decile for which the rate is defined |
| `mean_percent` | mean over the pairs of the paired patent's rate, in percent |
| `se` | its standard error, clustered by paper and by cited patent |
| `ci_low` | lower end of the 95% interval |
| `ci_high` | upper end of the 95% interval |
| `change` | change of the mean from decile 1, in percentage points |
| `change_se` | its standard error |
| `change_ci_low` | lower end of its 95% interval |
| `change_ci_high` | upper end of its 95% interval |
| `change_p` | two-sided P value of the change (none at decile 1) |

### `si/s10_robustness/citation_gap_ladder.parquet`

10 rows. One row: one step from all scored papers to the pairs of Figure 3 C: the papers (or pairs) of the step and the gap in the paper's five-year citation percentile between improbable and probable papers.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `row` | the step, 1 to 10 |
| `step` | what the step is: the papers or pairs it holds, the deciles it uses, or the adjustment |
| `unit` | papers (errors clustered by publication year and field) or pairs (by paper and by patent) |
| `n` | papers or pairs of the step |
| `mean_citation_percentile` | mean five-year citation percentile of the papers |
| `sd_citation_percentile` | its standard deviation |
| `deciles_8_10_minus_1_3` | mean citation percentile in improbability deciles 8-10 minus that in deciles 1-3, in percentile points (in the last step: with the patent's improbability decile and both cohort cells held fixed) |
| `se_8_10_minus_1_3` | its standard error |
| `decile_10_minus_1` | decile 10 minus decile 1, in percentile points |
| `se_10_minus_1` | its standard error |
| `top5_deciles_1_3_percent` | share of the papers of deciles 1-3 in the top 5% of their field and year by citations, in percent |
| `top5_deciles_8_10_percent` | the same share in deciles 8-10 (in the adjusted step: the share of deciles 1-3 plus the adjusted difference) |
| `top5_ratio` | the share in deciles 8-10 over that in deciles 1-3 |
| `top5_decile_1_percent` | the share in decile 1 |
| `top5_decile_10_percent` | the share in decile 10 (adjusted in the same way in the last step) |
| `top5_ratio_10_vs_1` | decile 10 over decile 1 |

### `si/s10_robustness/citation_windows.parquet`

46 rows. One row: one result of the main text on one citation window and sample.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `result` | the result of the main text |
| `sample` | the documents: papers of a range of cohorts; the patents filed early enough to have a ten-year window (1980-2015, every observed citing year) or with complete windows (1980-2008, citing years to 2018); the documents of a domain with one citation type; or a group of patents |
| `window` | the citation window (for the citation types, the two windows compared) |
| `estimate` | the estimate, in the unit of the column unit: for Figure 2, deciles 8-10 minus 1-3 of improbability in the mean rank of the citation count of the window, the count ranked within the cohort cell (publication year x field, filing year x CPC section) among the documents of the analysis, so that the five-year value is close to, not equal to, the contrast of Figure 2's percentile; for the citation types, the rank correlation of a document's rank between the two windows; for Figure 3 and Figure 4i, the slope per standard deviation of the patent's improbability |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | documents in the estimate |
| `unit` | unit of the estimate |

### `si/s10_robustness/citers_by_decile.parquet`

40 rows. One row: the papers or the patents of the pairs in one decile of the improbability that orders the pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `improbability_decile` | decile of that improbability, 1 to 10 |
| `pairs` | pairs in the decile |
| `median_citers` | median number of citing documents within five years |
| `sd_foundation_rank` | standard deviation of the Foundation rank (0-1 scale) |
| `sd_extension_rank` | standard deviation of the Extension rank |
| `sd_generalization_rank` | standard deviation of the Generalization rank |

### `si/s10_robustness/cohort_contrasts.parquet`

17 rows. One row: the patents filed in one year, as observed.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `filing_year` | filing year |
| `record_years` | years from filing to the end of the data |
| `complete_window` | whether the five-year window of the cohort is complete |
| `patents` | patents |
| `mean_citations` | mean five-year citations |
| `share_uncited` | share without a citation |
| `contrast_points` | Figure 2g's contrast within the cohort: mean citation percentile of improbability deciles 8-10 minus 1-3 |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `mean_deciles_1_3` | mean percentile of deciles 1-3 (points) |
| `mean_deciles_8_10` | mean percentile of deciles 8-10 |
| `documents` | patents in the contrast |

### `si/s10_robustness/cohort_examiner_slopes.parquet`

51 rows. One row: one group of the patents filed in one year, as observed.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `filing_year` | filing year |
| `record_years` | years from filing to the end of the data |
| `complete_window` | whether the five-year window of the cohort is complete |
| `group` | PPP patents, non-PPP patents citing papers or other patents |
| `estimate` | Figure 4i's slope within the cohort: examiner-added citations per standard deviation of improbability |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents in the model |
| `patents` | patents of the group |
| `examiner_per_patent` | mean examiner-added citations per patent |
| `examiner_share_of_the_coded` | their share of the citations with a recorded source (%) |

### `si/s10_robustness/complete_windows_estimates.parquet`

108 rows. One row: one patent-side estimate of a main figure on one set of filing cohorts.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the figure the estimate belongs to: a main figure, or Figure S12c (the figure on the pace of accumulation in the Supplementary Materials), with its panel letters in lower case |
| `block` | the group of rows the estimate belongs to in the table |
| `line` | the row: an outcome, a career stage or a group of patents |
| `kind` | estimate; difference (between two groups); level (a share at a decile, without a test) |
| `unit` | unit of the estimate |
| `sample` | all cohorts (the main analysis: filed 1980-2020; Figure S12: 1980-2005; Figure 4i: 2001-2020), complete windows (filed through 2013; Figure S12: through 1998) or incomplete windows (the cohorts after those) |
| `estimate` | the estimate, in the unit of the column unit |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents or pairs in the estimate (Figure S12c: the patents followed over twenty years; the levels: patents of the decile) |

### `si/s10_robustness/cutoff_contrasts.parquet`

32 rows. One row: one outcome of Figure 2g-j on the filings from 1980 to a last year.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `last_filing_year` | the last filing year included |
| `first_filing_year` | the first |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `contrast_points` | mean percentile of improbability deciles 8-10 minus 1-3 (percentile points) |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `mean_deciles_1_3` | mean percentile of deciles 1-3 (points) |
| `mean_deciles_8_10` | mean percentile of deciles 8-10 |
| `documents` | patents in the contrast |

### `si/s10_robustness/cutoff_examiner_slopes.parquet`

24 rows. One row: one group of patents on the filings from 2001 to a last year.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `last_filing_year` | the last filing year included |
| `first_filing_year` | the first |
| `group` | PPP patents, non-PPP patents citing papers or other patents |
| `estimate` | Figure 4i's slope: examiner-added citations per standard deviation of improbability |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents in the model |
| `patents` | patents of the group |
| `examiner_per_patent` | mean examiner-added citations per patent |

### `si/s10_robustness/family_estimates.parquet`

66 rows. One row: one patent-side estimate of a main figure on one sample.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the figure the estimate belongs to, with its panel letters in lower case |
| `block` | the group of rows the estimate belongs to in the table |
| `line` | the row: an outcome, a career stage or a group of patents |
| `sample` | all (the main analysis), first members (the first-filed patent of each family; for Figure 3 the pairs whose patent is one), first members, re-ranked (improbability standardized again among them), or clustered by family (all pairs, errors clustered by family) |
| `estimate` | the estimate, in the unit of the column unit |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents (Figure 2, Figure 4i) or pairs (Figure 3) in the estimate |
| `unit` | unit of the estimate |

### `si/s10_robustness/five_year_window_by_filing_year.parquet`

52 rows. One row: the patents filed in one year.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `population` | all utility patents, or the analysis population (scored, with a CPC section and a reference) |
| `filing_year` | filing year |
| `record_years` | years from filing to the end of the data (2025) |
| `patents` | patents |
| `complete_window` | whether the five-year window of the cohort is complete |
| `share_granted_by_2025` | share of the cohort itself expected to be granted by the end of the data, from the grant lags (0-1) |
| `expected_share_observed` | share of its five-year citations expected to be observed, from the grant lags (0-1) |
| `mean_citations` | mean five-year citations as observed |
| `relative_to_last_complete_cohort` | that mean against the mean of the 2013 filings |
| `relative_to_reference_cohorts` | that mean against the mean of the filings of 2008-2013 |
| `share_uncited` | share of the patents without a citation in the window |
| `mean_examiner_added` | mean examiner-added citations in the window |
| `examiner_share_of_the_coded` | examiner-added citations as a share of those with a recorded source (0-1) |
| `with_types` | patents with Foundation, Extension and Generalization shares |
| `mean_foundation` | mean Foundation share |
| `mean_extension` | mean Extension share |
| `mean_generalization` | mean Generalization share |
| `pooled_foundation` | Foundation share of the pooled citing pairs |
| `pooled_extension` | the same for Extension |
| `pooled_generalization` | the same for Generalization |
| `lag0_relative` | citers per patent at lag 0 (years from filing to the citing filing) against the filings of 2008-2013 |
| `lag1_relative` | citers per patent at lag 1 (years from filing to the citing filing) against the filings of 2008-2013 |
| `lag2_relative` | citers per patent at lag 2 (years from filing to the citing filing) against the filings of 2008-2013 |
| `lag3_relative` | citers per patent at lag 3 (years from filing to the citing filing) against the filings of 2008-2013 |
| `lag4_relative` | citers per patent at lag 4 (years from filing to the citing filing) against the filings of 2008-2013 |
| `lag5_relative` | citers per patent at lag 5 (years from filing to the citing filing) against the filings of 2008-2013 |

### `si/s10_robustness/foundation_number_and_share.parquet`

2 rows. One row: the papers or the patents of the pairs of the five-year window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `pairs` | pairs of the five-year window |
| `correlation` | correlation, over the pairs, of the two Foundation ranks of the document: the percentile of its number of five-year Foundation citations and the percentile of its Foundation share, both among the cited documents of its cohort cell |

### `si/s10_robustness/grant_citation_agreement.parquet`

20 rows. One row: one outcome on the two citation records, among a set of patents that both records observe.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `patents_granted_or_filed` | the patents compared: filed 1980-2013 (every patent whose five-year window is complete on both clocks: filed through 2013 and granted through 2020), those of them granted in a range of years, or filed 2014-2020 (granted through 2020; the window on the filing clock is incomplete) |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `n` | patents with the outcome on both records |
| `spearman` | Spearman's correlation of the outcome between the two records |
| `spearman_within_cells` | the same within filing year x CPC section |
| `mean_citers_main` | mean citing patents within five years on the main record |
| `mean_citers_granted` | the same on the granted-citation record |

### `si/s10_robustness/grant_citation_contrasts.parquet`

109 rows. One row: the contrast of Figure 2g-j (deciles 8-10 minus 1-3 of patent improbability) for one outcome in one sample.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value; deciles by grant year: improbability deciles cut within grant year x CPC section; rank by grant year: the count ranked within grant year x CPC section; granted 1980-2000, 2001-2013, 2014-2020: the long range by grant period |
| `cpc_section` | all, or one CPC section (A to H) |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `contrast_points` | mean percentile of deciles 8-10 minus that of deciles 1-3 (percentile points) |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `patents` | patents |

### `si/s10_robustness/grant_citation_estimates.parquet`

224 rows. One row: one patent-side estimate of a main figure on one citation record and sample.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the figure the estimate belongs to, with its panel letters in lower case |
| `block` | the group of rows the estimate belongs to in the table |
| `line` | the row: an outcome, a career stage or a group of patents |
| `window_years` | the citation window in years (5; 10 for the ten-year window of the examiner-added citations) |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value |
| `estimate` | the estimate, in the unit of the column unit |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents (Figure 2: those with the outcome of the line; Figure 4i, citations: the patents of the pooled model of the three groups; Figure 4i, share: the patents of the group of the line with a citation whose source is recorded) or pairs (Figure 3) in the estimate |
| `unit` | unit of the estimate |

### `si/s10_robustness/grant_citation_examiner_deciles.parquet`

120 rows. One row: the patents of one group in one decile of their own improbability: their examiner-added citations on one window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value |
| `window_years` | the citation window in years |
| `group` | PPP patents, non-PPP patents citing papers or other patents |
| `measure` | examiner-added citations per patent, or their share of the citations whose source is recorded (%) |
| `improbability_decile` | decile of the patent's improbability, 1 to 10 |
| `mean` | the mean |
| `se` | its standard error |
| `patents` | patents (for the share, those with a citation whose source is recorded) |

### `si/s10_robustness/grant_citation_examiner_samples.parquet`

16 rows. One row: the patents whose examiner-added citations are counted, in one sample and window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value; added patents: the patents of the long range that the main analysis of Figure 4i does not hold (filed before 2001, its first filing cohort). On the ten-year window the cohorts with complete windows are those filed through 2008 and the rows named incomplete windows or filed 2014-2020 hold the filings of 2009-2015 (see filing_years) |
| `window_years` | the citation window in years |
| `cohorts_by` | the clock of the citation window: filing year (main record) or grant year (granted citations) |
| `filing_years` | the filing years of the patents |
| `grant_years` | their grant years (on the granted record from 2002, the first grants whose citing patents record who added a citation) |
| `patents` | patents |
| `with_a_coded_citation` | patents with a citation whose source (applicant or examiner) is recorded |
| `examiner_added_per_patent` | mean examiner-added citations per patent |
| `coded_per_patent` | mean citations with a recorded source per patent |
| `examiner_share_percent` | examiner-added citations as a share of those with a recorded source (%) |

### `si/s10_robustness/grant_citation_lines.parquet`

160 rows. One row: one line of Figure 3c,d (its change from decile 1 to decile 10) in one sample of pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value; pairs on both records: the main record on the pairs that the granted-citation record also observes; grant-year cells: the patent in its grant year x CPC section |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `difference_points` | decile 10 minus decile 1 of the mean percentile rank (percentile points) |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `pairs` | pairs in the estimate |

### `si/s10_robustness/grant_citation_pair_samples.parquet`

10 rows. One row: one sample of pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value (as in grant_citation_lines) |
| `pairs` | pairs |
| `papers` | distinct papers |
| `patents` | distinct patents |
| `patent_filing_years` | the patents' filing years |
| `patent_grant_years` | the patents' grant years |
| `pairs_with_a_patent_filed_from_2014` | pairs whose patent was filed from 2014 |

### `si/s10_robustness/grant_citation_profiles.parquet`

160 rows. One row: the patents of one improbability decile in one sample, for one outcome.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the citation record and the patents or pairs: main record (filing clock, citations of granted patents and of pre-grant publications) on all cohorts, on the cohorts with complete windows (filed through 2013) or with incomplete windows (2014-2020); granted citations (grant clock) on the same patents or pairs, on the complete-window cohorts, on the long range (every patent granted through 2020), on the patents filed 2014-2020, or another sample named in the value |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `improbability_decile` | decile of patent improbability, 1 to 10 |
| `n` | patents |
| `mean` | mean percentile rank of the outcome (0-1) |
| `se` | its standard error |

### `si/s10_robustness/grant_citation_records_by_period.parquet`

4 rows. One row: the patents of the long range granted in one period.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `period` | grant years |
| `patents` | patents |
| `filed_from_2014` | of which filed from 2014 |
| `mean_granted_citers` | mean citing granted patents within five years of the grant |
| `mean_citers_with_publications` | mean citing patents on the same clock when citations of the pre-grant publication are added |
| `share_of_citers_kept` | the first as a share of the second (0-1) |
| `share_without_a_granted_citer` | share of the patents without a citing granted patent in the window |
| `with_citation_types_granted` | patents with Foundation, Extension and Generalization ranks on the granted-citation record |

### `si/s10_robustness/grant_citation_samples.parquet`

8 rows. One row: one sample of patents.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the sample, under the names of the estimates; the first row is the population |
| `patents` | patents |
| `filing_years` | their filing years |
| `grant_years` | their grant years |
| `with_citation_percentile_main` | patents with a citation percentile on the main record |
| `with_citation_types_main` | patents with Foundation, Extension and Generalization ranks on the main record |
| `with_citation_percentile_granted` | patents with a citation percentile on the granted-citation record |
| `with_citation_types_granted` | patents with the three ranks on the granted-citation record |
| `share_with_a_granted_citer` | share of the patents cited by a granted patent within five years of their grant (0-1) |

### `si/s10_robustness/grant_lags.parquet`

16 rows. One row: a number of years since filing.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `years_since_filing` | years from filing |
| `share_granted` | share of the patents filed in 2000-2010 that were granted within that many years (0-1) |

### `si/s10_robustness/hit_probability_by_decile.parquet`

160 rows. One row: one line of the mirrored panels at one improbability decile.

Read by `notebooks/Figure1.ipynb` and `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `improbability_decile` | decile of that improbability, 1 to 10 |
| `hit_probability` | predicted probability that the document is in the top 5% of its reference group (cell model of Figure 3c,d), 0-1 |

### `si/s10_robustness/hit_probability_contrasts.parquet`

16 rows. One row: one line of the mirrored panels: its change from decile 1 to decile 10 on the mean rank and on the hit probability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `rank_change_points` | decile 10 minus decile 1 of the mean percentile rank (percentile points) |
| `rank_change_p` | P value of that difference |
| `hit_rate_decile_1_percent` | predicted probability that a document of decile 1 is in the top 5% of its reference group, in percent (the cell model's value: hit_probability at decile 1 in hit_probability_by_decile, not the share observed in the decile) |
| `hit_change_points` | decile 10 minus decile 1 of that probability (percentage points) |
| `hit_change_p` | P value of that difference |
| `hit_change_relative_percent` | the same difference as a percentage of the probability at decile 1 |
| `hit_change_top3_points` | deciles 8-10 minus deciles 1-3 of the probability (percentage points) |
| `hit_change_top3_p` | P value of that difference |

### `si/s10_robustness/later_family_members.parquet`

4 rows. One row: the improbability of later family members against first members, in one comparison.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `compared_within` | the fixed effect: filing year x CPC section (later members against first members) or family (against their own first member) |
| `later_member` | the later members compared: those whose first member was filed in an earlier year, or in the same year |
| `estimate` | difference in improbability, in standard deviations |
| `se` | its standard error |
| `p` | two-sided P value |
| `patents` | patents in the model |
| `later_members` | later members of that kind |

### `si/s10_robustness/pair_check_fixed_effect_units.parquet`

2 rows. One row: one kind of fixed effect of the checks on firms and inventors.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `fixed_effect` | first assignee or first inventor of the paired patent |
| `units` | distinct assignees or inventors among the pairs of Figure 3 C |
| `share_of_pairs_with_unit` | share of the pairs whose patent has one |
| `share_of_pairs_in_units_of_two_or_more` | share of the pairs whose assignee or inventor holds two or more pairs |

### `si/s10_robustness/pair_check_lines.parquet`

480 rows. One row: one line of a check of Figure 3 C at one decile of paper improbability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `check` | base (the model of the checks: the patent's own improbability decile and the cohort cells of both documents held fixed), self-citation, firms and inventors, number of citers, or number of citers and references |
| `specification` | base, or what the model adds or the pairs it is fitted on: fixed effects for the patent's first assignee or first inventor; the sector of the paper's authors and a company assignee as controls; company assignees only; other institutional assignees only (university, research institute, hospital, government); the document's own number of five-year citers held fixed (as fixed effects, alone or within its cohort cell); the pairs whose document has that many citers; the document's own number of citers within its cohort cell and its own number of references held fixed (references: the documents it cites in the citation record its citers are typed on; for a patent, U.S. patents); or one fixed effect for every combination of cohort cell, number of citers and number of references |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (five-year citation percentile), foundation (percentile of the Foundation share), the paired patent's rank among the paired patents of its filing year and CPC section by all its five-year citers or by outsiders only (citers that share no assignee and no inventor with it), or the logarithm of one plus those counts |
| `unit` | percentile points or log points |
| `pairs` | pairs the model is fitted on (with one fixed effect per combination of cohort cell, citers and references: the pairs in the cells that hold at least two deciles of paper improbability) |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `change` | change of the outcome from decile 1 of paper improbability |
| `se` | its standard error, clustered by paper and by patent |
| `ci_low` | lower end of the 95% interval |
| `ci_high` | upper end of the 95% interval |
| `p` | two-sided P value of the change (none at decile 1, the reference) |

### `si/s10_robustness/pair_citers_and_references_by_decile.parquet`

10 rows. One row: the pairs of Figure 3 C in one decile of paper improbability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `pairs` | pairs in the decile |
| `paper_citers` | mean number of papers that cite the paper within five years |
| `paper_references` | mean number of works the paper cites in the citation record its citers are typed on |
| `patent_citers` | mean number of patents that cite the paired patent within five years |
| `patent_references` | mean number of U.S. patents the paired patent cites in the citation record its citers are typed on |

### `si/s10_robustness/pair_citers_by_document.parquet`

20 rows. One row: the papers or the patents of the pairs of Figure 3 C in one decile of paper improbability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent of the pair |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `mean_citers` | mean number of five-year citers of the document |
| `median_citers` | median number of five-year citers |
| `foundation_log_citers_correlation` | correlation between the document's Foundation percentile and the logarithm of its number of citers, over all the pairs (the same in every row of the document) |

### `si/s10_robustness/pair_window_groups.parquet`

30 rows. One row: the pairs of one period, one field of the paper or one CPC section of the patent: the paper or the paired patent.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `grouping` | what the pairs are grouped by: the paper's year of publication, the paper's field or the patent's CPC section |
| `group` | the period, the field, or the CPC section (letter and name); groups with at least 9,000 pairs |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `pairs` | pairs of the group |
| `change` | change of the five-year citation percentile from decile 1 to decile 10 of paper improbability, in percentile points (the two sets of decile indicators added, both cohort cells as fixed effects) |
| `se` | its standard error, clustered by paper and by patent |
| `ci_low` | lower end of the 95% interval |
| `ci_high` | upper end of the 95% interval |
| `p` | two-sided P value of the change |

### `si/s10_robustness/pair_window_lines.parquet`

180 rows. One row: one line at one decile of paper improbability: an outcome of the paper or of the paired patent on one citation window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the citation percentile of the main analyses on the window: a paper among all documents of its field and year, a patent among all documents of its sector and year), foundation citations (the number of Foundation citations on the window, as a percentile among the documents of the cohort cell cited within the window) or foundation share (the percentile of the share of Foundation citations, among the same documents) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `window_years` | the citation window: 3, 5 or 10 years |
| `pairs` | pairs on which the model is fitted: both documents have the whole window on record and were cited within it (pair_window_samples gives the cohorts of each window) |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `change` | change of the outcome from decile 1, in percentile points (Figure 3's model: the patent's own improbability decile and the cohort cells of both documents held fixed) |
| `se` | its standard error, clustered by paper and by patent |
| `ci_low` | lower end of the 95% interval |
| `ci_high` | upper end of the 95% interval |
| `p` | two-sided P value of the change (none at decile 1, the reference) |

### `si/s10_robustness/pair_window_lines_along_patent.parquet`

120 rows. One row: one line at one decile of patent improbability: an outcome of the patent or of the paired paper on one citation window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (the citation percentile of the main analyses on the window, among all documents of the field or sector and year) or foundation citations (the number of Foundation citations on the window, as a percentile among the documents of the cohort cell cited within the window) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `window_years` | the citation window: 3, 5 or 10 years |
| `pairs` | pairs on which the model is fitted: both documents have the whole window on record and were cited within it (pair_window_samples gives the cohorts of each window) |
| `patent_improbability_decile` | decile of patent improbability among the patents of the pairs, within filing year and CPC section (1 = most probable) |
| `change` | change of the outcome from decile 1 of patent improbability, in percentile points (Figure 3's model with the paper's ten deciles averaged) |
| `se` | its standard error, clustered by paper and by patent |
| `ci_low` | lower end of the 95% interval |
| `ci_high` | upper end of the 95% interval |
| `p` | two-sided P value of the change (none at decile 1, the reference) |

### `si/s10_robustness/pair_window_samples.parquet`

3 rows. One row: the pairs of one citation window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `window_years` | the citation window: 3, 5 or 10 years |
| `pairs` | pairs whose two documents have the whole window on record and were both cited within it (the pairs of the five-year window are those of Figure 3 C) |
| `first_publication_year` | earliest year of publication among the pairs' papers |
| `last_publication_year` | latest: a paper has the whole window on record when its year plus the window does not pass the last citing year observed |
| `first_filing_year` | earliest filing year among the pairs' patents |
| `last_filing_year` | latest, by the same rule on the filing clock |

### `si/s10_robustness/pair_window_tops.parquet`

240 rows. One row: one top of the distribution of an outcome at one decile of paper improbability, on the five-year window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (five-year citations), foundation citations (the number of five-year Foundation citations, ranked among the cited documents) or foundation share (the share of Foundation citations among the five-year citations) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `top` | the top of the cohort distribution: Top 25%, Top 10%, Top 5% or Top 1% (a percentile of at least 75, 90, 95 or 99) |
| `pairs` | pairs of the five-year window |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `rate_percent` | share of the pairs of the decile whose document is in that top, in percent |
| `ratio` | that share over the share in decile 1 |
| `se` | standard error of the ratio (delta method) |
| `ci_low` | lower end of its 95% interval |
| `ci_high` | upper end of its 95% interval |

### `si/s10_robustness/pair_window_tops_along_patent.parquet`

160 rows. One row: one top of the distribution of an outcome at one decile of patent improbability, on the five-year window.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (five-year citations) or foundation citations (the number of five-year Foundation citations, ranked among the cited documents) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `top` | the top of the cohort distribution: Top 25%, Top 10%, Top 5% or Top 1% (a percentile of at least 75, 90, 95 or 99) |
| `pairs` | pairs of the five-year window |
| `patent_improbability_decile` | decile of patent improbability among the patents of the pairs, within filing year and CPC section (1 = most probable) |
| `rate_percent` | share of the pairs of the decile whose document is in that top, in percent |
| `ratio` | that share over the share in decile 1 |
| `se` | standard error of the ratio (delta method) |
| `ci_low` | lower end of its 95% interval |
| `ci_high` | upper end of its 95% interval |

### `si/s10_robustness/paired_patent_citations_by_relation.parquet`

2 rows. One row: a set of paired patents, each patent once.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `patents` | the paired patents of Figure 3's population, or those of the pairs of Figure 3 C |
| `paired_patents` | patents |
| `citations` | citations they receive within five years of filing (citing patents) |
| `citations_same_assignee` | of them, from a patent that shares an assignee with the cited patent |
| `citations_shared_inventor` | from a patent that shares an inventor with it (a citation can share both) |
| `citations_outsiders` | from a patent that shares neither |
| `same_assignee_share` | citations_same_assignee over citations |
| `shared_inventor_share` | citations_shared_inventor over citations |
| `outsider_share` | citations_outsiders over citations |

### `si/s10_robustness/paired_patent_citers_by_decile.parquet`

10 rows. One row: the pairs of Figure 3 C in one decile of paper improbability.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `pairs` | pairs in the decile |
| `citers` | mean number of patents citing the paired patent within five years |
| `citers_same_assignee` | of them, the mean number that share an assignee with it |
| `citers_shared_inventor` | the mean number that share an inventor with it |
| `citers_outsiders` | the mean number that share neither (outsiders) |
| `same_assignee_share` | citations from the same assignee over all citations of the decile |
| `outsider_share` | citations from outsiders over all citations of the decile |
| `company_assignee_share` | share of the pairs whose patent belongs to a company |
| `company_author_share` | share of the pairs whose paper has an author at a company |

### `si/s10_robustness/patent_families.parquet`

12 rows. One row: one group of the scored patents filed in a range of years.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `group` | all patents or one of the three groups |
| `filed` | filing years |
| `patents` | patents |
| `families` | families they belong to |
| `share_in_a_family_of_2_or_more` | share of the patents whose family has two or more utility patents (0-1) |
| `share_not_first` | share that are not the first-filed member of their family |
| `share_first_member_of_an_earlier_year` | share whose family's first member was filed in an earlier year |
| `mean_family_size` | mean number of patents per family, over patents |
| `median_family_size` | median of the same |
| `p99_family_size` | its 99th percentile |

### `si/s10_robustness/rank_among_paired_documents.parquet`

4 rows. One row: one outcome of the paper or of the paired patent, ranked among all documents and among paired documents.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `outcome` | citations (five-year citation percentile) or foundation citations (percentile of the number of five-year Foundation citations) |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `change_among_all_documents` | change of the rank from decile 1 to decile 10 of paper improbability, in percentile points, with the rank taken as in Figure 1 (citations among all documents of the field or sector and year, Foundation citations among the cited documents of the cohort cell) |
| `p_among_all_documents` | its two-sided P value |
| `change_among_paired_documents` | the same change with the rank taken among the paired documents of the cell |
| `p_among_paired_documents` | its two-sided P value |
| `top5_ratio_among_all_documents` | share of top-5% documents in decile 10 over that in decile 1, as observed, with the top 5% of Figure 1 |
| `top5_ratio_among_paired_documents` | the same with the top 5% of the paired documents of the cell |

### `si/s10_robustness/record_cut_contrasts.parquet`

96 rows. One row: complete filing cohorts with their citation record cut to a number of years.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `record` | everything observed, or the length the record is cut to |
| `record_years` | that length in years: patents and citing patents granted within it |
| `as_the_filings_of` | the filing cohort that is observed that long |
| `cohort` | the complete cohorts cut: 2004-2013, 2008-2013, or one year |
| `patents` | patents kept (granted within the record) |
| `share_of_the_cohort_kept` | as a share of the cohort |
| `mean_citations` | mean five-year citations on the cut record |
| `share_uncited` | share without a citation on it |
| `contrast_points` | Figure 2g's contrast on the cut record: mean citation percentile of improbability deciles 8-10 minus 1-3 |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `mean_deciles_1_3` | mean percentile of deciles 1-3 (points) |
| `mean_deciles_8_10` | mean percentile of deciles 8-10 |
| `documents` | patents in the contrast |

### `si/s10_robustness/record_cut_examiner_slopes.parquet`

24 rows. One row: one group of patents of the complete cohorts (filed 2004-2013) with the record cut to a number of years.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `record` | everything observed, or the length the record is cut to |
| `record_years` | that length in years |
| `as_the_filings_of` | the filing cohort that is observed that long |
| `cohort` | the complete cohorts cut |
| `group` | PPP patents, non-PPP patents citing papers or other patents |
| `estimate` | Figure 4i's slope on the cut record: examiner-added citations per standard deviation of improbability |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | patents in the model |
| `patents` | patents of the group |
| `examiner_per_patent` | mean examiner-added citations per patent |
| `examiner_share_of_the_coded` | their share of the citations with a recorded source (%) |

### `si/s10_robustness/selection_contrasts.parquet`

80 rows. One row: a group of papers, for one link to patents: the rate in the low and in the high improbability deciles.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `link` | the link to patents: has a paired patent (any pair of the pair file), in Figure 3's pairs, cited by a US patent (front page or text, Reliance on Science), or cited on a patent front page |
| `by` | what the group is: all papers, a field, a period of publication, or a stratum of the five-year citation percentile |
| `group` | all papers, one of the ten fields (or "Other fields"), a period, or a stratum of the citation percentile |
| `papers` | papers of the group |
| `rate_percent` | share of them with the link, in percent |
| `decile_1_percent` | the share in improbability decile 1 |
| `decile_10_percent` | the share in decile 10 |
| `change_10_vs_1_points` | decile 10 minus decile 1, in percentage points |
| `se_10_vs_1` | its standard error (clustered by publication year and field) |
| `p_10_vs_1` | its two-sided P value |
| `ratio_10_vs_1` | the share in decile 10 over that in decile 1 |
| `ratio_10_vs_1_low` | lower end of the ratio's 95% interval |
| `ratio_10_vs_1_high` | upper end of the ratio's 95% interval |
| `deciles_1_3_percent` | the share in deciles 1-3 (their papers pooled) |
| `deciles_8_10_percent` | the share in deciles 8-10 |
| `change_high_vs_low_points` | deciles 8-10 minus 1-3, in percentage points |
| `se_high_vs_low` | its standard error |
| `p_high_vs_low` | its two-sided P value |
| `ratio_high_vs_low` | the share in deciles 8-10 over that in deciles 1-3 |
| `ratio_high_vs_low_low` | lower end of the ratio's 95% interval |
| `ratio_high_vs_low_high` | upper end of the ratio's 95% interval |

### `si/s10_robustness/selection_linear_probability.parquet`

8 rows. One row: one linear probability model of a link to patents on the improbability deciles.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `link` | the link to patents: has a paired patent (any pair of the pair file), in Figure 3's pairs, cited by a US patent (front page or text, Reliance on Science), or cited on a patent front page |
| `fixed_effects` | the fixed effects of the model: the paper's publication year x field, alone or with its five-year citation percentile (every whole percentile) |
| `papers` | papers (those with a closed five-year window) |
| `base_rate_percent` | share of them with the link, in percent |
| `decile_2_points` | coefficient of decile 2 against decile 1, in percentage points |
| `decile_3_points` | coefficient of decile 3 against decile 1, in percentage points |
| `decile_4_points` | coefficient of decile 4 against decile 1, in percentage points |
| `decile_5_points` | coefficient of decile 5 against decile 1, in percentage points |
| `decile_6_points` | coefficient of decile 6 against decile 1, in percentage points |
| `decile_7_points` | coefficient of decile 7 against decile 1, in percentage points |
| `decile_8_points` | coefficient of decile 8 against decile 1, in percentage points |
| `decile_9_points` | coefficient of decile 9 against decile 1, in percentage points |
| `decile_10_points` | coefficient of decile 10 against decile 1, in percentage points |
| `se_decile_10` | standard error of the coefficient of decile 10, clustered by publication year and field |
| `p_decile_10` | its two-sided P value |
| `deciles_8_10_vs_1_3_points` | mean coefficient of deciles 8-10 minus that of deciles 1-3 (decile 1 = 0), in percentage points |
| `se_high_vs_low` | its standard error |
| `p_high_vs_low` | its two-sided P value |

### `si/s10_robustness/selection_population.parquet`

8 rows. One row: a set of papers on the way from all scored papers to those linked to patents.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `subset` | scored papers (1980-2020, with a field; placeholder and boilerplate abstracts left out); those with a reference; those with a reference and an improbability decile (the population of this part); of the population, the papers whose five-year window is closed, and those with each link to patents |
| `papers` | papers |
| `share_of_population_percent` | share of the population, in percent (empty for the two sets that contain it) |
| `mean_improbability` | mean improbability, in standard deviations within publication year and field |
| `mean_citation_percentile` | mean five-year citation percentile |

### `si/s10_robustness/selection_rates_by_citation_stratum.parquet`

100 rows. One row: the papers of one improbability decile within one stratum of the five-year citation percentile, for one link to patents.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `link` | the link to patents: has a paired patent, or cited by a US patent |
| `citation_percentile_stratum` | the paper's five-year citation percentile: 0–50, 50–75, 75–90, 90–99 or 99–100 (the upper bound left out, 100 included in the last) |
| `paper_improbability_decile` | decile of improbability among all scored papers with a reference, within publication year and field (1 = most probable) |
| `papers` | papers of the decile in the stratum (papers with a closed five-year window) |
| `rate_percent` | share of them with the link, in percent |
| `relative_rate` | that share over the share of all papers of the stratum |

### `si/s10_robustness/selection_rates_by_decile.parquet`

40 rows. One row: the papers of one improbability decile, for one link to patents.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `link` | the link to patents: has a paired patent (any pair of the pair file), in Figure 3's pairs, cited by a US patent (front page or text, Reliance on Science), or cited on a patent front page |
| `paper_improbability_decile` | decile of improbability among all scored papers with a reference, within publication year and field (1 = most probable) |
| `papers` | papers of the decile (scored papers with a reference, 1980-2020) |
| `rate_percent` | share of them with the link, in percent |
| `se_percent` | its standard error, clustered by publication year and field, in percent |
| `ci_low_percent` | lower end of the 95% interval |
| `ci_high_percent` | upper end of the 95% interval |
| `citing_patents_per_paper` | mean number of US patents citing a paper of the decile |

### `si/s10_robustness/side_sample_contrasts.parquet`

40 rows. One row: one line of Figure 3c,d (its change from decile 1 to decile 10) on one sample of pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `sample` | common sample (the pairs of Figure 3c,d), or the largest sample of the document's side: every pair on which the outcome is observed, on the main record and, for the patent's outcomes, on citations among granted patents |
| `difference_points` | decile 10 minus decile 1 of the mean percentile rank (percentile points) |
| `se_points` | its standard error |
| `p` | two-sided P value |
| `pairs` | pairs in the estimate |

### `si/s10_robustness/side_sample_lines.parquet`

400 rows. One row: one line of the mirrored panels at one improbability decile, in one sample of pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `sample` | the samples of side_sample_contrasts: common sample (the pairs of Figure 3c,d), or the largest sample of the document's side on the main record and, for the patent's outcomes, on citations among granted patents |
| `ordered_by` | the improbability the pairs are ordered by: paper or patent |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `outcome` | citations (percentile of the five-year count), foundation, extension or generalization (rank of the share) |
| `improbability_decile` | decile of that improbability, 1 to 10 |
| `mean_rank` | predicted mean percentile rank at the decile (cell model of Figure 3c,d), 0-1 |

### `si/s10_robustness/side_sample_sizes.parquet`

32 rows. One row: a count of pairs in the largest sample of one side.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `document` | the side whose largest sample it is: paper or patent |
| `record` | the citation record of the patent's outcomes (the paper's do not depend on it) |
| `outcomes` | the lines the sample serves: citations, or citation types (Foundation, Extension, Generalization) |
| `pairs_counted` | the sample; its pairs in the common sample of Figure 3; the pairs it adds, by the reason they are outside the common sample (type ranks: the document has no Foundation, Extension and Generalization rank; on the granted record, 'patent has no type ranks' is on the main record); the pairs of the common sample that are not in it. A pair whose two documents both lack type ranks is counted once: on the paper side with the pairs whose patent has none, on the patent side with those whose paper has none |
| `pairs` | pairs |
| `papers` | distinct papers |
| `patents` | distinct patents |

### `si/s10_robustness/token_statistic_agreement.parquet`

12 rows. One row: one summary of the token-level surprisal in one domain.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `domain` | paper or patent |
| `statistic` | the mean or a percentile of the token-level negative log-likelihoods of an abstract |
| `documents` | documents with an improbability decile |
| `median_value` | median of the statistic over documents |
| `skewness` | its skewness |
| `spearman_with_mean` | Spearman's correlation of the improbability formed from the statistic with the improbability of the main text |
| `same_decile_as_mean` | share of the documents in the same improbability decile under both (0-1) |
| `moved_3_or_more_deciles` | share that move by three or more deciles |

### `si/s10_robustness/token_statistic_estimates.parquet`

180 rows. One row: one main estimate with improbability formed from one summary of the token-level surprisal of an abstract.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `figure` | the main figure the estimate belongs to |
| `block` | the group of rows the estimate belongs to in the table |
| `line` | the row: an outcome or a career stage |
| `statistic` | the summary of an abstract's token-level negative log-likelihoods that improbability is formed from: the mean (the measure of the main text) or a percentile |
| `estimate` | the estimate, in the unit of the column unit: Figure 2, deciles 8-10 minus 1-3; Figure 3, the linear change from decile 1 to decile 10; Figure 4g,h, the share of citing teams per standard deviation |
| `se` | its standard error |
| `p` | two-sided P value |
| `n` | documents in the estimate (Figure 2: those of deciles 1-3 and 8-10, the six deciles the contrast compares; Figure 4g,h: the cited documents), or pairs (Figure 3) |
| `unit` | unit of the estimate |

### `si/s10_robustness/top5_by_population.parquet`

12 rows. One row: the paper or the paired patent of the pairs of Figure 3 C, with the top 5% taken in one population.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `population` | the population in which the top 5% is taken: all documents of the field or sector and year (the citation percentile of the main analyses); the paired documents of the cohort cell; all paired documents of the domain; the paired documents of the analyzed pairs, by cell; the analyzed pairs of the cell, each pair once; or the paired documents of the cell ranked by their number of five-year citers |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `decile_1_percent` | probability that the document is a top-5% document in decile 1 of paper improbability, in percent (Figure 3's model) |
| `decile_10_percent` | the same in decile 10 |
| `change` | decile 10 minus decile 1, in percentage points |
| `ci_low` | lower end of its 95% interval (errors clustered by paper and by patent) |
| `ci_high` | upper end of its 95% interval |
| `p` | two-sided P value of the change |
| `relative_change_percent` | the change relative to decile 1, in percent |
| `raw_decile_1_percent` | share of top-5% documents among the pairs of decile 1 as observed, in percent |
| `raw_decile_10_percent` | the same in decile 10 |
| `raw_ratio` | the observed share of decile 10 over that of decile 1 |

### `si/s10_robustness/top5_lines.parquet`

40 rows. One row: the paper or the paired patent at one decile of paper improbability, with the top 5% taken in one of two populations.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `population` | all documents of the field or sector and year, or the paired documents of the cohort cell |
| `document` | the document whose outcome it is: paper or patent of the pair |
| `paper_improbability_decile` | decile of paper improbability among the papers of the pairs, within publication year and field (1 = most probable) |
| `probability_percent` | probability that the document is a top-5% document, in percent (Figure 3's model) |
| `raw_percent` | share of top-5% documents among the pairs of the decile as observed, in percent |

### `si/s10_robustness/top5_paired_documents.parquet`

2 rows. One row: the papers or the patents of the patent-paper pairs.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `paired_documents` | paired documents of the domain with a five-year citation percentile |
| `analyzed_documents` | of them, the documents of the pairs of Figure 3 C |
| `analyzed_pairs` | the pairs of Figure 3 C |
| `cells` | cohort cells of the paired documents |
| `median_cell_documents` | median number of paired documents in a cell |
| `median_percentile` | median five-year citation percentile of the paired documents among all documents of their field or sector and year (0-100) |
| `top5_starts_at_percentile` | the percentile among all documents at which the top 5% of the paired documents of the domain begins (0-100) |
| `pairs_per_document` | analyzed pairs per analyzed document |
| `pairs_per_top_document` | the same for the top-5% documents among the analyzed documents of their cell |
| `pairs_per_other_document` | and for the other documents |

### `si/s10_robustness/top5_shares.parquet`

12 rows. One row: the papers or the patents of the pairs, with the top 5% taken in one population.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `document` | paper or patent |
| `population` | the population in which the top 5% is taken: all documents of the field or sector and year (the citation percentile of the main analyses); the paired documents of the cohort cell; all paired documents of the domain; the paired documents of the analyzed pairs, by cell; the analyzed pairs of the cell, each pair once; or the paired documents of the cell ranked by their number of five-year citers |
| `paired_documents` | paired documents that have a place in the population |
| `cells` | cohort cells in which the top 5% is taken (1 for the whole domain; none for all documents) |
| `share_of_paired_documents_percent` | share of those paired documents that are top-5% documents of the population, in percent |
| `share_of_analyzed_pairs_percent` | share of the pairs of Figure 3 C whose document is a top-5% document of the population, in percent |

### `si/s10_robustness/twenty_year_window_by_filing_year.parquet`

104 rows. One row: the citers of one type of the patents filed in one year.

Read by `notebooks/SI_S10_robustness.ipynb`.

| column | meaning |
| --- | --- |
| `citation_type` | all citers, or the citers of one type (foundation, extension, generalization) |
| `filing_year` | filing year |
| `record_years` | years from filing to the end of the data (2025) |
| `complete_window` | whether the twenty-year window of the cohort is complete |
| `citers_20y` | citers observed within twenty years; for a citation type, the sum of the weights of that type (a citer tied between Foundation and Extension counts one half for each) |
| `arrived_by_year_10` | share of them that arrived within ten years (0-1) |
| `expected_share_observed` | share of the twenty-year citers expected to be observed, from the grant lags and the age profile of the complete cohorts (0-1) |
| `share_arriving_at_ages_14_to_20` | share of the twenty-year citers of the complete cohorts (1990-1998) that arrive at ages 14 to 20 |
