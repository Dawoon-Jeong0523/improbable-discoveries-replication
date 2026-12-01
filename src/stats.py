"""Small statistics and number formats used in the notebooks."""
import math
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd


def stars(p):
    """Significance stars of a two-sided P value: * < 0.05, ** < 0.01, *** < 0.001."""
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return ''
    return '***' if p < 0.001 else '**' if p < 0.01 else '*' if p < 0.05 else ''


def stars_ns(p):
    """Stars, or ' n.s.' when the difference is not significant at 5%."""
    return stars(p) or ' n.s.'


def signed(value, decimals=1):
    """+1.2 or −1.2, with a true minus sign."""
    return f'{value:+.{decimals}f}'.replace('-', '−')


def round_half_up(value, decimals=1):
    """Round as the text is rounded: halves away from zero on the decimal representation (0.25 -> 0.3)."""
    q = Decimal(1).scaleb(-decimals)
    return float(Decimal(repr(float(value))).quantize(q, rounding=ROUND_HALF_UP))


def weighted_mean(means, ses, ns):
    """Mean of several group means weighted by their sizes, with the standard error of that mean
    (the groups are treated as independent)."""
    means, ses, ns = (np.asarray(v, float) for v in (means, ses, ns))
    w = ns / ns.sum()
    return float((w * means).sum()), float(np.sqrt(((w * ses) ** 2).sum()))


def decile_contrast(profile, low=(1, 2, 3), high=(8, 9, 10), decile='improbability_decile'):
    """Deciles 8-10 against deciles 1-3 of one decile profile.

    `profile` has one row per decile with the columns `n`, `mean` and `se`. Returns the two pooled means, their
    difference, its standard error, z and the two-sided P value (documents are independent observations).
    """
    p = profile.set_index(decile)
    lo = p.loc[list(low)]
    hi = p.loc[list(high)]
    mean_low, se_low = weighted_mean(lo['mean'], lo['se'], lo['n'])
    mean_high, se_high = weighted_mean(hi['mean'], hi['se'], hi['n'])
    diff, se = mean_high - mean_low, math.hypot(se_low, se_high)
    z = diff / se
    return pd.Series({'mean_low': mean_low, 'mean_high': mean_high, 'difference': diff, 'se': se, 'z': z,
                      'p': math.erfc(abs(z) / math.sqrt(2))})


def curvature_exponent(shares):
    """Exponent gamma of the power curve ((t + 1) / 21) ** gamma closest (least squares over years 0-19) to a
    cumulative path of 21 yearly shares. 1 is a constant rate; below 1 the path is concave (citations arrive early),
    above 1 convex (they arrive late)."""
    from scipy.optimize import minimize_scalar
    s = np.asarray(shares, float)
    x = np.arange(1, 22) / 21
    fit = minimize_scalar(lambda g: float(np.sum((s[:20] - x[:20] ** g) ** 2)), bounds=(.02, 20), method='bounded',
                          options=dict(xatol=1e-7))
    return float(fit.x)


def rank_correlation_within(table, x, y, by):
    """Spearman correlation of x and y after ranking both within the groups of `by` and centring the ranks, with its
    P value on n - 3 degrees of freedom (one mean per group removed, for two groups)."""
    from scipy.stats import t as t_dist
    a, b = (table.groupby(by)[v].rank() for v in (x, y))
    a, b = a - a.groupby(table[by]).transform('mean'), b - b.groupby(table[by]).transform('mean')
    r = float(np.corrcoef(a, b)[0, 1])
    dof = len(table) - 3
    return r, float(2 * t_dist.sf(abs(r) * np.sqrt(dof / max(1 - r * r, 1e-15)), dof))
