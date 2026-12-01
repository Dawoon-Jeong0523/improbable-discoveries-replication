"""Supplementary section S4: the timing of citations, the analyses behind Figure S12 (drawn by `si_s04_accumulation`).

Eleven figures. `labelled_paths` and `generalization_paths` name every arrival curve of Figure S12 d, e. `shape_correlates`
sets the curvature exponent of each field and CPC section against six of its traits, and `shape_correlates_subgroups` that
of every OpenAlex subfield and CPC subclass. `cohort_shares` follows the shares of the three citation types over the
publication and filing cohorts. `size_curvature_subgroups` sets the
exponent of every OpenAlex subfield and CPC subclass against its number of documents, each domain in a panel of its own (the
groups of Figure S12 C), and `size_curvature_topics_groups` that of every OpenAlex topic and CPC main group, one level further
down. `foundation_delay` asks how much of
the late arrival of Foundation citations follows from their definition. `ten_year_paths`, `citation_minimum` and
`patent_clocks` repeat Figure S12 b on a ten-year window, with every document weighted the same, and on other patent
clocks. Each function takes tidy tables of data/si/s04_timing and returns the figure.

The six figures drawn at a large size share the settings of `si_style`; they are saved trimmed. `shape_correlates` is drawn
at its printed size (180 x 102 mm), as is `shape_correlates_subgroups`; the two figures of the subgroups' size at 180 x 160 mm
and `cohort_shares` at 130 x 58 mm, in the style of Figure S12.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator, NullLocator, PercentFormatter

from .stats import stars
from .style import CITATION_TYPE, CPC_SECTIONS, FIELDS, GRAY, INK, LIGHT, MM, PAPER, PATENT, field_colors, register_fonts, section_colors
from .style import FULL_WIDTH, LW, TYPE, ax_at, canvas, cell, letter, mm_canvas, mm_to_data, print_style, size_mm
from .style import section_label as section_short

YEARS = 20                                   # the window of Figure S12
YEAR_COLUMNS = [f's{t}' for t in range(YEARS + 1)]
CODE ={'foundation': 'F', 'extension': 'E', 'generalization': 'G', 'all citations': 'all citers'}
MIN_GROUP_DOCUMENTS = 1000                   # a field or section is drawn when this many documents have a citation of the type
SIZE = dict(label=18, legend=12, tick=12, note=12, inset=11)   # font sizes of the large panels (points)
GRID = '#eeeeee'
FIELD_COLOR, SECTION_COLOR = field_colors(), section_colors()
PERCENT = PercentFormatter(1.0, decimals=0)

# the tables the figures read, in the layout of the drawing code (one row per curve, the yearly shares in s0, s1, ...);
# the functions at the end of the module fill them in from the tidy tables
PATHS = TEN_YEAR_PATHS = BY_MINIMUM = CLOCKS = MODEL_PATHS = POOL_SHARES = LEADS = TRAITS_BY_GROUP = CORRELATIONS = None
SUBGROUP_TRAITS = SUBGROUP_CORRELATIONS = COHORT_SHARES = None
WINDOW, FIRST_COHORT, LAST_COHORT = 5, 1980, 2013   # the cohorts of the shares by cohort: complete five-year filing windows
AIPA_BAND = (1996, 2000)                    # the filing cohorts whose five-year windows begin to take in published applications


def si_style():
    """Matplotlib settings of the large panels: Nimbus Sans TT (a Helvetica clone), 18-point labels, 12-point legends and
    ticks, figures saved trimmed."""
    register_fonts()
    mpl.style.use('default')
    mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'], 'axes.labelsize': SIZE['label'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'legend.fontsize': SIZE['legend'], 'xtick.labelsize': SIZE['tick'], 'ytick.labelsize': SIZE['tick'],
                         'axes.spines.top': True, 'axes.spines.right': True, 'legend.frameon': True,
                         'pdf.fonttype': 42, 'ps.fonttype': 42, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                         'figure.facecolor': 'white', 'savefig.facecolor': 'white', 'figure.dpi': 72,
                         'axes.unicode_minus': True})


def quiet_axes(ax):
    """Hide the top and right spines."""
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)


def section_label(s):
    """'H — Electricity'."""
    return f'{s} — {CPC_SECTIONS[s]}' if s in CPC_SECTIONS else str(s)


def above_diagonal(path, h=YEARS):
    """Mean height of a cumulative curve above the straight line of a constant rate (D): larger means earlier."""
    return float(np.mean(np.asarray(path, float) - np.arange(h + 1) / h))


LINE_WEIGHT = {'paper': 3.0, 'patent': 1.25}     # as in Figure S12B: papers in a heavy line, patents in a light one (points)
DASH_POINTS = (7.0, 3.8)                         # a dash and its gap in points, the same at either weight


def type_linestyle(k, lw):
    """Figure S12's line styles: Extension dashed, the other types solid. Matplotlib scales a dash pattern by the line's weight,
    so the pattern is divided by it."""
    return (0, (DASH_POINTS[0] / lw, DASH_POINTS[1] / lw)) if k == 'E' else '-'


def casing(lw):
    """A white edge under a light solid line, which keeps it visible where it runs on a heavy one."""
    return [patheffects.withStroke(linewidth=lw + 1.6, foreground='white')]


def fe_paths_panel(fig, cell, side, title=None, min_docs=MIN_GROUP_DOCUMENTS):
    """Foundation (solid) and Extension (dashed) of every field / Section, every document in black, named by D."""
    cols_ = cell.subgridspec(1, 4, width_ratios=[.55, .42, 1.5, .55], wspace=.03)
    t = np.arange(YEARS + 1)
    ax = fig.add_subplot(cols_[2])
    sub = PATHS[PATHS.side == side]
    F, E = sub[sub.type == 'F'].set_index('group'), sub[sub.type == 'E'].set_index('group')
    order, colour, name_of = (FIELDS, FIELD_COLOR, str) if side == 'paper' else (list(CPC_SECTIONS), SECTION_COLOR, section_label)
    groups = [g for g in order if g in F.index and g in E.index and min(F.n[g], E.n[g]) >= min_docs]
    ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=1)
    for g in groups:
        ax.plot(t, F.loc[g, YEAR_COLUMNS].to_numpy(float), '-', color=colour[g], lw=1.6)
        ax.plot(t, E.loc[g, YEAR_COLUMNS].to_numpy(float), ls=(0, (5, 2.5)), color=colour[g], lw=1.6)
    ax.plot(t, F.loc['all', YEAR_COLUMNS].to_numpy(float), '-', color=INK, lw=3)
    ax.plot(t, E.loc['all', YEAR_COLUMNS].to_numpy(float), ls=(0, (5, 2.5)), color=INK, lw=3)
    ax.set(xlim=(0, YEARS), ylim=(-0.01, 1.01))
    ax.set_xlabel(f"years since {'publication' if side == 'paper' else 'application'}", fontsize=24)
    ax.set_ylabel(f'share of the {YEARS}-year\nciters of the type', fontsize=24, linespacing=1.1)
    ax.tick_params(labelsize=16); ax.set_xticks(range(0, YEARS + 1, 5)); ax.yaxis.set_major_formatter(PERCENT); quiet_axes(ax)
    if title:
        ax.set_title(title, loc='left', fontsize=SIZE['label'] - 2)
    for g_lab, paths, x, ha, name, head_on_top in ((cols_[0], E, 1.0, 'right', 'Extension (dashed)\nmost concave', True),
                                                    (cols_[3], F, 0.0, 'left', 'Foundation (solid)\nmost convex', False)):
        lab_ax = fig.add_subplot(g_lab); lab_ax.set_xlim(0, 1); lab_ax.set_ylim(0, 1); lab_ax.axis('off')
        D = {g: above_diagonal(paths.loc[g, YEAR_COLUMNS]) for g in groups + ['all']}
        ranked = ['all'] + sorted(groups, key=lambda g: -D[g])
        for i, g in enumerate(ranked):
            text = (name_of(g) if g != 'all' else f'all {side}s') + f'  ({D[g]:+.3f})'
            lab_ax.text(x, 0.87 - i * 0.075, text, ha=ha, va='center', fontsize=SIZE['note'], color=INK if g == 'all' else colour[g],
                        fontweight='bold' if g == 'all' else 'normal')
        y_name = 0.99 if head_on_top else 0.87 - (len(ranked) - 1) * 0.075 - 0.045
        lab_ax.text(x, y_name, name, ha=ha, va='top', fontsize=SIZE['note'] + 1, fontweight='bold', color=INK)
    return groups


def generalization_paths_panel(fig, cell, side, min_docs=MIN_GROUP_DOCUMENTS):
    """The Generalization paths of every field / Section, every document in black, named by D."""
    paths = PATHS[(PATHS.side == side) & (PATHS.type == 'G')].set_index('group')
    order, colours, name_of = (FIELDS, FIELD_COLOR, str) if side == 'paper' else (list(CPC_SECTIONS), SECTION_COLOR, section_label)
    groups = [g for g in order if g in paths.index and paths.loc[g, 'n'] >= min_docs]
    D = {g: above_diagonal(paths.loc[g, YEAR_COLUMNS]) for g in ['all'] + groups}
    ranked = sorted(groups, key=lambda g: -D[g])
    sub = cell.subgridspec(1, 2, width_ratios=[1.5, .8], wspace=.06)
    ax, labels = fig.add_subplot(sub[0]), fig.add_subplot(sub[1])
    t = np.arange(YEARS + 1)
    ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=1)
    for g in ranked:
        ax.plot(t, paths.loc[g, YEAR_COLUMNS].to_numpy(float), '-', color=colours[g], lw=1.6)
    ax.plot(t, paths.loc['all', YEAR_COLUMNS].to_numpy(float), '-', color=INK, lw=3)
    ax.set(xlim=(0, YEARS), ylim=(-.01, 1.01), xlabel=f"years since {'publication' if side == 'paper' else 'application'}",
           ylabel=f'share of the {YEARS}-year Generalization citers')
    ax.set_xticks(range(0, YEARS + 1, 5)); ax.yaxis.set_major_formatter(PERCENT); quiet_axes(ax)
    labels.set(xlim=(0, 1), ylim=(0, 1)); labels.axis('off')
    labels.text(0, .99, 'Generalization (solid)\nearlier paths first', ha='left', va='top', fontsize=SIZE['note'] + 1, fontweight='bold', color=INK)
    for i, g in enumerate(['all'] + ranked):
        labels.text(0, .84 - i * .072, (f'all {side}s' if g == 'all' else name_of(g)) + f'  ({D[g]:+.3f})', ha='left', va='center',
                    fontsize=SIZE['note'], color=INK if g == 'all' else colours[g], fontweight='bold' if g == 'all' else 'normal')
    return groups


def draw_labelled_paths(fig):
    """Papers by field (top) and patents by CPC section (bottom)."""
    gs = fig.add_gridspec(2, 1, hspace=.32)
    fe_paths_panel(fig, gs[0], 'paper', 'A  Papers by field: Foundation (solid) and Extension (dashed)')
    fe_paths_panel(fig, gs[1], 'patent', 'B  Patents by CPC Section (grant + application citations, years since application)')


def draw_generalization_paths(fig):
    """Papers by field (top) and patents by CPC section (bottom)."""
    gs = fig.add_gridspec(2, 1, hspace=.3)
    generalization_paths_panel(fig, gs[0], 'paper')
    generalization_paths_panel(fig, gs[1], 'patent')


KIND_STYLE = {'F': (CITATION_TYPE['F'][1], 'o', 'Foundation'), 'E': (CITATION_TYPE['E'][1], 'D', 'Extension'),
              'G': (CITATION_TYPE['G'][1], 's', 'Generalization'), 'all citers': (INK, 'X', 'every citer')}


PRINT_RC = {'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'], 'font.size': 6, 'axes.labelsize': 7,
            'xtick.labelsize': 6, 'ytick.labelsize': 6, 'axes.linewidth': .5, 'xtick.major.width': .5, 'ytick.major.width': .5,
            'xtick.major.size': 1.8, 'ytick.major.size': 1.8, 'xtick.major.pad': 1.2, 'ytick.major.pad': 1.2, 'axes.labelpad': 2.0,
            'axes.spines.top': False, 'axes.spines.right': False, 'savefig.bbox': None, 'figure.dpi': 110, 'lines.linewidth': .7}
N_SPAN = (5.22, 6.70)                 # log10 of the papers' axis of N (166,000 to 5,000,000)
N_SHIFT = float(np.log10(5))          # the patents' axis lies a factor of five lower (33,000 to 1,000,000)
N_TICKS = {'paper': ([5e5, 1e6, 2e6, 4e6], 1e6, 'M'), 'patent': ([5e4, 1e5, 2e5, 4e5, 8e5], 1e3, 'k')}
TRAITS = [('N', 'log10_N', 'Number of\ndocuments, N', True),
          ('ref_mean', 'ref_mean', 'References per\ndocument (mean)', False),
          ('tok_median', 'tok_median', 'Abstract length\n(median tokens)', False),
          ('mean_degree', 'mean_degree', 'Edges per node, L / N\n(citers per document)', False),
          ('density', 'log10_density', 'Edges per possible pair,\nL / (N(N − 1))', True),
          ('closure', 'closure', 'Local closure,\n(F + E) / C', False)]


def signed2(v):
    """A correlation with its sign and a true minus."""
    return f'{v:+.2f}'.replace('-', '−')


def trait_span(v, log, pad=.12):
    """The limits of a trait's axis: its range with a margin (on log10 of the trait when the axis is logarithmic)."""
    v = np.log10(v) if log else np.asarray(v, float)
    lo, hi = float(np.min(v)), float(np.max(v))
    return lo - pad * (hi - lo), hi + pad * (hi - lo)


def draw_shape_correlates(fig, W=180.0, H_=102.0):
    """Gamma of the F, E and G paths (rows) against six traits (columns): the fields on the bottom axes (circles, solid lines),
    the Sections on the top axes (squares, dashed lines), each point in its colour of Figure S12 d, e; each side's least-squares
    line (on log10 of the trait where its axis is logarithmic); Spearman's rho across fields, across Sections and with both
    ranked within side."""
    L, R, TOP, BOT, GX, GY = 12.0, 1.0, 15.0, 9.5, 4.2, 2.6
    nc = len(TRAITS)
    pw, ph = (W - L - R - GX * (nc - 1)) / nc, (H_ - TOP - BOT - 2 * GY) / 3
    rho = CORRELATIONS[CORRELATIONS.measure.eq('log2_gamma')].set_index(['type', 'correlate', 'scope'])
    d3 = TRAITS_BY_GROUP[TRAITS_BY_GROUP.type.isin(['F', 'E', 'G'])]
    for j, (col, key, title, log) in enumerate(TRAITS):
        if col == 'N':
            span = {'paper': N_SPAN, 'patent': (N_SPAN[0] - N_SHIFT, N_SPAN[1] - N_SHIFT)}
            for s_ in ('paper', 'patent'):          # every field and Section lies inside its axis
                n_ = np.log10(d3[d3.side.eq(s_)].drop_duplicates('group')[col].to_numpy(float))
                assert span[s_][0] < n_.min() and n_.max() < span[s_][1], (s_, n_.min(), n_.max(), span[s_])
        else:
            span = {s: trait_span(d3[d3.side.eq(s)].drop_duplicates('group')[col], log) for s in ('paper', 'patent')}
        for i, k in enumerate(['F', 'E', 'G']):
            d, colr = d3[d3.type.eq(k)], KIND_STYLE[k][0]               # colr: the type's colour, for its label
            lo, hi = float(d.gamma.min()), float(d.gamma.max())
            pad = .1 * (hi - lo)
            ax = fig.add_axes([(L + j * (pw + GX)) / W, (BOT + (2 - i) * (ph + GY)) / H_, pw / W, ph / H_])
            at = ax.twiny()                               # the patents' axis, on top
            ax.set_ylim(lo - pad, hi + 3.6 * pad)
            if lo < 1 < hi:
                ax.axhline(1, color=GRAY, lw=.6, ls=':', zorder=1)
            for side, a_, mk, ls, colour in (('paper', ax, 'o', '-', FIELD_COLOR), ('patent', at, 's', (0, (3.4, 1.7)), SECTION_COLOR)):
                g = d[d.side.eq(side)]
                x = g[col].to_numpy(float)
                xv = np.log10(x) if log else x
                b, c0 = np.polyfit(xv, g.gamma.to_numpy(float), 1)
                xx = np.linspace(xv.min(), xv.max(), 40)
                a_.plot(10 ** xx if log else xx, c0 + b * xx, color=INK, lw=.7, ls=ls, alpha=.85, zorder=2)
                a_.scatter(x, g.gamma, s=8, marker=mk, c=[colour[x_] for x_ in g.group], edgecolors='white', linewidths=.35,
                           zorder=3, clip_on=False)
                r0, r1 = span[side]
                if log:
                    a_.set_xscale('log')
                a_.set_xlim(*((10 ** r0, 10 ** r1) if log else (r0, r1)))
                a_.xaxis.set_minor_locator(NullLocator())
                if col == 'N':
                    locs, unit, suffix = N_TICKS[side]
                    a_.xaxis.set_major_locator(FixedLocator(locs))
                    a_.xaxis.set_major_formatter(FuncFormatter(lambda v, _, u=unit, s_=suffix: f'{v / u:g}{s_}'))
                elif log:
                    a_.xaxis.set_major_locator(mpl.ticker.LogLocator(numticks=3))
                else:
                    a_.xaxis.set_major_locator(MaxNLocator(3))
            ax.tick_params(axis='x', labelbottom=i == 2)
            at.tick_params(axis='x', labeltop=i == 0, pad=1.0)
            at.spines['top'].set_visible(True)
            ax.tick_params(axis='y', labelleft=j == 0)
            ax.yaxis.set_major_locator(MaxNLocator(3, steps=[1, 2, 2.5, 5, 10]))
            rp, rt, rw = (rho.loc[(k, key, s_)] for s_ in ('papers', 'patents', 'pooled within side'))
            ax.text(.03, .97, f'ρ  ● {signed2(rp.spearman_rho)}{stars(rp.spearman_p)}   ■ {signed2(rt.spearman_rho)}{stars(rt.spearman_p)}\n'
                              f'    both {signed2(rw.spearman_rho)}{stars(rw.spearman_p)}', transform=ax.transAxes, va='top', ha='left',
                    fontsize=5.1, color=INK, linespacing=1.05)
            if j == 0:
                ax.set_ylabel(f'{KIND_STYLE[k][2]}\nγ', color=colr, fontsize=7, linespacing=1.0)
        fig.text((L + j * (pw + GX) + pw / 2) / W, (H_ - 1.2) / H_, title, ha='center', va='top', fontsize=6.3, fontweight='bold',
                 linespacing=1.05)
    fig.text((L + (W - L - R) / 2) / W, 1.0 / H_, 'Bottom axes: ● papers, the ten fields (solid lines)        '
             'Top axes: ■ patents, the eight CPC Sections (dashed lines)        colours: those of Figure S12D,E', ha='center',
             va='bottom', fontsize=6)


def draw_shape_correlates_subgroups(fig, W=180.0, H_=102.0):
    """The figure above one level below: gamma of the F, E and G paths (rows) of every OpenAlex subfield (bottom axes, circles,
    solid lines) and CPC subclass (top axes, squares, dashed lines) with a fitted path of the type, against the six traits
    (columns); each point small and faint in the colour of its field or Section (Figure S12 d, e); each side's least-squares
    line (on log10 of the trait where its axis is logarithmic); Spearman's rho across the subfields, across the subclasses
    and with both ranked within side."""
    L, R, TOP, BOT, GX, GY = 12.0, 1.0, 15.0, 9.5, 4.2, 2.6
    nc = len(TRAITS)
    pw, ph = (W - L - R - GX * (nc - 1)) / nc, (H_ - TOP - BOT - 2 * GY) / 3
    rho = SUBGROUP_CORRELATIONS[SUBGROUP_CORRELATIONS.measure.eq('log2_gamma')].set_index(['type', 'correlate', 'scope'])
    d3 = SUBGROUP_TRAITS[SUBGROUP_TRAITS.type.isin(['F', 'E', 'G'])]
    for j, (col, key, title, log) in enumerate(TRAITS):
        span = {s: trait_span(d3[d3.side.eq(s)].drop_duplicates('group')[col].dropna(), log, pad=.06) for s in ('paper', 'patent')}
        for i, k in enumerate(['F', 'E', 'G']):
            d, colr = d3[d3.type.eq(k)], KIND_STYLE[k][0]               # colr: the type's colour, for its label
            lo, hi = float(d.gamma.min()), float(d.gamma.max())
            pad = .08 * (hi - lo)
            ax = fig.add_axes([(L + j * (pw + GX)) / W, (BOT + (2 - i) * (ph + GY)) / H_, pw / W, ph / H_])
            at = ax.twiny()                               # the patents' axis, on top
            ax.set_ylim(lo - pad, hi + 3.4 * pad)
            if lo < 1 < hi:
                ax.axhline(1, color=GRAY, lw=.6, ls=':', zorder=1)
            for side, a_, mk, ls, colour in (('paper', ax, 'o', '-', FIELD_COLOR), ('patent', at, 's', (0, (3.4, 1.7)), SECTION_COLOR)):
                g = d[d.side.eq(side)].dropna(subset=[col])
                x = g[col].to_numpy(float)
                xv = np.log10(x) if log else x
                b, c0 = np.polyfit(xv, g.gamma.to_numpy(float), 1)
                xx = np.linspace(xv.min(), xv.max(), 40)
                a_.scatter(x, g.gamma, s=2.0, marker=mk, c=[colour[p] for p in g.parent], linewidths=0, alpha=.5, zorder=3)
                a_.plot(10 ** xx if log else xx, c0 + b * xx, color=INK, lw=.75, ls=ls, alpha=.9, zorder=4)
                r0, r1 = span[side]
                if log:
                    a_.set_xscale('log')
                a_.set_xlim(*((10 ** r0, 10 ** r1) if log else (r0, r1)))
                a_.xaxis.set_minor_locator(NullLocator())
                if log:
                    a_.xaxis.set_major_locator(mpl.ticker.LogLocator(numticks=3))
                else:
                    a_.xaxis.set_major_locator(MaxNLocator(3))
            ax.tick_params(axis='x', labelbottom=i == 2)
            at.tick_params(axis='x', labeltop=i == 0, pad=1.0)
            at.spines['top'].set_visible(True)
            ax.tick_params(axis='y', labelleft=j == 0)
            ax.yaxis.set_major_locator(MaxNLocator(3, steps=[1, 2, 2.5, 5, 10]))
            rp, rt, rw = (rho.loc[(k, key, s_)] for s_ in ('papers', 'patents', 'pooled within side'))
            ax.text(.03, .97, f'ρ  ● {signed2(rp.spearman_rho)}{stars(rp.spearman_p)}   ■ {signed2(rt.spearman_rho)}{stars(rt.spearman_p)}\n'
                              f'    both {signed2(rw.spearman_rho)}{stars(rw.spearman_p)}', transform=ax.transAxes, va='top', ha='left',
                    fontsize=5.1, color=INK, linespacing=1.05)
            if j == 0:
                ax.set_ylabel(f'{KIND_STYLE[k][2]}\nγ', color=colr, fontsize=7, linespacing=1.0)
        fig.text((L + j * (pw + GX) + pw / 2) / W, (H_ - 1.2) / H_, title, ha='center', va='top', fontsize=6.3, fontweight='bold',
                 linespacing=1.05)
    fig.text((L + (W - L - R) / 2) / W, 1.0 / H_, 'Bottom axes: ● papers, the OpenAlex subfields (solid lines)        '
             'Top axes: ■ patents, the CPC subclasses (dashed lines)        colours: the field or Section, as in Figure S12D,E',
             ha='center', va='bottom', fontsize=6)


def draw_cohort_shares(c):
    """The F / E / G shares of the five-year citations by cohort: papers left, patents right. The grey band marks the cohorts of
    1996-2000 in both panels; it refers to the patents, whose five-year windows begin to take in published applications."""
    W, Hc = size_mm(c)
    L, R, Bm, Tm, GAP = 13.5, 4.5, 9.5, 8.6, 9.5
    pw, ph = (W - L - R - GAP) / 2, Hc - Bm - Tm
    y_hi = 5 * np.ceil((max(float(d.max().max()) for d in COHORT_SHARES.values()) + 3) / 5)
    for i, (side, name) in enumerate((('paper', 'Science (papers)'), ('patent', 'Technology (patents)'))):
        d = COHORT_SHARES[side]
        ax = ax_at(c, L + i * (pw + GAP), Bm, pw, ph)
        ax.axvspan(AIPA_BAND[0] - .5, AIPA_BAND[1] + .5, color='#efefef', lw=0, zorder=0)
        for k, (lab, col) in CITATION_TYPE.items():
            ax.plot(d.index, d[k], color=col, lw=LW['data'], zorder=3)
        ax.set(xlim=(FIRST_COHORT - 1, LAST_COHORT + 1), ylim=(0, y_hi))
        ax.xaxis.set_major_locator(FixedLocator(range(1980, LAST_COHORT + 1, 10)))
        ax.xaxis.set_minor_locator(FixedLocator(range(1985, LAST_COHORT + 1, 10)))
        ax.tick_params(axis='x', which='minor', length=1.2, width=.4)
        ax.yaxis.set_major_locator(FixedLocator(np.arange(0, y_hi + 1, 20)))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.0f}%'))
        ax.text(0, 1.04, name, transform=ax.transAxes, fontsize=TYPE['label'], fontweight='bold', ha='left', va='bottom')
        gap_ = mm_to_data(ax, dy_mm=2.3)            # the type names at the lines' ends, at least 2.3 mm apart
        items = sorted((float(d[k].iloc[-1]), k) for k in CITATION_TYPE)
        ys = [y for y, _ in items]
        for j in range(1, len(ys)):
            ys[j] = max(ys[j], ys[j - 1] + gap_)
        ys = [y + np.mean([v for v, _ in items]) - np.mean(ys) for y in ys]
        for j in range(len(ys) - 2, -1, -1):
            ys[j] = min(ys[j], ys[j + 1] - gap_)
        for (y, k), yl in zip(items, ys):
            ax.annotate(k, xy=(LAST_COHORT, y), xytext=(LAST_COHORT + 1.0, yl), fontsize=TYPE['small'], va='center', ha='left', annotation_clip=False,
                        arrowprops=dict(arrowstyle='-', lw=.35, color=GRAY, shrinkA=0, shrinkB=0) if abs(yl - y) > .3 * gap_ else None)
        ax.tick_params(labelleft=i == 0)
        ax.set_xlabel('Publication cohort' if side == 'paper' else 'Filing cohort')
        if side == 'patent':
            ax.text(AIPA_BAND[1] + 1.0, y_hi * .985, 'applications\nenter', fontsize=TYPE['small'], color=GRAY, ha='left', va='top', linespacing=1.0)
    mm = mm_canvas(c)
    mm.text(1.2, Bm + ph / 2, f'Share of the citations received\nwithin {WINDOW} years', rotation=90, fontsize=TYPE['label'], ha='left', va='center',
            linespacing=1.1)
    c.legend([Line2D([], [], color=col, lw=LW['data']) for _, col in CITATION_TYPE.values()], [lab for lab, _ in CITATION_TYPE.values()],
             loc='upper right', bbox_to_anchor=(1 - R / W, 1 - .3 / Hc), bbox_transform=c.transSubfigure, ncol=3, frameon=False,
             fontsize=TYPE['small'], handlelength=1.4, columnspacing=.7, handletextpad=.35, borderaxespad=0)


# the curves of panels A and B: the model's key in the drawing code (`_set_delay` maps the tables' names to it), its
# legend, line style and line width
MODELS = [('observed (pooled, main)', 'Observed (Figure S12B)', '-', 2.6),
          ('permutation null (type unrelated to timing within each document)', 'Permutation null', '--', 1.8),
          ('pool only (type set by the citer pool at arrival)', 'Pool only', ':', 2.2)]


def model_label(model):
    """The short name of a model, as panel d prints it."""
    if model.startswith('observed'):
        return 'Observed'
    if model.startswith('permutation'):
        return 'Permutation null'
    if model.startswith('pool only'):
        return 'Pool only'
    return 'Opportunity, ≥ ' + model.split('>= ')[1].split(' ')[0] + ' earlier citers'


def draw_foundation_delay(fig):
    """A, B: the observed curves and the two models; C: the Foundation share at a fixed number of earlier citers, for four of the nine bins of the table (1, 5-9, 20-49 and 100-199 earlier citers); D: the Extension lead."""
    (a, b), (c, d) = fig.subplots(2, 2, gridspec_kw={'wspace': .28, 'hspace': .38})
    for ax, side in ((a, 'paper'), (b, 'patent')):
        ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=.8)
        for model, lab, ls, lw in MODELS:
            for k in ('F', 'E'):
                d_ = MODEL_PATHS[(MODEL_PATHS.side == side) & (MODEL_PATHS.model == model) & (MODEL_PATHS.type == k)
                                 & (MODEL_PATHS.group == 'all')].sort_values('t')
                ax.plot(d_.t, d_.s, ls=ls, color=CITATION_TYPE[k][1], lw=lw, alpha=1 if ls == '-' else .8, label=f'{CITATION_TYPE[k][0]}: {lab}')
        ax.set(xlim=(0, YEARS), ylim=(0, 1.02), xticks=range(0, YEARS + 1, 5), xlabel=f"years since {'publication' if side == 'paper' else 'application'}",
               ylabel='share of the 20-year citations\nof the type that have arrived')
        ax.yaxis.set_major_formatter(PERCENT); ax.legend(frameon=False, fontsize=SIZE['legend'] - 3, loc='lower right')
    pools = ['1', '5-9', '20-49', '100-199']
    for side, ls in (('paper', '-'), ('patent', '--')):
        for pool_, colr in zip(pools, plt.cm.viridis(np.linspace(.08, .85, len(pools)))):
            d_ = POOL_SHARES[(POOL_SHARES.side == side) & (POOL_SHARES.type == 'F') & (POOL_SHARES.pool == pool_)].sort_values('t')
            c.plot(d_.t, 100 * d_.share, ls=ls, color=colr, lw=2,
                   label=f"{'Papers' if side == 'paper' else 'Patents'}, {pool_} earlier citer{'' if pool_ == '1' else 's'}")
    c.set(xlim=(0, YEARS), xticks=range(0, YEARS + 1, 5), xlabel="the document's age when the citer arrives",
          ylabel='Foundation share of\nthe arriving citers (%)',
          ylim=(0, 122), yticks=range(0, 101, 20))
    c.legend(frameon=False, fontsize=SIZE['legend'] - 3, ncol=2, loc='upper left')
    sm = LEADS.copy(); sm['label'] = sm.model.map(model_label)
    labs = list(dict.fromkeys(sm.label))
    xs = np.arange(len(labs))
    for j, (side, colr) in enumerate((('paper', PAPER), ('patent', PATENT))):
        v_ = sm[sm.side == side].set_index('label').reindex(labs).gap_E_minus_F
        d.bar(xs + (j - .5) * .38, v_, .38, color=colr, label='Papers' if side == 'paper' else 'Patents')
    d.axhline(0, color=INK, lw=.8)
    d.set_xticks(xs, labs, rotation=35, ha='right', fontsize=SIZE['legend'] - 2)
    d.set(ylabel='D(Extension) − D(Foundation)'); d.legend(frameon=False, fontsize=SIZE['legend'] - 2)
    for ax, title in ((a, 'A  Papers'), (b, 'B  Patents'), (c, 'C  At a fixed citer pool'), (d, 'D  The Extension lead, by model')):
        ax.set_title(title, loc='left', fontsize=SIZE['legend'] + 2, fontweight='bold'); ax.grid(axis='y', color=GRID); quiet_axes(ax)


TEN_YEARS = 10
TEN_YEAR_COLUMNS = [f's{t}' for t in range(TEN_YEARS + 1)]


def draw_ten_years(fig):
    """The Foundation and Extension curves over ten years, in the lines of Figure S12B: Extension dashed, papers heavy, patents light."""
    ax = fig.add_subplot(111)
    ax.plot([0, TEN_YEARS], [0, 1], ':', color=GRAY, lw=1)
    for side in ('paper', 'patent'):
        for k in ('F', 'E'):
            r = TEN_YEAR_PATHS[(TEN_YEAR_PATHS.side == side) & (TEN_YEAR_PATHS.type == k)].iloc[0]
            lw = LINE_WEIGHT[side]                                          # Figure S12B's lines: Extension dashed, papers heavy, patents light
            ax.plot(range(TEN_YEARS + 1), r[TEN_YEAR_COLUMNS].to_numpy(float), ls=type_linestyle(k, lw), color=CITATION_TYPE[k][1], lw=lw, dash_capstyle='butt',
                    path_effects=casing(lw) if (side, k) == ('patent', 'F') else None)
    ax.set(xlim=(0, TEN_YEARS), ylim=(0, 1.02), xlabel='years since publication (papers) / application (patents)',
           ylabel='share of the 10-year citers of the type')
    ax.yaxis.set_major_formatter(PERCENT); ax.grid(color=GRID, lw=.6); quiet_axes(ax)
    ax.legend(handles=[Line2D([], [], color=CITATION_TYPE[k][1], lw=2.4, ls=type_linestyle(k, 2.4), dash_capstyle='butt', label=CITATION_TYPE[k][0])
                       for k in ('F', 'E')]
              + [Line2D([], [], color=INK, lw=LINE_WEIGHT[s], label=lab) for s, lab in (('paper', 'papers'), ('patent', 'patents'))],
              loc='lower right', frameon=False, handlelength=2.6)
    fig.tight_layout()


MINIMUMS = (1, 3, 5, 10, 20)             # the minimums of citations of the figure on the citation minimum


def draw_citation_minimum(fig):
    """D of the mean of the documents' own curves against the minimum of citations; horizontal lines: the pooled curves. The lines are those of Figure S12B: Extension dashed, papers heavy, patents light."""
    ax = fig.add_subplot(111)
    M = BY_MINIMUM[BY_MINIMUM.type.isin(['F', 'E'])]
    doc, pooled = M[M.weighting == 'document mean'], M[M.weighting == 'pooled']
    for (side, k), d in doc.groupby(['side', 'type']):                # Figure S12B's lines: Extension dashed, papers heavy, patents light
        d = d.sort_values('min_total')
        lw = LINE_WEIGHT[side]
        ax.plot(d.min_total, d.D, ls=type_linestyle(k, lw), marker='o', color=CITATION_TYPE[k][1], lw=lw, ms=3.5 + 1.5 * lw, dash_capstyle='butt',
                label=f"{'Papers' if side == 'paper' else 'Patents'}, {CITATION_TYPE[k][0]}: mean of the documents' paths")
        p_ = pooled[(pooled.side == side) & (pooled.type == k)].D.iloc[0]
        ax.axhline(p_, color=CITATION_TYPE[k][1], lw=.55 * lw, ls=type_linestyle(k, .55 * lw), alpha=.55, dash_capstyle='butt')
        ax.text(21.5, p_ + .003, f"pooled ({'papers' if side == 'paper' else 'patents'})", fontsize=SIZE['legend'] - 3, color=CITATION_TYPE[k][1], va='bottom')
    ax.axhline(0, color=GRAY, lw=.8)
    lo, hi = M.D.min(), M.D.max()                                     # the pooled paths too: the lowest value is one of them
    ax.set(xscale='log', xlabel='minimum citers of the type by year 20', ylabel='D (> 0 early, < 0 late)', xlim=(.85, 40),
           ylim=(lo - .06 * (hi - lo), hi + .06 * (hi - lo)))
    ax.set_xticks(list(MINIMUMS), [str(v) for v in MINIMUMS])
    ax.grid(axis='y', color=GRID); quiet_axes(ax)
    ax.legend(frameon=False, fontsize=SIZE['legend'] - 3, loc='center right', bbox_to_anchor=(.8, .5), handlelength=3.4)
    fig.tight_layout()


CLOCK_STYLE = [('filing', 'Filing clock, grant + application (main)', PATENT, '-'), ('grant', 'Grant clock, grant + application', INK, '--'),
               ('public', 'Public clock, grant + application', GRAY, '-.'), ('grant_only', 'Grant clock, grant citations only', LIGHT, ':')]


def draw_clocks(fig):
    """The patents' Foundation (left) and Extension (right) curves on the four versions of the citation record."""
    axes = fig.subplots(1, 2, gridspec_kw={'wspace': .22})
    t = np.arange(YEARS + 1)
    for ax, k in zip(axes, ('F', 'E')):
        ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=1)
        for v, lab, colr, ls in CLOCK_STYLE:
            r = CLOCKS[(CLOCKS.version == v) & (CLOCKS.type == k)].iloc[0]
            ax.plot(t, r[YEAR_COLUMNS].to_numpy(float), ls=ls, color=colr, lw=2.2, label=f'{lab}: D {r.D:+.3f} (n {int(r.n):,})')
        ax.set(xlim=(0, YEARS), ylim=(0, 1.02), xlabel="years since the clock's anchor", ylabel=f'share of the 20-year {CITATION_TYPE[k][0]} citers')
        ax.set_xticks(range(0, YEARS + 1, 5)); ax.yaxis.set_major_formatter(PERCENT); ax.grid(color=GRID, lw=.6); quiet_axes(ax)
        ax.set_title(f'Patents: {CITATION_TYPE[k][0]} citers', loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', color=CITATION_TYPE[k][1])
        ax.legend(frameon=False, fontsize=SIZE['legend'] - 2, loc='upper left' if k == 'F' else 'lower right')   # clear of the curves


TYPES = ('F', 'E', 'G')                    # the rows of the figure of the subfields and subclasses
FIELD_NAME = {}  # a field named otherwise in the figure than in the data (none)
MANY_GROUPS = 400                          # a panel with more groups than this draws its points smaller and fainter


def draw_size_curvature_subgroups(c, curv, rho_table, heads):
    """The curvature exponent of every group of `curv` (subfields or topics of papers, CPC subclasses or main groups of patents)
    with a fitted path of the type (rows) against its number of documents, each point in the colour of its field or Section;
    the least-squares line on log10 N and Spearman's rho within the side (`rho_table`); `heads`: the two columns' titles."""
    W, Hc = size_mm(c)
    L, R, Bm, Tm, GX, GY = 15.5, 2.0, 30.5, 7.5, 8.0, 3.2
    pw, ph = (W - L - R - GX) / 2, (Hc - Bm - Tm - 2 * GY) / 3
    rho = rho_table.set_index(['type', 'sample'])
    colours = {'paper': FIELD_COLOR, 'patent': SECTION_COLOR}
    y_lim = {}
    for k in TYPES:                                    # one vertical scale per row, shared by the two sides
        g = curv[curv.type.eq(k)].gamma
        pad = .06 * float(g.max() - g.min())
        y_lim[k] = (min(float(g.min()) - pad, .95), float(g.max()) + 2.2 * pad)
    for j, side in enumerate(('paper', 'patent')):
        ds = curv[curv.side.eq(side)]
        x_lo, x_hi = float(ds.N.min()) / 1.5, float(ds.N.max()) * 1.5
        for i, k in enumerate(TYPES):
            d = ds[ds.type.eq(k)]
            ax = ax_at(c, L + j * (pw + GX), Bm + (len(TYPES) - 1 - i) * (ph + GY), pw, ph)
            ax.set_xscale('log')
            ax.axhline(1, color=GRAY, lw=LW['ref'], ls=':', zorder=1)
            many = len(d) > MANY_GROUPS                       # smaller, fainter points where the groups are many
            ax.scatter(d.N, d.gamma, s=3.5 if many else 9, c=[colours[side][p] for p in d.parent], marker='o' if side == 'paper' else '^',
                       linewidths=0 if many else .3, edgecolors='white', alpha=.6 if many else .9, zorder=3)
            lx = np.log10(d.N.to_numpy(float))
            b, a = np.polyfit(lx, d.gamma.to_numpy(float), 1)
            xs = np.array([lx.min(), lx.max()])
            ax.plot(10 ** xs, a + b * xs, color=INK, lw=LW['thin'], zorder=4)
            r_ = rho.loc[(k, f'{side}s')]
            ax.text(.98, .96, f'ρ = {r_.rho:.2f}'.replace('-', '−') + f'{stars(r_.p)}   n = {int(r_.groups)}', transform=ax.transAxes,
                    ha='right', va='top', fontsize=TYPE['small'])
            ax.set(xlim=(x_lo, x_hi), ylim=y_lim[k])
            ax.yaxis.set_major_locator(MaxNLocator(4))
            ax.tick_params(labelbottom=i == len(TYPES) - 1)
            if j == 0:
                ax.set_ylabel(f'{CITATION_TYPE[k][0]}, γ', color=CITATION_TYPE[k][1])
            if i == 0:
                ax.text(0, 1.05, heads[side], transform=ax.transAxes, fontsize=TYPE['label'], fontweight='bold', ha='left', va='bottom')
            if i == len(TYPES) - 1:
                ax.set_xlabel('Documents in the group, N (log scale)')
        # the key: the side's fields or Sections in their colours, under its column
        names = [(FIELD_NAME.get(f, f), FIELD_COLOR[f]) for f in FIELDS] if side == 'paper' else \
                [(section_short(s), SECTION_COLOR[s]) for s in [s for s in CPC_SECTIONS if s != 'Y']]
        ncol = 3 if side == 'paper' else 2
        handles = [Line2D([], [], ls='', marker='o' if side == 'paper' else '^', ms=3.4, mfc=col, mec='white', mew=.3) for _, col in names]
        x0 = (L + j * (pw + GX)) / W
        c.legend(handles, [n for n, _ in names], loc='upper left', bbox_to_anchor=(x0, (Bm - 12.5) / Hc), bbox_transform=c.transSubfigure,
                 ncol=ncol, frameon=False, fontsize=TYPE['small'], handlelength=.8, handletextpad=.3, columnspacing=.9,
                 labelspacing=.25, borderaxespad=0)


def _curves(paths, columns):
    """Tidy curves (one row per curve and year) as one row per curve with the yearly shares side by side."""
    keys = [c for c in paths.columns if c not in ('year', 'cumulative_share')]
    wide = paths.pivot(index=keys, columns='year', values='cumulative_share')
    wide.columns = columns
    return wide.reset_index()


def _set_paths(paths, groups):
    """The curves of Figure S12 by field and CPC section."""
    global PATHS
    wide = _curves(paths, YEAR_COLUMNS).merge(groups, on=['domain', 'citation_type', 'group'])
    wide = wide[wide.citation_type.isin(['foundation', 'extension', 'generalization'])]
    PATHS = wide.assign(type=wide.citation_type.map(CODE)).rename(columns={'domain': 'side', 'cited_documents': 'n'})


def _set_traits(traits, curvature, correlations):
    """One row per field or section and citation type: its curvature exponent and its traits; and their correlations."""
    global TRAITS_BY_GROUP, CORRELATIONS
    names = {'documents': 'N', 'mean_references': 'ref_mean', 'median_abstract_tokens': 'tok_median', 'citations_per_document': 'mean_degree',
             'citations_per_possible_pair': 'density', 'local_closure': 'closure'}
    d = curvature.drop(columns='documents').merge(traits, on=['domain', 'group']).rename(columns={'domain': 'side', **names})
    d['type'] = d.citation_type.map(CODE)
    order = {g: i for i, g in enumerate(list(FIELDS) + list(CPC_SECTIONS))}
    d['place'] = d.group.map(order)
    TRAITS_BY_GROUP = d.sort_values(['type', 'side', 'place'], kind='stable').drop(columns='place').reset_index(drop=True)
    key = {'documents': 'log10_N', 'mean_references': 'ref_mean', 'median_abstract_tokens': 'tok_median', 'citations_per_document': 'mean_degree',
           'citations_per_possible_pair': 'log10_density', 'local_closure': 'closure'}
    c = correlations.assign(type=correlations.citation_type.map(CODE), correlate=correlations.trait.map(key), measure='log2_gamma',
                            scope=correlations['sample'].replace({'both domains': 'pooled within side'}))
    CORRELATIONS = c.rename(columns={'rho': 'spearman_rho', 'p': 'spearman_p'})


def _set_delay(paths, leads, pool):
    """The tables of the figure on the Foundation delay."""
    global MODEL_PATHS, LEADS, POOL_SHARES
    model = {'observed': MODELS[0][0], 'permutation null': MODELS[1][0], 'pool only': MODELS[2][0]}
    for k in (1, 5, 10, 20):
        model[f'opportunity, ≥ {k} earlier citers'] = f'opportunity: citers arriving once the document has >= {k} citers'
    MODEL_PATHS = paths.assign(side=paths.domain, model=paths.model.map(model), type=paths.citation_type.map(CODE), group='all',
                               t=paths.year, s=paths.cumulative_share)
    LEADS = leads.assign(side=leads.domain, model=leads.model.map(model), gap_E_minus_F=leads.extension_lead)
    POOL_SHARES = pool.assign(side=pool.domain, pool=pool.earlier_citers, t=pool.year, type='F', share=pool.foundation_share)


def _set_ten_years(paths):
    """The ten-year curves, one row per curve."""
    global TEN_YEAR_PATHS
    wide = _curves(paths, TEN_YEAR_COLUMNS)
    TEN_YEAR_PATHS = wide.assign(side=wide.domain, type=wide.citation_type.map(CODE))


def _set_minimum(table):
    """How early the curves arrive, by weighting and by minimum of citations."""
    global BY_MINIMUM
    BY_MINIMUM = table.assign(side=table.domain, type=table.citation_type.map(CODE), min_total=table.minimum_citations, D=table.early_arrival,
                              weighting=table.weighting.replace({'mean of documents': 'document mean'}))


def _set_clocks(paths):
    """The patents' curves on each clock, one row per curve, with D."""
    global CLOCKS
    version = {'filing': 'filing', 'grant': 'grant', 'public': 'public', 'grant, grant citations only': 'grant_only'}
    wide = _curves(paths, YEAR_COLUMNS)
    wide['D'] = [above_diagonal(row) for row in wide[YEAR_COLUMNS].to_numpy(float)]
    CLOCKS = wide.assign(version=wide.clock.map(version), type=wide.citation_type.map(CODE))


def _set_subgroup_traits(traits, curvature, correlations):
    """One row per OpenAlex subfield or CPC subclass and citation type, in the order of `curvature`: its curvature exponent
    and its traits (`group` is the parent and the subgroup, as the drawing code keys them); and their correlations."""
    global SUBGROUP_TRAITS, SUBGROUP_CORRELATIONS
    names = {'documents': 'N', 'mean_references': 'ref_mean', 'median_abstract_tokens': 'tok_median', 'citations_per_document': 'mean_degree',
             'citations_per_possible_pair': 'density', 'local_closure': 'closure'}
    d = curvature.drop(columns='documents').merge(traits, on=['domain', 'parent', 'group'], how='left').rename(columns={'domain': 'side', **names})
    SUBGROUP_TRAITS = d.assign(type=d.citation_type.map(CODE), group=d.parent + ' | ' + d.group)
    key = {'documents': 'log10_N', 'mean_references': 'ref_mean', 'median_abstract_tokens': 'tok_median', 'citations_per_document': 'mean_degree',
           'citations_per_possible_pair': 'log10_density', 'local_closure': 'closure'}
    c = correlations.assign(type=correlations.citation_type.map(CODE), correlate=correlations.trait.map(key), measure='log2_gamma',
                            scope=correlations['sample'].replace({'both domains': 'pooled within side'}))
    SUBGROUP_CORRELATIONS = c.rename(columns={'rho': 'spearman_rho', 'p': 'spearman_p'})


def _set_cohort_shares(shares):
    """The shares by cohort as the drawing code reads them: one table per domain, the cohorts as rows, F, E and G in percent."""
    global COHORT_SHARES
    COHORT_SHARES = {domain: 100 * t.pivot(index='cohort', columns='citation_type', values='share').rename(columns=CODE)[['F', 'E', 'G']]
                     for domain, t in shares.groupby('domain')}


def _layout(groups, correlation):
    """A table of groups below the fields and sections and its correlations, in the layout of the drawing code."""
    curv = groups.assign(type=groups.citation_type.map(CODE)).rename(columns={'domain': 'side', 'documents': 'N', 'group': 'sub'})
    return curv, correlation.assign(type=correlation.citation_type.map(CODE))


def _subgroup_figure(groups, correlation, heads):
    """The groups of each domain against their size (A papers, B patents), at the printed size (180 x 160 mm)."""
    print_style(dpi=110)
    fig = canvas(FULL_WIDTH, 160)
    c = cell(fig, 0, 0, FULL_WIDTH, 160)
    draw_size_curvature_subgroups(c, *_layout(groups, correlation), heads)
    letter(c, 'A', 0.0, 0.0)
    letter(c, 'B', 15.5 + (FULL_WIDTH - 15.5 - 2.0 - 8.0) / 2 + 8.0 - 4.0, 0.0)
    return fig


def _large(draw, size):
    """A figure of `size` inches in the style of the large panels."""
    si_style()
    fig = plt.figure(figsize=size)
    draw(fig)
    return fig


def labelled_paths(paths, groups):
    """The Foundation and Extension curves of every field and CPC section, named and ordered by how early they arrive."""
    _set_paths(paths, groups)
    return _large(draw_labelled_paths, (18, 16))


def generalization_paths(paths, groups):
    """The Generalization curves of every field and CPC section."""
    _set_paths(paths, groups)
    return _large(draw_generalization_paths, (12.8, 14))


def shape_correlates(traits, curvature, correlations):
    """The curvature exponent of the Foundation, Extension and Generalization curves (rows) against six traits of the
    field or CPC section (columns), at the printed size."""
    _set_traits(traits, curvature, correlations)
    si_style()
    mpl.rcParams.update(PRINT_RC)
    fig = plt.figure(figsize=(180 * MM, 102 * MM))
    draw_shape_correlates(fig)
    return fig


def shape_correlates_subgroups(traits, curvature, correlations):
    """`shape_correlates` one level below: the curvature exponent of every OpenAlex subfield (bottom axes, circles) and CPC
    subclass (top axes, squares) with at least 1,000 documents cited by the type within twenty years, against six traits, at
    the printed size (180 x 102 mm)."""
    _set_subgroup_traits(traits, curvature, correlations)
    si_style()
    mpl.rcParams.update(PRINT_RC)
    fig = plt.figure(figsize=(180 * MM, 102 * MM))
    draw_shape_correlates_subgroups(fig)
    return fig


def cohort_shares(shares):
    """The shares of Foundation, Extension and Generalization among the citations received within five years, pooled over
    each publication cohort (papers, left) and filing cohort (patents, right), at the printed size (130 x 58 mm)."""
    _set_cohort_shares(shares)
    print_style()
    fig = canvas(130, 58)
    draw_cohort_shares(cell(fig, 0, 0, 130, 58))
    return fig


def foundation_delay(paths, leads, pool):
    """How much of the Foundation delay the definition makes: the observed curves against two models, the Foundation
    share at a fixed number of earlier citations, and the Extension lead under every model."""
    _set_delay(paths, leads, pool)
    return _large(draw_foundation_delay, (17, 13))


def ten_year_paths(paths):
    """Figure S12 b on a ten-year window."""
    _set_ten_years(paths)
    return _large(draw_ten_years, (8, 6))


def citation_minimum(table):
    """How early Foundation and Extension citations arrive when each document's own curve is averaged, by the minimum
    number of citations a document must have; the horizontal lines are the pooled curves of Figure S12."""
    _set_minimum(table)
    return _large(draw_citation_minimum, (8, 6))


def size_curvature_subgroups(subgroups, correlation):
    """The groups of Figure S12 C by domain: the curvature exponent of every OpenAlex subfield (A, papers) and CPC subclass
    (B, patents) against its number of documents, at the printed size (180 x 160 mm)."""
    return _subgroup_figure(subgroups, correlation, {'paper': 'Science: OpenAlex subfields', 'patent': 'Technology: CPC subclasses'})


def size_curvature_topics_groups(groups, correlation):
    """The same one level further down: every OpenAlex topic (A, papers) and CPC main group (B, patents)."""
    return _subgroup_figure(groups, correlation, {'paper': 'Science: OpenAlex topics', 'patent': 'Technology: CPC main groups'})


def patent_clocks(paths):
    """The patents' Foundation and Extension curves on the filing clock, the grant clock, the clock of first publication,
    and the grant clock with citations among granted patents only."""
    _set_clocks(paths)
    return _large(draw_clocks, (17, 6.8))
