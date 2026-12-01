"""The pairs along the paper's and the patent's improbability, once more (Supplementary sections S10.13 to S10.16).

Three figures repeat Figure 1 E to H with the panels of `pair_rows`: `windows_row` sets them in a row with a note under each
panel, without smoothing or with the Foundation share in place of the number of Foundation citations, and `patent_axis`
draws them along the improbability of the patent. `groups` gives the change in the citation rank within periods, fields
and CPC sections, `background_rates` what the background sections of citing patents say about the paired patent, and
`top5` the probability of a top-5% document when the top 5% is taken among all documents and among paired documents.
`windows_table`, `backgrounds_table` and `top5_table` set the numbers out as the tables of the section do.

Each drawing function takes tables of data/si/s10_robustness and returns the figure.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
from scipy.stats import norm

from . import stats
from .pair_rows import (DOCUMENTS, GRID, MM, N_DEC, OTHER, ROW_SHADE, WINDOWS, X, axis_of, draw_row, grid_figure, main_panels, row_style, top_words,
                        tops_drawn, tops_of)
from .stats import stars
from .style import GRAY, INK, PAPER, PATENT

Z95 = 1.959964                              # half-width of a 95% interval, in standard errors
SIDES = ('paper', 'patent')
MAIN_CUT = 5                                # the top of the distribution, in percent
CITATIONS_YLABEL = 'Change in citation percentile\nfrom decile 1'
# the Foundation outcome of panels C and D: its name, the y label of C and the last lines of the note under D
FOUNDATION = {'foundation citations': ('Foundation citations', 'Change in Foundation-citation\npercentile from decile 1',
                                        'number of Foundation citations within\nfive years, among the cited documents'),
              'foundation share': ('Foundation share', 'Change in Foundation-share\npercentile from decile 1', 'Foundation share within five years')}
PATENT_NAMES = {'paper': 'Paired papers', 'patent': 'Patents'}        # the two documents in the corners, along the patent's improbability
NS_ROOM = 6.0                               # mm more at the right of each panel along the patent: most end labels there carry "n.s."
# the rates of the backgrounds, under the names the panels use
RATE_CODE = {'names the paired patent': 'names_patent', 'names a limit where it names the patent': 'names_limit_of_patent',
             'names a limit, among backgrounds naming the patent': 'limit_given_named'}
POPULATION_CODE = {'all documents of the field or sector and year': 'corpus', 'paired documents of the cell': 'pairs'}
WINDOWS_TEXT = ', '.join(str(w) for w in WINDOWS[:-1]) + f' and {WINDOWS[-1]}'
NOTE_WINDOWS = f'Citation windows of {WINDOWS_TEXT} years\n(lighter for the shorter); band: 95%\ninterval of the five-year line'
NOTE_TOP_CITATIONS = 'Probability of a top 25, 10, 5 or 1%\ncitation count within five years'


def plain_style(size=11):
    """The settings of the figures of this module that are saved trimmed to what they draw."""
    row_style(size)
    mpl.rcParams['savefig.bbox'] = 'tight'


def windows_row(lines, tops, foundation='foundation citations', smooth=True, tops_along_patent=None):
    """Figure 1 E to H in a row, with a note under each panel: citations on three windows (A) and at the top (B), and the
    Foundation outcome named by `foundation` on three windows (C) and at the top (D): 'foundation citations', their number
    ranked among the cited documents, or 'foundation share'. smooth: the lines as smoothing splines, as in Figure 1 (the dots
    are the estimates); otherwise the estimates joined by straight lines. tops_along_patent: the tops along the patent's
    improbability; a top that holds under 0.2% of the pairs of a decile there, or here, is not drawn (in the folder's tables
    every top holds more than that, so all four are drawn with or without this table)."""
    title, ylabel, what = FOUNDATION[foundation]
    drawn = tops_of(tops, foundation)
    keep = tops_drawn(drawn, *([] if tops_along_patent is None else [tops_of(tops_along_patent, foundation)]))
    left = [m for m in ROW_SHADE if m not in keep]
    panels = [('A', 'Citations', 'Mean rank', 'change', ('citations', CITATIONS_YLABEL)),
              ('B', 'Citations', 'The top of the distribution', 'ratio', tops_of(tops, 'citations')),
              ('C', title, 'Mean rank', 'change', (foundation, ylabel)),
              ('D', title, 'The top of the distribution', 'ratio', drawn[drawn.measure.isin(keep)])]
    note = f'Probability of a top {top_words(keep)}\n{what}' + (f'\n(no top {top_words(left)}: the share ties at 1)' if left else '')
    return draw_row(panels, {'A': NOTE_WINDOWS, 'B': NOTE_TOP_CITATIONS, 'C': NOTE_WINDOWS, 'D': note}, smooth, axis_of(lines))


def patent_axis(lines_along_patent, tops_along_patent, lines, tops):
    """Figure 1 E to H along the improbability of the patent, in two rows of two: the patent in blue, its paired paper in red.
    lines, tops: the tables of Figure 1 E to H along the paper's improbability, whose range the y axes cover as well, so that
    the two figures read on one scale."""
    axis = axis_of(lines_along_patent, 'patent', names=PATENT_NAMES, beside=lines)
    beside = (tops_of(tops, 'citations'), tops_of(tops, 'foundation citations'))
    return grid_figure(main_panels('ABCD', tops_along_patent), axis, beside=beside, extra_right=NS_ROOM)


GROUPS_SIZE = (5.4, 4.5)            # inches


def groups_panel(g_ax, table):
    """The change in citation percentile at decile 10 within each period, field and CPC Section, for the paper and for the
    paired patent, with its 95% interval (open marker: not significant)."""
    rows = table[['kind', 'group']].drop_duplicates().reset_index(drop=True)
    ypos, labels, y = {}, [], 0
    for kind in rows.kind.unique():
        labels.append((y, kind, True))
        y += 1
        for g in rows[rows.kind == kind].group:
            ypos[(kind, g)] = y
            labels.append((y, g, False))
            y += 1
        y += .4
    g_ax.axvline(0, color=GRAY, lw=.8, zorder=1)
    for doc, (label, colour) in DOCUMENTS.items():
        r = table[table.document == doc]
        yy = np.array([ypos[(k, g)] for k, g in zip(r.kind, r.group)])
        g_ax.errorbar(r.change, yy, xerr=Z95 * r.se, fmt='none', ecolor=colour, elinewidth=1.1, capsize=2, zorder=3)
        sig = (r.p < .05).to_numpy()
        g_ax.plot(r.change[sig], yy[sig], 'o', ms=4.4, color=colour, zorder=4)
        g_ax.plot(r.change[~sig], yy[~sig], 'o', ms=4.4, mfc='white', mec=colour, zorder=4)
    g_ax.set_yticks([v for v, _, head in labels if not head], [t for _, t, head in labels if not head], fontsize=8.2)
    for v, t, head in labels:
        if head:
            g_ax.text(-.03, v, t, transform=g_ax.get_yaxis_transform(), ha='right', va='center', fontsize=8.6, fontweight='bold')
    g_ax.set_ylim(y - .6, -.8)
    g_ax.tick_params(axis='y', length=0)
    g_ax.set(xlabel='Change in citation percentile,\ndecile 10 against decile 1')
    g_ax.xaxis.set_major_locator(MultipleLocator(2))
    g_ax.grid(axis='x', color=GRID, lw=.6)
    g_ax.set_axisbelow(True)


def groups(table):
    """The change in the five-year citation rank from decile 1 to decile 10 of paper improbability within each period, field
    and CPC section, for the paper (red) and the paired patent (blue)."""
    plain_style()
    fig, g_ax = plt.subplots(figsize=GROUPS_SIZE)
    fig.subplots_adjust(left=.36, right=.97, top=.97, bottom=.2)
    groups_panel(g_ax, table.rename(columns={'grouping': 'kind'}))
    fig.text(.97, .012, 'Paper (red) and paired patent (blue); bars: 95% intervals; open markers: not significant', ha='right', va='bottom',
             fontsize=8, color=GRAY)
    return fig


AXES = {'paper': ("by the paired paper's improbability", PAPER), 'patent': ("by the patent's own improbability", PATENT)}
CITERS = {'all': 'all citing patents', 'outsiders': 'outsiders only'}
PANELS = {'names_patent': 'The background names\nthe paired patent', 'names_limit_of_patent': 'It names a limit\nwhere it names the patent',
          'limit_given_named': 'A limit is named, among the\nbackgrounds that name the patent'}
SHIFT = {('paper', 'all'): -.15, ('paper', 'outsiders'): -.05, ('patent', 'all'): .05, ('patent', 'outsiders'): .15}   # the series side by side


def background_rates(rates, change=False):
    """What the backgrounds of citing patents say, by decile of the paired paper's improbability (red) and of the patent's
    own (blue), over all citing patents (filled) and over outsiders (open): the three rates as means over the pairs with
    95% intervals, or their change from decile 1 (change=True)."""
    plain_style()
    table = rates.rename(columns={'ordered_by': 'axis', 'citing_patents': 'citers', 'improbability_decile': 'decile', 'mean_percent': 'mean'})
    table = table.assign(label=table.rate.map(RATE_CODE))
    counted = table[(table.axis == 'paper') & (table.citers == 'all')].groupby('label').pairs.sum()
    fig, axes = plt.subplots(1, 3, figsize=(12.4, 3.7), gridspec_kw={'wspace': .36})
    for ax, (lab, title), letter in zip(axes, PANELS.items(), 'ABC'):
        if change:
            ax.axhline(0, color=GRAY, lw=.9, ls=(0, (4, 3)), zorder=1)
        for axis, (_, colour) in AXES.items():
            for tag in CITERS:
                t = table[(table.axis == axis) & (table.citers == tag) & (table.label == lab)].sort_values('decile')
                y, half = (t.change, Z95 * t.change_se) if change else (t['mean'], Z95 * t.se)
                ax.errorbar(t.decile + SHIFT[(axis, tag)], y, yerr=half, color=colour, marker='o', ms=4, lw=1.4, elinewidth=.9, capsize=2.2,
                            ls='-' if tag == 'all' else (0, (4, 2)), mfc=colour if tag == 'all' else 'white')
        ax.set(xlim=(.5, N_DEC + .5), xticks=range(1, N_DEC + 1), xlabel='Improbability decile')
        ax.set_ylabel('Change from decile 1\n(percentage points)' if change else ('Citations (%)' if lab != 'limit_given_named' else 'Citations that name the patent (%)'))
        ax.grid(axis='y', color=GRID, lw=.7)
        ax.set_axisbelow(True)
        ax.text(-.2, 1.1, letter, transform=ax.transAxes, fontweight='bold', fontsize=plt.rcParams['font.size'] + 2, va='bottom')
        ax.set_title(title, fontsize=plt.rcParams['font.size'])
    handles = ([Line2D([], [], color=colour, lw=1.6, label=text[0].upper() + text[1:]) for text, colour in AXES.values()]
               + [Line2D([], [], color=INK, lw=1.4, marker='o', ms=4, ls='-' if tag == 'all' else (0, (4, 2)), mfc=INK if tag == 'all' else 'white',
                         label=text[0].upper() + text[1:]) for tag, text in CITERS.items()])
    fig.legend(handles=handles, loc='upper center', ncol=4, bbox_to_anchor=(.5, -.03), fontsize=9, handlelength=2.6, columnspacing=2.2)
    fig.text(.9, -.13, f"Mean over the pairs and 95% interval; {counted['names_patent']:,} pairs (A, B), "
             f"{counted['limit_given_named']:,} (C)", ha='right', va='top', fontsize=8.5, color=GRAY)
    return fig


TYPE = dict(letter=9, title=7, label=7, tick=6.5, annot=6.5, small=6)
SIDE_COLOR, SIDE_NAME = {'paper': PAPER, 'patent': PATENT}, {'paper': 'Papers', 'patent': 'Paired patents'}
POP_STYLE = {'corpus': dict(alpha=0.45, lw=1.1, name='of all documents'), 'pairs': dict(alpha=1.0, lw=1.6, name='of the pair documents of the cell')}


def line_of(table, col, side, what='level'):
    """One line of the figure: the deciles and the values (`what`: the model's probability, or the raw share) of a population and document."""
    t = table[(table.measure == col) & (table.document == side) & (table.along == 'paper')].sort_values('decile')
    return t.decile.to_numpy(), t[what].to_numpy()


def top5(lines, by_population):
    """The probability of a top-5% document by decile of paper improbability, for papers and paired patents: the top 5% of all
    documents (light lines) and of the paired documents of the cell (full lines). Top: the probability under Figure 3's model
    (open dots: the raw shares of the decile). Bottom: the same lines relative to decile 1, with the ratio at decile 10 and the
    stars of the test of decile 10 against decile 1 (by_population holds the tests)."""
    plain_style(TYPE['tick'])
    table = lines.assign(measure=lines.population.map(POPULATION_CODE) + f'_{MAIN_CUT}', along='paper').rename(
        columns={'paper_improbability_decile': 'decile', 'probability_percent': 'level', 'raw_percent': 'raw'})
    tests = by_population.assign(measure=by_population.population.map(POPULATION_CODE) + f'_{MAIN_CUT}', axis='paper').dropna(subset=['measure'])
    tests = tests.set_index(['measure', 'document', 'axis'])
    fig, axes = plt.subplots(2, 2, figsize=(125 * MM, 105 * MM), sharex=True)
    for j, side in enumerate(SIDES):
        top, low, c = axes[0, j], axes[1, j], SIDE_COLOR[side]
        for pop, st in POP_STYLE.items():
            col = f'{pop}_{MAIN_CUT}'
            x, y = line_of(table, col, side)
            _, raw = line_of(table, col, side, 'raw')
            top.plot(x, y, color=c, lw=st['lw'], alpha=st['alpha'], marker='o', ms=2.6, mew=0, solid_capstyle='round')
            top.plot(x, raw, ls='none', marker='o', ms=2.6, mfc='white', mec=c, mew=0.6, alpha=st['alpha'], zorder=1)
            low.plot(x, y / y[0], color=c, lw=st['lw'], alpha=st['alpha'], marker='o', ms=2.6, mew=0, solid_capstyle='round')
            t = tests.loc[(col, side, 'paper')]
            low.annotate(f"×{y[-1] / y[0]:.2f}{stars(t.p) or ' n.s.'}", xy=(x[-1], y[-1] / y[0]), xytext=(3, 0), textcoords='offset points',
                         fontsize=TYPE['annot'], color=c, alpha=max(st['alpha'], .75), ha='left', va='center')
        low.axhline(1, color='#888888', lw=0.6, zorder=0)
        top.set_title(SIDE_NAME[side], fontsize=TYPE['title'], fontweight='bold', color=c, loc='left', pad=4)
        top.set_ylim(0, None)
        low.set_yscale('log')
        ticks = [t_ for t_ in (.5, .6, .7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2) if low.get_ylim()[0] <= t_ <= low.get_ylim()[1]]
        low.set_yticks(ticks); low.set_yticklabels([f'×{t_:g}' for t_ in ticks]); low.minorticks_off()
        low.set_xlabel('Paper improbability decile', fontsize=TYPE['label'])
        low.set_xticks([1, 5, 10]); low.set_xlim(0.6, 12.4)
        for ax in (top, low):
            ax.tick_params(labelsize=TYPE['tick'], width=0.5, length=2.5)
            for s in ax.spines.values():
                s.set_linewidth(0.5)
            ax.grid(axis='y', color='#eeeeee', lw=0.35)
            ax.set_axisbelow(True)
    axes[0, 0].set_ylabel(f'Probability of a top-{MAIN_CUT}% document (%)', fontsize=TYPE['label'])
    axes[1, 0].set_ylabel('Relative to decile 1', fontsize=TYPE['label'])
    key = [plt.Line2D([], [], color='#444444', lw=st['lw'], alpha=st['alpha'], marker='o', ms=2.6, mew=0, label=f"top {MAIN_CUT}% {st['name']}") for st in POP_STYLE.values()]
    key.append(plt.Line2D([], [], ls='none', marker='o', ms=2.6, mfc='white', mec='#444444', mew=0.6, label='raw share of the decile'))
    fig.legend(handles=key, loc='upper center', ncol=3, fontsize=TYPE['small'], frameon=False, handlelength=2.2, columnspacing=1.6, bbox_to_anchor=(0.54, 1.0))
    fig.subplots_adjust(left=0.10, right=0.985, top=0.90, bottom=0.10, wspace=0.26, hspace=0.12)
    return fig


def change_cell(row, decimals=2):
    """A change as the tables print it: its sign, the stars of its P value (n.s. when it is not significant) and its 95%
    interval."""
    interval = f'{stats.signed(row.ci_low, decimals)} to {stats.signed(row.ci_high, decimals)}'
    return f'{stats.signed(row.change, decimals)}{stats.stars_ns(row.p)} ({interval})'


def ratio_cell(row):
    """A ratio to decile 1 as the tables print it, with the stars of its difference from 1 and its 95% interval."""
    p = 2 * norm.sf(abs(row.ratio - 1) / row.se)
    return f'×{row.ratio:.2f}{stats.stars_ns(p)} ({row.ci_low:.2f} to {row.ci_high:.2f})'


def windows_table(lines, tops, first='paper'):
    """Decile 10 against decile 1, set out as the tables of the two subsections on the citation windows: the change of each
    outcome on the three windows (percentile points, 95% interval) and the probability of each top on the five-year window
    relative to decile 1. The deciles are those of the paper's improbability or of the patent's, whichever the tables hold;
    first: the document of the first column (the one whose improbability orders the pairs)."""
    by = X if X in lines.columns else OTHER
    last, top = lines[lines[by] == N_DEC], tops[tops[by] == N_DEC]
    second = 'patent' if first == 'paper' else 'paper'
    names = {first: first, second: f'paired {second}'}
    rows = []
    for outcome in dict.fromkeys(last.outcome):
        for window in WINDOWS:
            r = last[(last.outcome == outcome) & (last.window_years == window)].set_index('document')
            rows.append({'part': 'change from decile 1', 'outcome': outcome, 'window or top': f'{window} years', 'pairs': f'{r.pairs.iloc[0]:,}',
                         **{names[d]: change_cell(r.loc[d]) for d in (first, second)}})
    for outcome in dict.fromkeys(top.outcome):
        for name in ROW_SHADE:
            r = top[(top.outcome == outcome) & (top.top == name)].set_index('document')
            rows.append({'part': 'top, relative to decile 1', 'outcome': outcome, 'window or top': name.lower(), 'pairs': f'{r.pairs.iloc[0]:,}',
                         **{names[d]: ratio_cell(r.loc[d]) for d in (first, second)}})
    return pd.DataFrame(rows).set_index(['part', 'outcome', 'window or top'])


def backgrounds_table(rates):
    """The rates of the backgrounds in decile 1 and decile 10 of paper improbability, with the change and its 95% interval
    (percentage points), over all citing patents and over outsiders, as the table of the subsection sets them out."""
    along = rates[rates.ordered_by == 'paper']
    rows = []
    for citing in ('all', 'outsiders'):
        for rate in RATE_CODE:
            r = along[(along.citing_patents == citing) & (along.rate == rate)].set_index('improbability_decile')
            d = 1 if RATE_CODE[rate] == 'limit_given_named' else 2
            rows.append({'citing patents': citing, 'rate': rate, 'decile 1': f'{r.mean_percent[1]:.{d}f}%', 'decile 10': f'{r.mean_percent[N_DEC]:.{d}f}%',
                         'change': stats.signed(r.change[N_DEC], d),
                         '95% interval': f'{stats.signed(r.change_ci_low[N_DEC], d)} to {stats.signed(r.change_ci_high[N_DEC], d)}'})
    return pd.DataFrame(rows).set_index(['citing patents', 'rate'])


def top5_table(by_population):
    """The probability of a top-5% document in decile 1 of paper improbability (percent), its change to decile 10 (percentage
    points, with the stars of its P value) and the change relative to decile 1, for the paper and for the paired patent, one
    row per population in which the top 5% is taken."""
    rows = []
    for population in dict.fromkeys(by_population.population):
        r = by_population[by_population.population == population].set_index('document')
        row = {'the top 5% of': population}
        for document, name in (('paper', 'paper'), ('patent', 'paired patent')):
            t = r.loc[document]
            row.update({f'{name}, decile 1': f'{t.decile_1_percent:.1f}', f'{name}, change': stats.signed(t.change, 1) + stats.stars(t.p),
                        f'{name}, relative': stats.signed(t.relative_change_percent, 0) + '%'})
        rows.append(row)
    return pd.DataFrame(rows).set_index('the top 5% of')
