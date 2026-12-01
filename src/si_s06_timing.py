"""Figures of SI section S6.6: the timing of the patent-paper pairs.

A pair's patent is dated by its filing year and its paper by its publication year. `lags` draws the distribution of the lag
between the two and its make-up in each decile of the paper's improbability; `divergence_by_timing` draws Figure 3c's four
lines (the citation and Foundation ranks of the paper and of its paired patent along paper improbability) within groups of
pairs by their timing. Both use the plain settings of `notebook_style`.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

from .style import GRAY, PAPER, PATENT, register_fonts

LAG_GROUPS = ['patent filed first (lag <= -1)', 'same year (lag 0)', 'patent 1-2 years later', 'patent 3+ years later']
GROUP_COLOURS = ['#7a8fa6', '#b9c4cf', '#e3b97f', '#c47f2c']
LAG_LO, LAG_HI = -8, 12                       # lags beyond these are pooled at the ends of panel a
LINES = [('citations', 'paper', 'Citations of the paper'), ('citations', 'patent', 'Citations of the patent'),
         ('foundation', 'paper', 'Foundation of the paper'), ('foundation', 'patent', 'Foundation of the patent')]


def notebook_style():
    """The settings of these figures: Nimbus Sans TT at 11 points, no top and
    right spines, figures saved trimmed to their content at 300 dpi."""
    register_fonts()
    mpl.rcdefaults()
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'font.size': 11, 'axes.titlesize': 12, 'axes.labelsize': 11, 'axes.edgecolor': '#222222',
                         'axes.labelcolor': '#222222', 'axes.spines.top': False, 'axes.spines.right': False,
                         'xtick.color': '#222222', 'ytick.color': '#222222', 'legend.frameon': False, 'figure.dpi': 110,
                         'savefig.dpi': 300, 'savefig.bbox': 'tight', 'pdf.fonttype': 42, 'ps.fonttype': 42,
                         'figure.facecolor': 'white'})


def _group_of(lag):
    return 0 if lag <= -1 else 1 if lag == 0 else 2 if lag <= 2 else 3


def _tick(v):
    if v == LAG_LO:
        return f'≤ {v}'.replace('-', '−')
    if v == LAG_HI:
        return f'≥ {v}'
    return f'{v:+d}'.replace('-', '−') if v else '0'


def lags(pair_lags, lag_groups_by_decile):
    """(a) The pairs by their lag in years (pair_lags.parquet), the tails pooled; (b) the share of each lag group in each
    decile of the paper's improbability (lag_groups_by_decile.parquet)."""
    notebook_style()
    counts = pair_lags.assign(lag=pair_lags.lag_years.clip(LAG_LO, LAG_HI)).groupby('lag').pairs.sum()
    pairs = int(pair_lags.pairs.sum())
    values = np.repeat(pair_lags.lag_years.to_numpy(), pair_lags.pairs.to_numpy())
    fig, (ax0, ax) = plt.subplots(2, 1, figsize=(7.2, 5.8), gridspec_kw={'height_ratios': [1, 1.1], 'hspace': .8})
    ax0.bar(counts.index, 100 * counts / counts.sum(), width=.8, color=[GROUP_COLOURS[_group_of(v)] for v in counts.index],
            edgecolor='white', linewidth=.6)
    ax0.set_xticks(range(LAG_LO, LAG_HI + 1, 2), [_tick(v) for v in range(LAG_LO, LAG_HI + 1, 2)])
    ax0.set_xlabel("the patent's filing year minus the paper's publication year (years)")
    ax0.set_ylabel('share of the pairs (%)')
    ax0.text(.99, .95, f'{pairs:,} pairs; median {np.median(values):.0f} years, mean {values.mean():.1f}', transform=ax0.transAxes,
             ha='right', va='top', fontsize=8, color=GRAY)
    ax0.spines[['top', 'right']].set_visible(False)
    ax0.set_title('A', loc='left', fontweight='bold')
    shares = lag_groups_by_decile.pivot(index='improbability_decile', columns='lag_group', values='share')[LAG_GROUPS]
    left = np.zeros(len(shares))
    for g, colour in zip(LAG_GROUPS, GROUP_COLOURS):
        ax.barh(shares.index, shares[g] * 100, left=left, color=colour, height=.75, label=g, edgecolor='white', linewidth=.6)
        left += shares[g].to_numpy() * 100
    ax.set_yticks(range(1, 11))
    ax.invert_yaxis()
    ax.set_ylabel('Paper improbability decile')
    ax.set_xlabel('share of the pairs (%)')
    ax.set_xlim(0, 100)
    ax.legend(ncol=4, fontsize=7.5, loc='lower left', bbox_to_anchor=(0, 1.01), frameon=False, borderaxespad=0)
    ax.spines[['top', 'right']].set_visible(False)
    ax.set_title('B', loc='left', fontweight='bold', pad=24)         # above the legend row
    return fig


def divergence_by_timing(lines):
    """Figure 3c's four lines (fitted change from paper-improbability decile 1 to 10) on all pairs and within every timing
    group (lines_by_timing_group.parquet, one row per group and line, in the order of the figure)."""
    notebook_style()
    order = list(dict.fromkeys(lines.sort_values('row').group))
    rows = lines.drop_duplicates('group').sort_values('row')
    seps = [r + .5 for r, b, nxt in zip(rows.row, rows.block, rows.block.shift(-1)) if isinstance(nxt, str) and nxt != b]   # between blocks
    fig, axes = plt.subplots(1, 4, figsize=(11, 6.2), sharey=True)
    ypos = {g: i for i, g in enumerate(order)}
    for ax, (outcome, document, title) in zip(axes, LINES):
        t = lines[lines.outcome.eq(outcome) & lines.document.eq(document)].set_index('group').reindex(order)
        base = t.iloc[0]
        colour = PAPER if document == 'paper' else PATENT
        ax.axvspan((base.change - 1.96 * base.se) * 100, (base.change + 1.96 * base.se) * 100, color=colour, alpha=.12, lw=0)
        ax.axvline(0, color=GRAY, lw=.8)
        for g, r in t.iterrows():
            filled = r.p < .05
            ax.errorbar(r.change * 100, ypos[g], xerr=1.96 * r.se * 100, fmt='o', color=colour, mfc=colour if filled else 'white',
                        ms=5, lw=1.1, capsize=0)
        for s in seps:
            ax.axhline(s, color='#dddddd', lw=.6)
        ax.set_title(title, fontsize=10, loc='left', color=colour)
        ax.spines[['top', 'right']].set_visible(False)
    pairs = lines.drop_duplicates('group').set_index('group').pairs
    axes[0].set_yticks(range(len(order)))
    axes[0].set_yticklabels([f'{g}  (n={int(pairs[g]):,})' for g in order], fontsize=8)
    axes[0].invert_yaxis()
    fig.suptitle('Along paper improbability: the paper loses and its patent gains in every timing group', x=0.01, ha='left', fontsize=11)
    fig.supxlabel('fitted change from paper improbability decile 1 to 10 (percentile points)', fontsize=9, y=.035)
    fig.text(0.01, 0.005, 'Points: fitted change from improbability decile 1 to 10 (9 × slope) with 95% intervals; hollow: P ≥ 0.05. '
             "Shaded: the baseline's 95% interval.", fontsize=8, color=GRAY)
    fig.tight_layout(rect=(0, 0.05, 1, 0.97))
    return fig
