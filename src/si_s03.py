"""Figures of SI section S3: improbability next to the measures the science of science already uses.

The section correlates improbability with citation impact, the citation types, the CD index, the novelty of referenced
journal pairs, the sleeping-beauty coefficient, team size and links outside science, within year and field, and follows
novelty and disruption across the improbability deciles. Most of these measures are built in this study; a few are taken from
SciSciNet v2 and one, the stock-market value of patents, from Kogan et al. The functions at the end of the file take tidy
tables of data/si/s03_other_measures and return a matplotlib figure.
"""
import math

import matplotlib as mpl
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator

from .si_s09 import MUTED, model_style
from .stats import stars
from .style import (CPC_SECTIONS, FALL, FIELDS, GRAY, GRID, INK, LW, PAPER, PATENT, RISE, TYPE, ax_at, canvas, cell, field_colors, letter,
                    mm_canvas, open_axes, print_style, section_colors, section_label, size_mm, text_width_mm)

LOW_DEC, HIGH_DEC = (1, 2, 3), (8, 9, 10)        # the two ends that the brackets compare
FIELD_COLOR, SECTION_COLOR = field_colors(), section_colors()
MATRIX = GROUPS = None                           # set by the functions at the end of the file
# the labels the matrix draws for the ten measures (one label for papers and patents alike)
SHORT = {'Improbability': 'Improbability', 'Five-year citations': 'Citations (5 y)', 'Foundation share of the citers': 'Foundation share',
         'Extension share of the citers': 'Extension share', 'Generalization share of the citers': 'Generalization share',
         'CD index (disruption)': 'CD index', 'Journal-pair z-score, median': 'Pair z, median', 'CPC-pair z-score, median': 'Pair z, median',
         'Sleeping-beauty coefficient': 'Sleeping beauty', 'Authors': 'Team size', 'Inventors': 'Team size', 'References': 'References',
         'References (US patents)': 'References'}



# improbability against each measure
def draw_correlations(C):
    """One row per measure, grouped by family: Spearman's correlation of improbability with the measure within cells
    (circle); the thin line spans the correlation's range over the cohort years. Drawn are the measures built in this
    study and the stock-market value of Kogan et al.; the measures taken from SciSciNet v2 are not drawn."""
    C = C[C.source.ne('SciSciNet v2')]
    lim = max(0.2, math.ceil(max(C.rho.abs().max(), C.rho_year_min.abs().max(), C.rho_year_max.abs().max()) / 0.05) * 0.05)
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 4.4), gridspec_kw=dict(wspace=1.35))
    for ax, side, colr, title in ((axes[0], 'paper', PAPER, 'A  Papers'), (axes[1], 'patent', PATENT, 'B  Patents')):
        t = C[C.side.eq(side)]
        pos, ticks, heads, y = 0.0, [], [], {}
        for fam in t.family.drop_duplicates():
            heads.append((pos, fam))
            pos += 1
            for m in t[t.family.eq(fam)].measure.drop_duplicates():
                y[(fam, m)] = pos
                ticks.append((pos, m))
                pos += 1
            pos += .35
        for r in t.itertuples():
            yy = y[(r.family, r.measure)]
            ax.plot([r.rho_year_min, r.rho_year_max], [yy, yy], color=colr, lw=1.1, alpha=.45, solid_capstyle='round', zorder=2)
            ax.plot(r.rho, yy, ls='', marker='o', ms=5, color=colr, mec='white', mew=.7, zorder=4)
        ax.axvline(0, color=GRAY, lw=.8, zorder=1)
        ax.set_yticks([p for p, _ in ticks])
        ax.set_yticklabels([m for _, m in ticks], fontsize=7.5)
        for p, fam in heads:
            ax.annotate(fam, xy=(0, p), xycoords=('axes fraction', 'data'), xytext=(-8, 0), textcoords='offset points',
                        ha='right', va='center', fontsize=7.5, fontweight='bold', color=INK)
        ax.set_ylim(pos - .6, -.7)
        ax.set_xlim(-lim, lim)
        ax.grid(axis='x', color=GRID, lw=.7, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(axis='y', length=0)
        ax.spines['left'].set_visible(False)
        ax.set_xlabel('Rank correlation with improbability')
        ax.set_title(title, loc='left', fontweight='bold', fontsize=9)
    handles = [plt.Line2D([], [], ls='', marker='o', ms=5, color=MUTED, mec='white', mew=.7, label='all cohort years'),
               plt.Line2D([], [], color=MUTED, lw=1.1, alpha=.6, label='range over cohort years')]
    fig.legend(handles=handles, frameon=False, fontsize=7.5, loc='lower center', ncol=2, bbox_to_anchor=(.5, -.045))
    return fig


# the measures among themselves
DIVERGING = LinearSegmentedColormap.from_list('blue_grey_red', ['#0d366b', '#2a78d6', '#9ec5f4', '#cde2fb', '#f0efec',
                                                                '#fad5d3', '#f4a9a6', '#e34948', '#7a1f1f'])
VLIM = 0.8          # the colours saturate at this correlation; a stronger one keeps the end colour (its value is written in the cell)


def draw_matrix():
    """Two triangles, papers and patents: the correlation of every pair of measures, with improbability in the outlined
    first column."""
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.7), gridspec_kw=dict(wspace=.62))
    for ax, side, title in ((axes[0], 'paper', 'A  Papers'), (axes[1], 'patent', 'B  Patents')):
        names = list(MATRIX[side].index)
        M = MATRIX[side].to_numpy()[1:, :-1]             # below the diagonal: rows from the second measure, columns to the last but one
        k = len(M)
        shown = np.ma.masked_where(np.triu(np.ones((k, k), dtype=bool), 1), M)
        im = ax.imshow(shown, cmap=DIVERGING, vmin=-VLIM, vmax=VLIM)
        for i in range(k):
            for j in range(i + 1):
                ax.text(j, i, f'{M[i, j]:+.2f}'.replace('-', '−'), ha='center', va='center', fontsize=5.6,
                        color='white' if abs(M[i, j]) > .5 else INK)
        ax.set_xticks(range(k))
        ax.set_xticklabels(names[:-1], rotation=40, ha='right', fontsize=7)
        ax.set_yticks(range(k))
        ax.set_yticklabels(names[1:], fontsize=7)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.add_patch(plt.Rectangle((-.5, -.5), 1, k, fill=False, ec=INK, lw=.9, zorder=5))        # improbability's column
        ax.set_title(title, loc='left', fontweight='bold', fontsize=9)
    cb = fig.colorbar(im, ax=axes.ravel().tolist(), fraction=.022, pad=.02)
    cb.set_label("Spearman's ρ within cells", fontsize=7.5)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=7, length=2)
    return fig


# decile panels: a measure across the improbability deciles, by field and by CPC section
SIDES = {'paper': ('Papers', FIELD_COLOR, PAPER, 'all papers'), 'patent': ('Patents', SECTION_COLOR, PATENT, 'all patents')}
HEAD_H, ROW_H, LEGEND_W = 5.5, (38, 41), 55.0
FMT_PCTL = lambda v, _: f'{v:.2f}'
FMT_NUM = lambda v, _: f'{v:g}'


def column(m, head, ylabel, fmt=FMT_PCTL, ref=None, note=None):
    """One column of a decile figure: the measure, its heading, the y label, the number format, a reference level, and
    an optional note per domain ({side: text}) written above that domain's panel."""
    return dict(m=m, head=head, ylabel=ylabel, fmt=fmt, ref=ref, note=note)


def test_of(T, side, m, g='all'):
    """The test of one line: deciles 8-10 against 1-3 of a measure for a group of one domain (None when the line has none)."""
    r = T[(T.side == side) & (T.measure == m) & (T.group == g)]
    return r.iloc[0] if len(r) else None


def signed_stars(r):
    """A significant line rises (teal, upward triangle) or falls (brown, downward triangle) from deciles 1-3 to 8-10."""
    if r is None or not r['stars']:
        return '', GRAY
    return ('▲' if r['diff'] > 0 else '▼') + r['stars'], (RISE if r['diff'] > 0 else FALL)


def tail_bracket(ax, label, y0, h, text_color):
    """A bracket over deciles 1-3 and 8-10 with the result of their comparison."""
    tick = .45 * h
    for a, b in ((LOW_DEC[0], LOW_DEC[-1]), (HIGH_DEC[0], HIGH_DEC[-1])):
        ax.plot([a, a, b, b], [y0 - tick, y0, y0, y0 - tick], color=INK, lw=LW['err'], solid_capstyle='butt')
    xl, xh = np.mean(LOW_DEC), np.mean(HIGH_DEC)
    ax.plot([xl, xl, xh, xh], [y0, y0 + h, y0 + h, y0], color=INK, lw=LW['err'])
    ax.text((xl + xh) / 2, y0 + h, label or 'n.s.', ha='center', va='bottom', color=text_color, fontsize=TYPE['small'],
            fontweight='bold' if label else 'normal')


def decile_panel(c, view, side, j, ylabel=False, xlabel=False):
    """One panel: a measure across the improbability deciles, a thin line per field or section and the pooled line in black."""
    spec = view['columns'][j]
    W_, H_ = size_mm(c)
    L, B = 7.6 + (3.4 if ylabel else 0), 6.2 + (3.6 if xlabel else 0)
    ax = ax_at(c, L, B, W_ - L - 1.3, H_ - B - 4.6)
    colors = SIDES[side][1]
    t = view['P'][(view['P'].side == side) & (view['P'].measure == spec['m'])]
    grp, pooled = t[t.group != 'all'], t[t.group == 'all'].sort_values('dec')
    for g in GROUPS[side]:
        tg = grp[grp.group == g].sort_values('dec')
        if len(tg):
            ax.plot(tg.dec, tg['mean'], '-', color=colors[g], lw=LW['thin'], alpha=.9, zorder=2, solid_capstyle='round')
    lo_b, hi_b = pooled['mean'] - 1.96 * pooled.se, pooled['mean'] + 1.96 * pooled.se
    ax.fill_between(pooled.dec, lo_b, hi_b, color=INK, alpha=.22, lw=0, zorder=3)
    ax.plot(pooled.dec, pooled['mean'], '-', color=INK, lw=LW['bold'], zorder=4,
            path_effects=[pe.Stroke(linewidth=LW['bold'] + 1.4, foreground='white'), pe.Normal()])
    lo, hi = min(grp['mean'].min(), lo_b.min()), max(grp['mean'].max(), hi_b.max())
    if spec['ref'] is not None:                        # the reference level, kept inside the range
        lo, hi = min(lo, spec['ref']), max(hi, spec['ref'])
        ax.axhline(spec['ref'], color=GRAY, lw=LW['ref'], ls=(0, (3, 2)), zorder=1)
    span = hi - lo
    ax.set_ylim(lo - .05 * span, hi + .36 * span)
    for nbins in (4, 6, 8):                            # at least two labelled ticks inside the data's range
        ax.yaxis.set_major_locator(MaxNLocator(nbins=nbins, steps=[1, 2, 2.5, 5, 10]))
        ticks = [v for v in ax.get_yticks() if lo - .05 * span - 1e-12 <= v <= hi + 1e-12]
        if len(ticks) >= 2:
            break
    ax.yaxis.set_major_locator(FixedLocator(ticks)); ax.yaxis.set_major_formatter(FuncFormatter(spec['fmt']))
    lab, col = signed_stars(test_of(view['T'], side, spec['m']))
    tail_bracket(ax, lab, hi + .11 * span, .1 * span, col if lab else GRAY)
    ax.set_xlim(.5, 10.5); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    if ylabel:
        ax.set_ylabel(spec['ylabel'])
    if xlabel:
        ax.set_xlabel('Improbability decile')
    open_axes(ax, grid='y')
    if spec.get('note'):
        ax.text(.5, 1.02, spec['note'][side], transform=ax.transAxes, ha='center', va='bottom', fontsize=TYPE['small'], color=GRAY)
    return ax


def decile_legend(c, view, side, letters):
    """A line sample and name per field / Section (the pooled documents first), and each line's test in a column per panel."""
    W_, H_ = size_mm(c)
    mm = mm_canvas(c)
    who, colors, colr, pooled_label = SIDES[side]
    order = GROUPS[side]
    name_of = str if side == 'paper' else section_label
    ms = [spec['m'] for spec in view['columns']]
    tests_ = {}
    for m in ms:
        tests_[m] = {}
        for g in ['all'] + order:
            r = test_of(view['T'], side, m, g)
            if r is not None:
                tests_[m][g] = signed_stars(r)
    rows = [('all', pooled_label.capitalize(), INK)] + [(g, name_of(g), colors[g]) for g in order]
    name_w = max(text_width_mm(c, n, TYPE['small'], 'bold' if g == 'all' else 'normal') for g, n, _ in rows)
    x_name, col_w = 5.0, 4.7
    x_cols = [x_name + name_w + 2.4 + col_w * (j + .5) for j in range(len(ms))]
    top = H_ - 1.0
    mm.text(0, top, f"{who}, by {'field' if side == 'paper' else 'CPC Section'}", fontsize=TYPE['legend'], fontweight='bold',
            color=colr, va='top')
    for x_, l_ in zip(x_cols, letters):
        mm.text(x_, top, l_, ha='center', va='top', fontweight='bold', fontsize=TYPE['legend'])
    y = top - 5.0
    pitch = min(3.05, (y - 1.4 - 2.8) / (len(rows) - 1))
    for g, name, colg in rows:
        mm.plot([0, 3.8], [y, y], color=colg, lw=LW['bold'] if g == 'all' else 1.2, solid_capstyle='butt')
        mm.text(x_name, y, name, va='center', fontsize=TYPE['small'], fontweight='bold' if g == 'all' else 'normal')
        for x_, m in zip(x_cols, ms):
            s, col_ = tests_[m].get(g, ('–', GRAY))
            mm.text(x_, y - (.3 if s else 0), s or 'n.s.', ha='center', va='center', fontsize=TYPE['small'], color=col_)
        y -= pitch
    y_key, x_ = y + pitch - 2.9, x_name
    for txt, col_ in (('▲ rises', RISE), ('  ▼ falls', FALL), ('  (deciles 1–3 → 8–10)', GRAY)):
        mm.text(x_, y_key, txt, va='center', fontsize=TYPE['small'], color=col_)
        x_ += text_width_mm(c, txt, TYPE['small'], 'normal')


def own_ylabel(cols):
    """A panel carries a y label when its label differs from the panel to its left."""
    return [j == 0 or s['ylabel'] != cols[j - 1]['ylabel'] for j, s in enumerate(cols)]


def decile_row(c, view, side, letters, widths):
    """A row of panels for one domain, one per column of the view, and the row's legend."""
    W_, H_ = size_mm(c)
    x = 0
    for j, show in enumerate(own_ylabel(view['columns'])):
        pc = cell(c, x, 0, widths[j], H_)
        decile_panel(pc, view, side, j, ylabel=show, xlabel=side == 'patent')
        letter(pc, letters[j])
        x += widths[j]
    decile_legend(cell(c, x + 1.0, 0, W_ - x - 1.0, H_), view, side, letters)


def decile_figure(view):
    """Papers above patents, a panel per column and a legend per row, as the block of Figure 2 C-J."""
    cols = view['columns']
    shows = own_ylabel(cols)
    widths = [(33.5 if s else 30.5) + (8.0 if len(cols) <= 2 else 0.0) for s in shows]
    W, H = sum(widths) + LEGEND_W, HEAD_H + sum(ROW_H)
    fig = canvas(W, H)
    mm = mm_canvas(fig)
    x = 0
    for w, s, spec in zip(widths, shows, cols):
        left = x + 7.6 + (3.4 if s else 0)
        mm.text((left + x + w - 1.3) / 2, H - .4, spec['head'], ha='center', va='top', fontsize=TYPE['title'], fontweight='bold')
        x += w
    k, letters = len(cols), 'ABCDEFGHIJKLMNOP'
    decile_row(cell(fig, 0, HEAD_H, W, ROW_H[0]), view, 'paper', letters[:k], widths)
    decile_row(cell(fig, 0, HEAD_H + ROW_H[0], W, ROW_H[1]), view, 'patent', letters[k:2 * k], widths)
    return fig


# ── from the tidy tables to the figures ──────────────────────────────────────────────────────────────────────────────────
NOVELTY = [('pair z-score, median (percentile)', 'Median z, in cell'), ('pair z-score, 10th percentile (percentile)', '10th-pct z, in cell'),
           ('pair z-score, minimum (percentile)', 'Minimum z, in cell')]


def measures_style():
    """The look of the two figures on the correlations: the settings of the language-model figures at 8-point type."""
    model_style()
    mpl.rcParams.update({'font.size': 8, 'axes.titlesize': 8.5, 'axes.labelsize': 8, 'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
                         'legend.fontsize': 7.5})


def correlations_figure(correlations):
    """Improbability against each measure that is not taken from SciSciNet v2: the correlation within cells (dot) and its range
    over the cohort years (line), papers left and patents right (improbability_correlations.parquet)."""
    measures_style()
    names = {'domain': 'side', 'rho_lowest_year': 'rho_year_min', 'rho_highest_year': 'rho_year_max'}
    return draw_correlations(correlations.rename(columns=names))


def matrix_figure(measure_correlations):
    """The correlation of every pair of ten measures, improbability included, papers left and patents right
    (measure_correlations.parquet)."""
    global MATRIX
    MATRIX = {}
    for domain, rows in measure_correlations.groupby('domain'):
        order = list(rows.first_measure.unique())
        square = rows.pivot(index='first_measure', columns='second_measure', values='rho').loc[order, order]
        MATRIX[domain] = square.rename(index=SHORT, columns=SHORT)
    measures_style()
    return draw_matrix()


def _view(profiles, contrasts):
    """The two tables under the column names the panels read; sets the groups that get a line."""
    global GROUPS
    P = profiles.rename(columns={'domain': 'side', 'improbability_decile': 'dec'})
    T = contrasts.rename(columns={'domain': 'side', 'difference': 'diff'})
    GROUPS = {'paper': [g for g in FIELDS if (P.group == g).any()], 'patent': [s for s in CPC_SECTIONS if (P.group == s).any()]}
    return dict(P=P, T=T.assign(stars=T.p.map(stars)))


def novelty_figure(profiles, contrasts):
    """Three statistics of a document's pair z-scores across the improbability deciles (percentile within the cell), papers
    above patents, with the test of deciles 8-10 against 1-3 for every line."""
    print_style()
    view = _view(profiles, contrasts)
    view['columns'] = [column(measure, head, 'Mean percentile', FMT_PCTL, .5) for measure, head in NOVELTY]
    return decile_figure(view)


def disruption_figure(profiles, contrasts):
    """The five-year CD index across the improbability deciles, as its mean and as its mean percentile within the cell."""
    print_style()
    view = _view(profiles, contrasts)
    view['columns'] = [column('CD index (disruption)', 'Disruption (CD5)', 'Mean CD5', FMT_NUM, 0.),
                       column('CD index (disruption), percentile', 'CD5, ranked in cell', 'Mean percentile', FMT_PCTL, .5)]
    return decile_figure(view)
