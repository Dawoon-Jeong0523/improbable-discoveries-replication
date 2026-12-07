"""This folder's tables against the document scores to be deposited at Zenodo.

The scores of the documents will be deposited at Zenodo when the paper is published (until then, they are available
to the editors and reviewers on request), as three tables, apart from this folder:

    paper_master.parquet    one row a scored paper: OpenAlex identifier, publication year, field, the year of the checkpoint
                            that scored it, the number of tokens and the pseudo-perplexity (PPPL) of its abstract
    patent_master.parquet   one row a scored patent: patent number, filing year, CPC section, checkpoint, tokens, PPPL
    PPP_master.parquet      one row a patent-paper pair: the two identifiers and whether the paper analyzes the pair

They hold raw scores only (`improbability_raw`, the natural logarithm of PPPL). This module computes the improbability of
the paper from those three tables alone and compares it with what the folder holds:

    1. the cells of the standardization (year x field, filing year x CPC section): documents, mean and standard deviation
       of the raw score in each cell, against data/si/s02_improbability/raw_pppl_by_cell.parquet;
    2. the pairs behind Figure 3 C and D (data/figure3/pairs.parquet): each pair is an analyzed pair of the list, and its
       years, field, section, checkpoint, improbability and improbability deciles follow from the three tables;
    3. the first steps of the selection of the pairs (data/figure3/pair_selection.parquet) and the improbability of the
       paired documents among all documents (data/figure3/improbability_summary.parquet);
    4. the example documents of the figures and of the Supplementary Materials.

Run from the top folder, with the folder that holds the three tables:

    python -m src.release_check /path/to/the/three/tables

It prints one line per comparison, with the number of values compared and the largest difference, and ends with status 1
if a comparison fails. A comparison of numbers passes when the largest difference is below 1e-6 (the folder stores some
columns in single precision). The paper table has 73.8 million rows: the run needs about 14 GB of memory and about a minute.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

DATA = Path(__file__).resolve().parents[1] / 'data'
PPPL_FLOOR = 1.0001          # a lower pseudo-perplexity marks a placeholder in place of an abstract
SHARED_BY = 20               # an abstract shared word for word by this many documents is boilerplate
DECILES = 10
TOLERANCE = 1e-6
results = []


def signature(n_tokens, raw):
    """One number per abstract and checkpoint: the same text scored by the same checkpoint has the same number of tokens
    and the same score (to 9 decimals)."""
    n_tokens, score = np.asarray(n_tokens, np.int64), np.round(np.asarray(raw, float) * 1e9).astype(np.int64)
    assert 0 <= n_tokens.min() and n_tokens.max() < 2 ** 20 and 0 <= score.min() and score.max() < 2 ** 42
    return score * 2 ** 20 + n_tokens


def shared_by(sig):
    """For each document, the number of documents with its signature."""
    _, inverse, counts = np.unique(sig, return_inverse=True, return_counts=True)
    return counts[inverse]


def documents(path, key, year, group, wanted):
    """One document table. The standardization of the paper: among the documents with an abstract (PPPL of at least
    PPPL_FLOOR) that fewer than SHARED_BY documents of the table share, z of the raw score within year x group (sample
    standard deviation). Returns the cells (documents, mean, sd), the rows of the documents `wanted` with that z, and
    a few facts about the table."""
    t = pq.read_table(path, columns=[key, year, group, 'checkpoint_year', 'n_tokens', 'pppl', 'improbability_raw'], read_dictionary=[group])
    years = t[year].to_numpy().astype(np.int64)
    groups = t[group].to_pandas()
    codes, names = groups.cat.codes.to_numpy().astype(np.int64), np.asarray(groups.cat.categories, object)
    n_tokens, pppl, raw = t['n_tokens'].to_numpy(), t['pppl'].to_numpy(), t['improbability_raw'].to_numpy()
    sample = np.isfinite(pppl) & (pppl >= PPPL_FLOOR) & (n_tokens > 0) & (shared_by(signature(n_tokens, raw)) < SHARED_BY)
    first = int(years.min())
    cell = (years - first) * len(names) + codes
    use = sample & (codes >= 0)
    size = (int(years.max()) - first + 1) * len(names)
    n = np.bincount(cell[use], minlength=size)
    with np.errstate(invalid='ignore', divide='ignore'):
        mean = np.bincount(cell[use], weights=raw[use], minlength=size) / n
        deviation = raw[use] - mean[cell[use]]
        sd = np.sqrt(np.bincount(cell[use], weights=deviation * deviation, minlength=size) / (n - 1))
        sd[~(sd > 0)] = np.nan
        z = np.full(len(raw), np.nan)
        z[use] = deviation / sd[cell[use]]
    filled = np.flatnonzero(n > 0)
    cells = pd.DataFrame({'year': first + filled // len(names), 'group': names[filled % len(names)], 'documents': n[filled],
                          'mean': mean[filled], 'sd': sd[filled]})
    found = pc.is_in(t[key], value_set=pa.array(wanted, pa.string()))
    at = np.flatnonzero(found.to_numpy(zero_copy_only=False))
    docs = pd.DataFrame({'id': t[key].filter(found).to_pandas().to_numpy(), 'year': years[at],
                         'group': [names[c] if c >= 0 else None for c in codes[at]],
                         'checkpoint_year': t['checkpoint_year'].to_numpy()[at], 'n_tokens': n_tokens[at], 'raw': raw[at],
                         'in_standardization': sample[at], 'improbability': z[at]})
    facts = {'rows': len(raw), 'standardized': int(use.sum()), 'in_the_standardization_sample': int(sample.sum()),
             'log_gap': float(np.abs(np.log(pppl) - raw).max())}
    return cells, docs, facts


def deciles(s):
    """1 to 10 by rank within a cell; none for a cell with fewer distinct values than deciles."""
    if s.nunique() < DECILES:
        return pd.Series(np.nan, index=s.index)
    return pd.qcut(s, q=DECILES, labels=False, duplicates='drop').astype(float) + 1


def among_pairs(docs):
    """The scale of the pair analyses (Figures 1 D to G and 3 C, D): z of the raw score within year x group among the
    documents of the analyzed pairs, after dropping the abstracts that SHARED_BY or more of them share, and its decile
    within the same cells. Indexed by the document's identifier."""
    d = docs[shared_by(signature(docs.n_tokens, docs.raw)) < SHARED_BY]
    d = d[d.group.notna()]
    cell = [d.year, d.group]
    sd = d.raw.groupby(cell).transform('std')
    out = pd.DataFrame({'id': d.id, 'improbability': (d.raw - d.raw.groupby(cell).transform('mean')) / sd.where(sd > 0)})
    out['decile'] = out.improbability.groupby(cell).transform(deciles)
    out['cell_documents'] = d.raw.groupby(cell).transform('size')
    return out.set_index('id')


def report(name, n, gap, note=''):
    ok = bool(gap < TOLERANCE)
    results.append(ok)
    print(f"{'ok       ' if ok else 'DIFFERENT'}  {name}: {n:,} compared, largest difference {gap:.3g}{note}", flush=True)


def gap(a, b):
    """Largest absolute difference of two aligned columns; a value missing on one side only counts as a difference."""
    a, b = pd.to_numeric(pd.Series(np.asarray(a)), errors='coerce'), pd.to_numeric(pd.Series(np.asarray(b)), errors='coerce')
    if (a.isna() != b.isna()).any():
        return float('inf')
    return float((a - b).abs().max()) if a.notna().any() else 0.0


def differ(a, b):
    """Number of rows in which two aligned columns of labels differ."""
    a, b = pd.Series(np.asarray(a, object)), pd.Series(np.asarray(b, object))
    return float((~((a == b) | (a.isna() & b.isna()))).sum())


def main(folder):
    folder = Path(folder)
    pairs = pd.read_parquet(folder / 'PPP_master.parquet')
    analyzed = pairs[pairs.analyzed]
    print(f'pairs of the list: {len(pairs):,}; paper and patent dated 1980-2020: {int(pairs.in_years.sum()):,}; analyzed: {len(analyzed):,}')

    side = {}
    for name, table, key, year, group in (('paper', 'paper_master', 'paper_id', 'year', 'field'),
                                          ('patent', 'patent_master', 'patent_id', 'filing_year', 'cpc_section')):
        cells, docs, facts = documents(folder / f'{table}.parquet', key, year, group, analyzed[key].unique())
        print(f"{table}: {facts['rows']:,} rows; {facts['in_the_standardization_sample']:,} in the standardization, "
              f"{facts['standardized']:,} of them with a {group.replace('_', ' ')}")
        report(f'{table}: improbability_raw is the natural logarithm of pppl', facts['rows'], facts['log_gap'])
        report(f'{table}: every document of an analyzed pair has a row', analyzed[key].nunique(), float(analyzed[key].nunique() - len(docs)))
        # 1. the cells of the standardization
        folder_cells = pd.read_parquet(DATA / 'si' / 's02_improbability' / 'raw_pppl_by_cell.parquet')
        folder_cells = folder_cells[folder_cells.domain == name]
        j = folder_cells.merge(cells, on=['year', 'group'], how='left')
        report(f'cells of the {name}s: documents per cell', len(j), gap(j.documents_x, j.documents_y), f' ({int(j.documents_x.sum()):,} documents)')
        report(f'cells of the {name}s: mean of the raw score', len(j), gap(j.mean_log_pppl, j['mean']))
        report(f'cells of the {name}s: standard deviation of the raw score', len(j), gap(j.sd_log_pppl, j.sd))
        side[name] = docs.set_index('id'), among_pairs(docs)

    (papers, paper_scale), (patents, patent_scale) = side['paper'], side['patent']
    look = lambda frame, ids, column: frame[column].reindex(np.asarray(ids)).to_numpy()

    # 2. the pairs of Figure 3 C and D
    f = pd.read_parquet(DATA / 'figure3' / 'pairs.parquet')
    listed = f.merge(analyzed[['paper_id', 'patent_id']], on=['paper_id', 'patent_id'], how='left', indicator=True)._merge.eq('both')
    report('figure3/pairs: every pair is an analyzed pair of the list', len(f), float((~listed).sum()))
    report('figure3/pairs: publication year', len(f), gap(f.paper_year, look(papers, f.paper_id, 'year')))
    report('figure3/pairs: checkpoint of the paper', len(f), gap(f.paper_checkpoint, look(papers, f.paper_id, 'checkpoint_year')))
    report('figure3/pairs: field of the paper', len(f), differ(f.paper_field, look(papers, f.paper_id, 'group')))
    report('figure3/pairs: filing year', len(f), gap(f.patent_filing_year, look(patents, f.patent_id, 'year')))
    report('figure3/pairs: CPC section', len(f), differ(f.patent_cpc_section, look(patents, f.patent_id, 'group')))
    report('figure3/pairs: improbability of the paper', len(f), gap(f.paper_improbability, look(paper_scale, f.paper_id, 'improbability')))
    report('figure3/pairs: improbability of the patent', len(f), gap(f.patent_improbability, look(patent_scale, f.patent_id, 'improbability')))
    report('figure3/pairs: improbability decile of the paper', len(f), gap(f.paper_improbability_decile, look(paper_scale, f.paper_id, 'decile')))
    report('figure3/pairs: improbability decile of the patent', len(f), gap(f.patent_improbability_decile, look(patent_scale, f.patent_id, 'decile')))

    # 3. the selection of the pairs; the paired documents among all documents
    steps = pd.read_parquet(DATA / 'figure3' / 'pair_selection.parquet')
    both = analyzed[np.isfinite(look(paper_scale, analyzed.paper_id, 'decile')) & np.isfinite(look(patent_scale, analyzed.patent_id, 'decile'))]
    for row, sub in ((0, analyzed), (1, both)):
        mine = np.array([len(sub), sub.paper_id.nunique(), sub.patent_id.nunique()])
        report(f"figure3/pair_selection: {steps.step.iloc[row]} (pairs, papers, patents: {', '.join(f'{v:,}' for v in mine)})", 3,
               gap(steps[['pairs', 'papers', 'patents']].iloc[row].to_numpy(), mine))
    summary = pd.read_parquet(DATA / 'figure3' / 'improbability_summary.parquet').set_index(['domain', 'population'])
    for name, docs, key in (('paper', papers, 'paper_id'), ('patent', patents, 'patent_id')):
        z = pd.Series(look(docs, analyzed[key], 'improbability')).dropna()
        s = summary.loc[(name, 'pairs')]
        report(f'figure3/improbability_summary: paired {name}s among all {name}s (n, mean, sd)', len(z),
               gap([s.n, s['mean'], s.sd], [len(z), z.mean(), z.std()]))

    # 4. the example documents
    scale = {'paper': paper_scale, 'patent': patent_scale}
    e = pd.read_parquet(DATA / 'figure2' / 'example_documents.parquet')
    for column, mine in (('improbability', 'improbability'), ('decile', 'decile'), ('cell_documents', 'cell_documents')):
        report(f'figure2/example_documents: {column}', len(e), gap(e[column], [scale[d][mine].get(i, np.nan) for d, i in zip(e.document, e.id)]))
    for table, columns in (('si/s01_data/example_pairs', ('improbability', 'improbability_decile')),
                           ('si/s05_words_and_terms/example_pairs', ('improbability', 'improbability_decile', 'checkpoint'))):
        e = pd.read_parquet(DATA / f'{table}.parquet')
        for name, key, docs in (('paper', 'paper_id', papers), ('patent', 'patent_id', patents)):
            for column in columns:
                mine = (look(docs, e[key], 'checkpoint_year') if column == 'checkpoint'
                        else look(scale[name], e[key], column.replace('improbability_decile', 'decile')))
                report(f'{table}: {name}_{column}', len(e), gap(e[f'{name}_{column}'], mine))
    for table in ('figure1/example_documents',):
        e = pd.read_parquet(DATA / f'{table}.parquet')
        report(f'{table}: improbability_decile', len(e), gap(e.improbability_decile, [scale[d]['decile'].get(i, np.nan) for d, i in zip(e.document, e.id)]))

    print(f'\n{sum(results)} of {len(results)} comparisons agree')
    return 0 if all(results) else 1


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: python -m src.release_check /path/to/the/three/tables')
    sys.exit(main(sys.argv[1]))
