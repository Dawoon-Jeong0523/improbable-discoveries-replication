"""Checks of the pair results, and the pairs among all papers (Supplementary sections S10.9 to S10.12).

Three figures put Figure 3 C under three objections: the paired patent's citations counted from outsiders only (citing
patents that share no assignee and no inventor with it), fixed effects for the patent's first assignee and first inventor
with the sector of the paper's authors, and the Foundation rank with a document's own number of citers held fixed. Two
figures place the pairs among all papers: how often a paper has a paired patent or is cited by a patent along its
improbability, and the citation gap between improbable and probable papers, step by step from all papers to the pairs of
Figure 3 C.

Each drawing function takes tables of data/si/s10_robustness and returns the figure; decile_10_table sets the checks out
as the table of the section does.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from . import stats
from .style import GRAY, INK, PAPER, PATENT, register_fonts

DECILES = np.arange(1, 11)
Z95 = 1.959964                              # half-width of a 95% interval, in standard errors
GRID = '#eeeeee'
SAME_ASSIGNEE = '#9db7d5'                   # citers from the paired patent's own assignee
DOCUMENT_COLOUR = {'paper': PAPER, 'patent': PATENT}
# the lines of one panel: the first heavy (the base model), the checks lighter
LINE_STYLES = [dict(ls='-', lw=2.4), dict(ls=(0, (5, 2)), lw=1.3), dict(ls=(0, (1.5, 1.5)), lw=1.5), dict(ls=(0, (6, 2, 1.5, 2)), lw=1.3),
               dict(ls=(0, (3, 1.2)), lw=1.0), dict(ls=(0, (8, 2)), lw=1.0), dict(ls='-', lw=0.9)]
STRATUM_STYLES = [dict(ls='-', lw=1.5), dict(ls=(0, (5, 2)), lw=1.5), dict(ls=(0, (1.5, 1.5)), lw=1.5), dict(ls=(0, (6, 2, 1.5, 2)), lw=1.5)]
CITER_STRATA = ['1–4', '5–9', '10–24', '25 or more']                 # a document's own five-year citers
CITATION_STRATA = ['0–50', '50–75', '75–90', '90–99', '99–100']     # a paper's five-year citation percentile
STRATUM_COLOURS = dict(zip(CITATION_STRATA, ['#c9c9c9', '#a3a3a3', '#7a7a7a', '#4d4d4d', '#111111']))
LINKS = {'has a paired patent': 'Has a paired patent', 'cited by a US patent': 'Cited by a US patent'}
# the models of the figure on firms and inventors: legend label, check, specification
FIRM_MODELS = [('Base', 'base', 'base'),
               ('First-assignee fixed effects', 'firms and inventors', 'first-assignee fixed effects'),
               ('First-inventor fixed effects', 'firms and inventors', 'first-inventor fixed effects'),
               ('Author sector, company assignee', 'firms and inventors', 'author sector and company assignee as controls'),
               ('All of these', 'firms and inventors', 'assignee and inventor effects, author sector')]
COUNT_MODELS = [('Base', 'base', 'base'),
                ('Own citer count held fixed', 'number of citers', 'own citer count held fixed'),
                ('Own citer count within the cohort cell', 'number of citers', 'own citer count held fixed within cohort cell')]
# the rows of the table of checks: heading, row, check, specification, the outcome set in the columns of the citation rank
RANK_AMONG_PAIRED = "Self-citation: the patent's rank among paired patents"
OWN_CITERS = "The document's own number of five-year citers"
OWN_BOTH = "The document's own numbers of five-year citers and of references"
OWN_COUNT = 'The number of Foundation citations in place of the share'     # these rows put the rank of the number in the Foundation columns
TABLE_ROWS = [
    ('Base', "Both cohort cells and the patent's decile", 'base', 'base', 'citations'),
    (RANK_AMONG_PAIRED, 'All citers', 'self-citation', 'base', 'citers, rank among paired patents'),
    (RANK_AMONG_PAIRED, 'Outsiders only', 'self-citation', 'base', 'outsider citers, rank among paired patents'),
    ('Firms and inventors', 'First-assignee fixed effects', 'firms and inventors', 'first-assignee fixed effects', 'citations'),
    ('Firms and inventors', 'First-inventor fixed effects', 'firms and inventors', 'first-inventor fixed effects', 'citations'),
    ('Firms and inventors', 'Author sector and kind of assignee as controls', 'firms and inventors',
     'author sector and company assignee as controls', 'citations'),
    ('Firms and inventors', 'Assignee and inventor fixed effects, author sector', 'firms and inventors',
     'assignee and inventor effects, author sector', 'citations'),
    ('Firms and inventors', 'Patents assigned to companies', 'firms and inventors', 'company assignees only', 'citations'),
    ('Firms and inventors', 'Universities, institutes, hospitals, governments', 'firms and inventors',
     'other institutional assignees only', 'citations'),
    (OWN_CITERS, 'As fixed effects', 'number of citers', 'own citer count held fixed', 'citations'),
    (OWN_CITERS, 'As fixed effects within the cohort cell', 'number of citers', 'own citer count held fixed within cohort cell', 'citations'),
    *[(OWN_CITERS, f'{s} citers', 'number of citers', f'own citers: {s}', 'citations') for s in CITER_STRATA],
    (OWN_BOTH, 'Citers within the cohort cell, and references', 'number of citers and references',
     'own citer count and reference count held fixed', 'citations'),
    (OWN_BOTH, 'One fixed effect per cohort cell, citers and references', 'number of citers and references',
     'cohort cell × citer count × reference count', 'citations'),
    (OWN_COUNT, 'Base model', 'number of Foundation citations', 'base', None, 'Foundation citations'),
    (OWN_COUNT, 'Citers within the cohort cell', 'number of Foundation citations', 'own citer count held fixed within cohort cell', None,
     'Foundation citations'),
    (OWN_COUNT, 'Citers within the cohort cell, and references', 'number of Foundation citations',
     'own citer count and reference count held fixed', None, 'Foundation citations'),
    (OWN_COUNT, 'One fixed effect per cohort cell, citers and references', 'number of Foundation citations',
     'cohort cell × citer count × reference count', None, 'Foundation citations')]


def plain_style():
    """The settings of these figures: matplotlib's defaults with Nimbus Sans TT at 11 points, no top and right spine,
    frameless legends, figures saved trimmed at 300 dpi."""
    font = register_fonts()
    mpl.style.use('default')
    mpl.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': [font, 'DejaVu Sans'],
        'mathtext.fontset': 'custom', 'mathtext.rm': font, 'mathtext.it': font + ':italic', 'mathtext.bf': font + ':bold',
        'mathtext.cal': font,
        'font.size': 11, 'axes.titlesize': 12, 'axes.labelsize': 11, 'axes.edgecolor': INK, 'axes.labelcolor': INK,
        'axes.spines.top': False, 'axes.spines.right': False, 'xtick.color': INK, 'ytick.color': INK, 'legend.frameon': False,
        'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'pdf.fonttype': 42, 'ps.fonttype': 42,
    })


def change_panel(ax, lines, models, ylabel, title=None, styles=LINE_STYLES, band=True):
    """Lines of the change from decile 1 of paper improbability on one axes.

    models: (legend label, check, specification, document, outcome) in the order of drawing. Lines with the same label
    share a style; the first style is heavy and, with `band`, carries its 95% interval. The marker at decile 10 is filled
    when the change differs from zero (P < 0.05). Returns the legend handles."""
    seen = {}
    ax.axhline(0, color=GRAY, lw=.8, zorder=1)
    for label, check, specification, document, outcome in models:
        r = lines[(lines.check == check) & (lines.specification == specification) & (lines.document == document)
                  & (lines.outcome == outcome)].sort_values('paper_improbability_decile')
        k = seen.setdefault(label, len(seen))
        colour = DOCUMENT_COLOUR[document]
        if k == 0 and band:
            ax.fill_between(DECILES, r.ci_low, r.ci_high, color=colour, alpha=.14, lw=0, zorder=2)
        ax.plot(DECILES, r.change, color=colour, zorder=4 - .1 * k, solid_capstyle='butt', **styles[k])
        ax.plot([DECILES[-1]], [r.change.iloc[-1]], marker='o', ms=4.6 if k == 0 else 3.2, color=colour, zorder=5,
                mfc=colour if r.p.iloc[-1] < .05 else 'white', mew=1)
    ax.set(xlim=(.6, 10.4), xticks=DECILES, xlabel='Paper improbability decile', ylabel=ylabel)
    ax.grid(axis='y', color=GRID, lw=.6)
    ax.set_axisbelow(True)
    if title:
        ax.set_title(title, loc='left', fontweight='bold', fontsize=11)
    return [Line2D([], [], color=INK, label=label, **styles[k]) for label, k in seen.items()]


def decile_10_table(lines, decimals=1):
    """The change from decile 1 to decile 10 of paper improbability under every specification, set out as the table of the
    section: the citation and Foundation ranks of the paper and of its paired patent, with the stars of the P value
    (* P < 0.05, ** P < 0.01, *** P < 0.001), and the pairs (the paper's and the patent's when they differ). In the two rows
    on self-citation the citation rank is the patent's rank among paired patents."""
    last = lines[lines.paper_improbability_decile == 10]
    rows = []
    for heading, label, check, specification, citation_rank, *rest in TABLE_ROWS:
        found = rest[0] if rest else 'foundation'          # the outcome set in the Foundation columns
        r = last[(last.check == check) & (last.specification == specification) & last.outcome.isin([citation_rank, found])]
        cell = {(o, d): stats.signed(c, decimals) + stats.stars(p) for o, d, c, p in zip(r.outcome, r.document, r.change, r.p)}
        rows.append({'check': heading, 'specification': label,
                     'citation rank, paper': cell.get((citation_rank, 'paper'), ''),
                     'citation rank, paired patent': cell.get((citation_rank, 'patent'), ''),
                     'Foundation rank, paper': cell.get((found, 'paper'), ''),
                     'Foundation rank, paired patent': cell.get((found, 'patent'), ''),
                     'pairs': '; '.join(f'{n:,}' for n in dict.fromkeys(r.pairs))})
    return pd.DataFrame(rows).set_index(['check', 'specification'])


def document_key(fig, y=.955):
    """Paper in red, paired patent in blue, above the panels."""
    fig.text(.5, y, 'Paper', color=PAPER, fontweight='bold', ha='right', va='bottom')
    fig.text(.5, y, '      Paired patent', color=PATENT, fontweight='bold', ha='left', va='bottom')


def both_documents(models, outcome):
    """The models of a panel for the paper and then for the paired patent."""
    return [(label, check, specification, document, outcome) for document in ('paper', 'patent') for label, check, specification in models]


def self_citation(lines, citers):
    """Self-citation. A: the paired patent's rank among paired patents by all its five-year citers and by outsiders only, as
    the change from decile 1 of paper improbability. B: its mean number of citers by decile, outsiders and same assignee."""
    plain_style()
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.9), gridspec_kw={'wspace': .3})
    handles = change_panel(axes[0], lines, [('All citers', 'self-citation', 'base', 'patent', 'citers, rank among paired patents'),
                                              ('Outsiders only', 'self-citation', 'base', 'patent', 'outsider citers, rank among paired patents')],
                           'Change in citation rank among\npaired patents from decile 1', 'A  Rank of the paired patent')
    axes[0].legend(handles=handles, loc='upper left', fontsize=9)
    width = .38
    axes[1].bar(citers.paper_improbability_decile - width / 2, citers.citers_outsiders, width, color=PATENT, label='Outsiders')
    axes[1].bar(citers.paper_improbability_decile + width / 2, citers.citers_same_assignee, width, color=SAME_ASSIGNEE, label='Same assignee')
    axes[1].set(xticks=DECILES, xlabel='Paper improbability decile', ylabel='Five-year citers of the paired patent (mean)')
    axes[1].set_title('B  Who cites the paired patent', loc='left', fontweight='bold', fontsize=11)
    axes[1].legend(fontsize=9, loc='upper left')
    return fig


def firms_inventors(lines):
    """Firms and inventors. The change from decile 1 in the citation percentile (A) and in the Foundation percentile (B) of
    the paper and of the paired patent: the base model, fixed effects for the patent's first assignee, for its first
    inventor, the sector of the paper's authors with the kind of assignee as controls, and all of these together."""
    plain_style()
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.3), gridspec_kw={'wspace': .3})
    for ax, outcome, ylabel, title in ((axes[0], 'citations', 'Change in citation percentile\nfrom decile 1', 'A  Citations'),
                                       (axes[1], 'foundation', 'Change in Foundation percentile\nfrom decile 1', 'B  Foundation')):
        handles = change_panel(ax, lines, both_documents(FIRM_MODELS, outcome), ylabel, title)
    axes[1].legend(handles=handles, fontsize=8.5, loc='lower left')
    document_key(fig)
    return fig


def foundation_citers(lines):
    """The Foundation rank at a fixed number of citers. A: the base model and the models that hold the document's own number
    of five-year citers fixed. B: the base model within strata of that number."""
    plain_style()
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.3), gridspec_kw={'wspace': .3})
    handles = change_panel(axes[0], lines, both_documents(COUNT_MODELS, 'foundation'),
                           'Change in Foundation percentile\nfrom decile 1', 'A  With the number of citers held fixed')
    axes[0].legend(handles=handles, fontsize=8.5, loc='lower left')
    strata = [(f'{s} citers', 'number of citers', f'own citers: {s}') for s in CITER_STRATA]
    handles = change_panel(axes[1], lines, both_documents(strata, 'foundation'), 'Change in Foundation percentile\nfrom decile 1',
                           'B  Within strata of the number of citers', styles=STRATUM_STYLES, band=False)
    axes[1].legend(handles=handles, fontsize=8.5, loc='upper left', title='Own five-year citers', title_fontsize=8.5, ncol=2,
                   columnspacing=1.2)
    axes[1].set_ylim(top=axes[1].get_ylim()[1] + 1.6)                 # room for the legend above the lines
    document_key(fig)
    return fig


def selection_rates(rates, by_stratum):
    """Links to patents along improbability. Top: the share of papers with a paired patent (left) and cited by a US patent
    (right) in each improbability decile, with 95% intervals. Bottom: the same share within strata of the five-year
    citation percentile, relative to the stratum's own rate (log scale)."""
    plain_style()
    fig, axes = plt.subplots(2, 2, figsize=(7.6, 6.2), gridspec_kw={'hspace': .42, 'wspace': .32})
    for j, (link, title) in enumerate(LINKS.items()):
        t = rates[rates.link == link].sort_values('paper_improbability_decile')
        ax = axes[0, j]
        ax.errorbar(t.paper_improbability_decile, t.rate_percent, yerr=Z95 * t.se_percent, color=PAPER, marker='o', ms=4.5, lw=1.6,
                    elinewidth=1.1, capsize=3, capthick=1.1)
        ax.set(xticks=range(1, 11), xlim=(.5, 10.5), xlabel='Paper improbability decile', ylabel='Papers (%)', ylim=(0, None))
        ax.set_title(title, loc='left', fontweight='bold')
        ax.grid(axis='y', color=GRID, lw=.7)
        ax.set_axisbelow(True)
        ax = axes[1, j]
        ax.axhline(1, color=GRAY, lw=.9, ls=(0, (4, 3)), zorder=1)
        for stratum in CITATION_STRATA:
            s = by_stratum[(by_stratum.link == link) & (by_stratum.citation_percentile_stratum == stratum)]
            ax.plot(range(1, 11), s.sort_values('paper_improbability_decile').relative_rate, color=STRATUM_COLOURS[stratum], marker='o', ms=3,
                    lw=1.3)
        ax.set_yscale('log')
        low, high = ax.get_ylim()
        ax.set_yticks([v for v in (.5, .6, .7, .8, .9, 1, 1.1, 1.2, 1.3, 1.4, 1.5) if low <= v <= high])
        ax.set_yticklabels([f'{v:g}' for v in ax.get_yticks()])
        ax.minorticks_off()
        ax.set(xticks=range(1, 11), xlim=(.5, 10.5), xlabel='Paper improbability decile', ylabel="Relative to the stratum's rate")
        ax.grid(axis='y', color=GRID, lw=.7)
        ax.set_axisbelow(True)
    axes[1, 1].legend(handles=[Line2D([], [], color=STRATUM_COLOURS[s], marker='o', ms=3, lw=1.3, label=s) for s in CITATION_STRATA],
                      title='Five-year citation percentile', loc='upper left', bbox_to_anchor=(1.02, 1.0), fontsize=9, title_fontsize=9)
    papers = int(rates[rates.link == 'has a paired patent'].papers.sum())
    fig.text(.5, -.01, f'{papers:,} papers with a reference (1980–2020); bars: 95% intervals clustered by publication year × field',
             ha='center', va='top', fontsize=8.5, color=GRAY)
    return fig


def citation_gap_ladder(ladder):
    """The citation gap step by step. For each row of the ladder, the change in the paper's five-year citation percentile
    from deciles 1-3 to 8-10 (filled) and from decile 1 to 10 (open) with 95% intervals; at the right, the mean citation
    percentile of the row's papers and their top-5% share in deciles 8-10 relative to deciles 1-3."""
    plain_style()
    fig, ax = plt.subplots(figsize=(7.4, 4.9))
    y = np.arange(len(ladder))[::-1]
    ax.axvline(0, color=GRAY, lw=.9, zorder=1)
    ax.errorbar(ladder.deciles_8_10_minus_1_3, y + .14, xerr=Z95 * ladder.se_8_10_minus_1_3, color=PAPER, marker='o', ms=5.5, ls='none',
                elinewidth=1.1, capsize=2.5, label='Deciles 8–10 minus 1–3')
    ax.errorbar(ladder.decile_10_minus_1, y - .14, xerr=Z95 * ladder.se_10_minus_1, color=PAPER, marker='o', ms=5.5, mfc='white',
                ls='none', elinewidth=1.1, capsize=2.5, label='Decile 10 minus decile 1')
    ax.set_yticks(y, [f'{row} {step[0].upper()}{step[1:]}' for row, step in zip(ladder.row, ladder.step)], fontsize=9)
    for label, unit in zip(ax.get_yticklabels(), ladder.unit):           # a row of papers in black, a row of pairs in blue
        label.set_color(INK if unit == 'papers' else PATENT)
    ax.set_xlabel("Change in the paper's five-year citation percentile (points)")
    ax.grid(axis='x', color=GRID, lw=.7)
    ax.set_axisbelow(True)
    ax.legend(loc='lower left', fontsize=9)
    ax.text(1.02, 1.01, 'mean\npercentile', transform=ax.transAxes, ha='left', va='bottom', fontsize=8.5, color=GRAY)
    ax.text(1.19, 1.01, 'top 5%:\nhigh / low', transform=ax.transAxes, ha='left', va='bottom', fontsize=8.5, color=GRAY)
    for position, r in zip(y, ladder.itertuples()):
        ax.text(1.02, position, f'{r.mean_citation_percentile:.1f}', transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=9)
        ax.text(1.19, position, f'{r.top5_ratio:.2f}', transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=9)
    fig.text(.5, -.03, 'Rows of papers in black (errors clustered by publication year × field), rows of pairs in blue (by paper and by patent)',
             ha='center', va='top', fontsize=8.5, color=GRAY)
    return fig
