"""The model behind Figure 3 C and D: outcomes of the two documents of a pair across the two improbability deciles.

Each outcome (of the paper or of the patent) is regressed on indicators of the 10 x 10 cells formed by the paper's and
the patent's improbability decile, with a fixed effect for each cell of the paper's publication year and field and for
each cell of the patent's filing year and CPC section. The adjusted mean of a cell of the two deciles is the mean
prediction with every pair moved into that cell; weighted by the pairs of their cells, the adjusted means average to the
raw mean of the outcome (their plain average does not). A line of the figure is the adjusted mean at each decile of one
improbability, averaged over the ten deciles of the other with equal weights. Standard errors are clustered by paper and
by patent (see _two_way_covariance), and P values come from the t distribution with one degree of freedom less than the
smaller of the two numbers of clusters.

    cells, contrasts = fit(pairs)
    lines = profiles(cells)
"""
import numpy as np
import pandas as pd
from scipy.stats import t as t_dist

N_DEC = 10
OUTCOMES = ('citations', 'foundation', 'extension', 'generalization')
DOCUMENTS = ('paper', 'patent')
# the two contrasts between the ends of a line: (deciles of the low end, deciles of the high end)
CONTRASTS = {'deciles 8-10 minus deciles 1-3': ([1, 2, 3], [8, 9, 10]), 'decile 10 minus decile 1': ([1], [10])}


def _codes(values):
    """Integer codes 0..G-1 of the distinct values, in the order they first appear."""
    return pd.factorize(np.asarray(values))[0]


def _demean(A, codes):
    """Subtract from every column of A its mean within the groups of `codes` (in place)."""
    counts = np.bincount(codes).astype(float)
    for j in range(A.shape[1]):
        A[:, j] -= (np.bincount(codes, weights=A[:, j]) / counts)[codes]
    return A


def _end_weights(ordered_by, deciles):
    """Weights of the 100 cells (rows: patent decile, columns: paper decile) for the mean over `deciles` of one
    improbability, every decile of the other one weighted equally."""
    w = np.zeros((N_DEC, N_DEC))
    idx = [d - 1 for d in deciles]
    if ordered_by == 'paper':
        w[:, idx] = 1 / (N_DEC * len(idx))
    else:
        w[idx, :] = 1 / (N_DEC * len(idx))
    return w.ravel()


def _two_way_covariance(scores, paper, patent, n, rank):
    """Covariance of several contrasts from their influence rows, clustered by paper and by patent (Cameron, Gelbach
    and Miller 2011): the paper part plus the patent part minus the pair part, each with G/(G-1) (n-1)/(n-rank)."""
    pair = pd.factorize(paper.astype(np.int64) * (int(patent.max()) + 1) + patent)[0]
    parts, clusters = [], []
    for g in (paper, patent, pair):
        G = int(g.max()) + 1
        S = np.column_stack([np.bincount(g, weights=scores[:, j], minlength=G) for j in range(scores.shape[1])])
        parts.append((S.T @ S) * G / (G - 1) * (n - 1) / (n - rank))
        clusters.append(G)
    return parts[0] + parts[1] - parts[2], clusters


def fit(pairs):
    """Estimate the cell model on the pair table (data/figure3/pairs.parquet).

    Returns two tables: `cells`, the adjusted mean of every outcome in each of the 100 cells, and `contrasts`, the
    difference between the two ends of every line of the figure with its standard error and P value.
    """
    n = len(pairs)
    names = [(outcome, doc) for outcome in OUTCOMES for doc in DOCUMENTS]
    Y_raw = pairs[[f'{doc}_{outcome}' for outcome, doc in names]].to_numpy(float)
    x, y = pairs.paper_improbability_decile.to_numpy(), pairs.patent_improbability_decile.to_numpy()
    cell = ((y - 1) * N_DEC + (x - 1)).astype(int)
    N = np.bincount(cell, minlength=N_DEC ** 2)
    if N.min() == 0:
        raise ValueError('a cell of the two deciles holds no pair: the contrasts are not defined')
    reference = int(N.argmax())                                   # the most populated cell
    others = np.setdiff1d(np.arange(N_DEC ** 2), [reference])

    # the design: the 99 other cells, then the patent's year-by-section cells but the largest; the paper's
    # year-by-field cells are taken out of every column by demeaning
    patent_cell = pairs.groupby(['patent_filing_year', 'patent_cpc_section'], sort=False).ngroup().to_numpy()
    paper_cell = pairs.groupby(['paper_year', 'paper_field'], sort=False).ngroup().to_numpy()
    dummies = np.zeros((n, int(patent_cell.max()) + 1))
    dummies[np.arange(n), patent_cell] = 1
    dummies = np.delete(dummies, np.bincount(patent_cell).argmax(), axis=1)
    A = _demean(np.column_stack([Y_raw, (cell[:, None] == others).astype(float), dummies]), paper_cell)
    del dummies
    Y, X = A[:, :len(names)], A[:, len(names):]
    sd = X.std(axis=0)
    keep = sd > 1e-9
    if not keep[:len(others)].all():
        raise ValueError('a cell is absorbed by the fixed effects: the contrasts are not defined')
    X = X[:, keep] / sd[keep]

    # least squares through the eigenvectors of X'X (minimum norm where columns are collinear)
    values, vectors = np.linalg.eigh(X.T @ X)
    big = values > values.max() * 1e-10
    Q, lam = vectors[:, big], values[big]
    b = Q @ ((Q.T @ (X.T @ Y)) / lam[:, None])
    effect = np.zeros((N_DEC ** 2, len(names)))                   # each cell against the reference cell
    effect[others] = b[:len(others)] / sd[:len(others), None]
    share = N / n
    adjusted = Y_raw.mean(axis=0) + effect - share @ effect

    cells = pd.concat([pd.DataFrame({'outcome': outcome, 'document': doc, 'paper_decile': np.tile(np.arange(1, N_DEC + 1), N_DEC),
                                     'patent_decile': np.repeat(np.arange(1, N_DEC + 1), N_DEC), 'pairs': N, 'adjusted_mean': adjusted[:, j]})
                       for j, (outcome, doc) in enumerate(names)], ignore_index=True)

    # the contrasts are linear in the coefficients; their errors come from the influence of each pair
    wanted = [(contrast, by, _end_weights(by, high) - _end_weights(by, low)) for contrast, (low, high) in CONTRASTS.items() for by in DOCUMENTS]
    C = np.zeros((X.shape[1], len(wanted)))
    for i, (_, _, w) in enumerate(wanted):
        C[:len(others), i] = w[others] / sd[:len(others)]
    influence = X @ ((Q / lam) @ (Q.T @ C))
    paper, patent = _codes(pairs.paper_id), _codes(pairs.patent_id)
    rank = int(paper_cell.max()) + 1 + int(big.sum())
    rows = []
    for j, (outcome, doc) in enumerate(names):
        residual = Y[:, j] - X @ b[:, j]
        cov, clusters = _two_way_covariance(influence * residual[:, None], paper, patent, n, rank)
        dof = min(clusters[:2]) - 1
        for i, (contrast, by, _) in enumerate(wanted):
            difference, se = float(C[:, i] @ b[:, j]), float(np.sqrt(cov[i, i]))
            rows.append(dict(outcome=outcome, document=doc, ordered_by=by, contrast=contrast, difference=difference, se=se,
                             p=float(2 * t_dist.sf(abs(difference / se), dof)), pairs=n))
    return cells, pd.DataFrame(rows)


def profiles(cells):
    """The lines of Figure 3 C and D from the adjusted cell means: the mean at each decile of one improbability over the
    ten deciles of the other, each decile weighing the same."""
    out = []
    for by in DOCUMENTS:
        line = cells.groupby(['outcome', 'document', f'{by}_decile'], sort=False).adjusted_mean.mean().reset_index()
        out.append(line.rename(columns={f'{by}_decile': 'improbability_decile', 'adjusted_mean': 'mean_rank'}).assign(ordered_by=by))
    out = pd.concat(out, ignore_index=True)
    return out[['outcome', 'document', 'ordered_by', 'improbability_decile', 'mean_rank']]
