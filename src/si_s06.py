"""Figures of SI section S6: the two documents of a patent-paper pair.

Every function at the end of this file takes tidy tables of data/si/s06_pairs (or of data/figure3) and returns a
matplotlib figure. Two looks are used. The forest plots and
the patent groups are stand-alone panels drawn large (`large_style`); the other figures are drawn at their printed size,
like the main figures (`style.print_style`).
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator

from . import figure3
from .figure3 import smooth_curve, stack_labels, star
from .stats import signed, stars
from .style import (CITATION_TYPE, CITING_PAPERS, DASH, FULL_WIDTH, GRAY, GRID, INK, LW, MS, PAPER, PATENT, TYPE, ax_at, canvas, cell,
                    mm_canvas, mm_to_data, open_axes, print_style, register_fonts, size_mm, text_width_mm)

N_DEC = 10                                    # deciles
ALPHA = 0.05                                  # the level of the tests marked in the figures
DOCUMENTS = ('paper', 'patent')
OUTCOMES = ['citations', 'foundation', 'extension', 'generalization']

# the large panels
SIZE = dict(label=18, legend=12, tick=12, note=12, inset=11)   # font sizes (points)
GRID_LIGHT = '#eeeeee'
OUTCOME_PANELS = [('citations', 'Citation'), ('foundation', 'Foundation'), ('extension', 'Extension'), ('generalization', 'Generalization')]
# the four lines of an outcome: (whose outcome, ordered by whose improbability), label, colour, marker
LINE_SERIES = [(('paper', 'paper'), 'Effect in paper · paper improbability', PAPER, 'o'), (('paper', 'patent'), 'Effect in paper · patent improbability', PAPER, 's'),
               (('patent', 'paper'), 'Effect in patent · paper improbability', PATENT, 'o'), (('patent', 'patent'), 'Effect in patent · patent improbability', PATENT, 's')]
# the groups of patents drawn: the group, its name in the figure, colour, marker
PATENT_GROUPS = [('PPP patents', 'PPP patents', PATENT, 'o'), ('non-PPP patents citing papers', 'Not PPP, cite a paper', CITING_PAPERS, 'D'),
                 ('other patents', 'Cite no paper', GRAY, 's')]
LAST_CITING_YEAR = 2025                       # the last year of the citing patents: a window of n years is complete for the patents filed through 2025 - n

# the tables the large panels read, in the layout of the drawing code; the functions at the end of the file fill them in
CHECK_ROWS = CHECK_SLOPES = SAMPLE_LABELS = SAMPLE_SLOPES = CLOCK_SLOPES = CLOCK_ORDER = CLOCK_LABELS = None
SHARE_GAPS = SAMPLE_NAMES = MEMBER_NAMES = GROUP_PROFILES = GROUP_SLOPES = None


def large_style():
    """Matplotlib settings of the large panels: Helvetica (Nimbus Sans TT), 18-point axis labels, 12-point ticks and
    legends, figures saved trimmed to their content."""
    register_fonts()
    mpl.rcdefaults()
    plt.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'], 'axes.labelsize': SIZE['label'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'legend.fontsize': SIZE['legend'], 'xtick.labelsize': SIZE['tick'], 'ytick.labelsize': SIZE['tick'],
                         'pdf.fonttype': 42, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'figure.facecolor': 'white'})


def group_slope(window, group):
    """The row of GROUP_SLOPES of one group of patents and one citation window."""
    return GROUP_SLOPES[(GROUP_SLOPES.window == window) & (GROUP_SLOPES.group == group)].iloc[0]


def quiet_axes(ax):
    """No top and right spines."""
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)


def forest(ax, rows, xlabel, series, zero=True, fmt='{:+.2f}', main=True, values=True):
    """rows: (label, {series key: (b, se)}) from the top; series: (key, name, colour, marker). Each estimate with its 95%
    interval; main: the first row is the main estimate (bold label, a dotted line at its value per series)."""
    y = -np.arange(len(rows))
    off = np.linspace(-.16, .16, len(series)) if len(series) > 1 else [0]
    for j, (key, name, colr, mk) in enumerate(series):
        b = np.array([r[1].get(key, (np.nan, np.nan))[0] for r in rows], float)
        se = np.array([r[1].get(key, (np.nan, np.nan))[1] for r in rows], float)
        ax.errorbar(b, y + off[j], xerr=1.96 * se, fmt=mk, color=colr, ms=7, capsize=2.5, lw=1.4, label=name)
        if main and np.isfinite(b[0]):
            ax.axvline(b[0], color=colr, lw=.9, ls=':', zorder=0)
        if values and j == 0:
            for yy, bb, ss in zip(y, b, se):
                if np.isfinite(bb):
                    ax.text(bb + 1.96 * ss, yy + off[j], '  ' + fmt.format(bb), fontsize=SIZE['note'] - 2, color=colr, va='center')
    if zero:
        ax.axvline(0, color=GRAY, lw=.8)
    ax.set_yticks(y, [r[0] for r in rows], fontsize=SIZE['tick'])
    if main and ax.get_yticklabels():
        ax.get_yticklabels()[0].set_fontweight('bold')
    ax.set_ylim(y[-1] - .7, .7)
    ax.set_xlabel(xlabel)
    ax.grid(axis='x', color=GRID_LIGHT, lw=.8); ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
    quiet_axes(ax)
    if len(series) > 1:
        ax.legend(frameon=False, fontsize=SIZE['legend'], loc='lower left', bbox_to_anchor=(0, 1.01), ncol=len(series),
                  borderaxespad=0, handletextpad=.3, columnspacing=1.2)


def draw_checks(fig):
    """Four forest panels, one per outcome: the changes of the four lines under every check."""
    axes = fig.subplots(1, 4, sharey=True, gridspec_kw={'wspace': .08})
    for k, (ax, (m, name)) in enumerate(zip(axes, OUTCOME_PANELS)):
        rows = [(v, {key: CHECK_SLOPES[(c, v, m, *key)][:2] for key, *_ in LINE_SERIES if (c, v, m, *key) in CHECK_SLOPES}) for c, v in CHECK_ROWS]
        forest(ax, rows, 'Change from decile 1 to 10\n(percentile, 0–1 scale)', [(key, lab, colr, mk) for key, lab, colr, mk in LINE_SERIES], values=False)
        ax.set_title(name, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', pad=8)
        if k:
            ax.tick_params(labelleft=False); ax.get_legend().remove()
    axes[0].legend(frameon=False, fontsize=SIZE['legend'], loc='lower left', bbox_to_anchor=(0, 1.06), ncol=4, borderaxespad=0)


def draw_clocks(fig):
    """Four forest panels: the changes of the patent's lines along each improbability on every clock."""
    axes = fig.subplots(1, 4, sharey=True, gridspec_kw={'wspace': .08})
    for k, (ax, (m, name)) in enumerate(zip(axes, OUTCOME_PANELS)):
        d = CLOCK_SLOPES[CLOCK_SLOPES.measure == m].set_index(['clock', 'along'])
        rows = [(CLOCK_LABELS[c], {a: (d.loc[(c, a), 'slope_1to10'], d.loc[(c, a), 'slope_se']) for a in DOCUMENTS if (c, a) in d.index})
                for c in CLOCK_ORDER if (c, 'paper') in d.index]
        forest(ax, rows, 'Change from decile 1 to 10\n(percentile, 0–1 scale)', [('paper', 'Paper improbability', PATENT, 'o'), ('patent', 'Patent improbability', PATENT, 's')],
               values=False)
        ax.set_title(f'Effect in patent: {name}', loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', pad=8, color=PATENT)
        if k:
            ax.tick_params(labelleft=False); ax.get_legend().remove()
    axes[0].legend(frameon=False, fontsize=SIZE['legend'], loc='lower left', bbox_to_anchor=(0, 1.06), ncol=2, borderaxespad=0)


def draw_samples(fig):
    """Four forest panels, one per outcome: the changes of the four lines from decile 1 to 10 on each sample."""
    axes = fig.subplots(1, 4, sharey=True, gridspec_kw={'wspace': .08})
    for k, (ax, (m, name)) in enumerate(zip(axes, OUTCOME_PANELS)):
        rows = [(lab, {key: SAMPLE_SLOPES[(s, m, *key)] for key, *_ in LINE_SERIES if (s, m, *key) in SAMPLE_SLOPES})
                for s, lab in SAMPLE_LABELS.items()]
        forest(ax, rows, 'Change from decile 1 to 10\n(percentile, 0–1 scale)', LINE_SERIES, values=False)
        ax.set_title(name, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', pad=8)
        if k:
            ax.tick_params(labelleft=False); ax.get_legend().remove()
    axes[0].legend(frameon=False, fontsize=SIZE['legend'], loc='lower left', bbox_to_anchor=(0, 1.06), ncol=4, borderaxespad=0)


def draw_share_differences(fig):
    """Two forest panels (papers, patents): PPP minus non-PPP documents in the Foundation, Extension and Generalization shares, by sample, membership and clock."""
    axes = fig.subplots(1, 2, gridspec_kw={'wspace': .75, 'width_ratios': [1, 1.25]})
    for ax, side, colr in zip(axes, DOCUMENTS, (PAPER, PATENT)):
        g = SHARE_GAPS[SHARE_GAPS.side == side]
        g = g.assign(_o=g.role.map({'main': 0, 'every cited document': 1}).fillna(2)).sort_values('_o', kind='stable')
        keys = list(dict.fromkeys(zip(g['sample'], g.membership, g.patent_basis)))
        lab = lambda s, mb, b: f'{SAMPLE_NAMES[s]} · {MEMBER_NAMES[mb]}' + ('' if b == '-' else f' · {b}')
        rows = [(lab(*k), {c: tuple(g[(g['sample'] == k[0]) & (g.membership == k[1]) & (g.patent_basis == k[2]) & (g.component == c)]
                                   [['pp_difference', 'se_pp']].iloc[0]) for c in 'FEG'}) for k in keys]
        forest(ax, rows, 'PPP − non-PPP (percentage points)', [(c, CITATION_TYPE[c][0], CITATION_TYPE[c][1], mk) for c, mk in zip('FEG', 'osD')], values=False)
        ax.set_title('Papers' if side == 'paper' else 'Patents', loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', color=colr, pad=34)


def draw_patent_groups(ax, window):
    """The three groups' change in citation percentile from improbability decile 1, with 95% bands and their slopes in the legend."""
    ax.axhline(0, color=GRAY, lw=.9, zorder=0)
    for g_, name_, colr, mk in PATENT_GROUPS:
        d = GROUP_PROFILES[(GROUP_PROFILES.window == window) & (GROUP_PROFILES.group == g_)].sort_values('decile')
        r = group_slope(window, g_)
        ax.fill_between(d.decile, d.change - 1.96 * d.change_se, d.change + 1.96 * d.change_se, color=colr, alpha=.12, lw=0)
        ax.plot(d.decile, d.change, '-', marker=mk, ms=6, lw=2.2, color=colr,
                label=f"{name_} ({int(r.n):,}): {r.slope_per_sd:+.4f} per SD{' ' + star(r.slope_p)}")
    ax.set_xticks(range(1, 11)); ax.set_xlabel("Patent's own improbability decile", fontsize=SIZE['label'])
    ax.set_ylabel('Change in citation percentile\nfrom improbability decile 1', fontsize=SIZE['label'])
    ax.tick_params(labelsize=SIZE['tick']); ax.grid(axis='y', color=GRID_LIGHT, zorder=0); quiet_axes(ax)
    ax.legend(frameon=False, fontsize=SIZE['legend'] - 1, loc='upper left', handlelength=2.2)


# Figure 3 with separate panels: one panel per outcome, lettered A to D
EVAL_LINES = [('paper', 'paper', PAPER, '-'), ('patent', 'paper', PATENT, '-'),       # (whose outcome, ordered by whose improbability, colour, style)
              ('paper', 'patent', PAPER, DASH), ('patent', 'patent', PATENT, DASH)]
EVAL_TITLE = {'citations': 'Citations (C5)', 'foundation': 'Foundation (F5)', 'extension': 'Extension (E5)', 'generalization': 'Generalization (G5)'}
DECILES = np.arange(1, 11)
EVALUATION_LINES = LINEAR_CHANGES = TAIL_TESTS = EVAL_LIM = None


def eval_line(outcome, document, by):
    """A line of the separate panels: the adjusted mean rank at each decile minus that at decile 1."""
    line = EVALUATION_LINES[(outcome, document)][by]
    return line - line[0]


def eval_ci(outcome, document, by):
    """The linear change from decile 1 to decile 10 and the half-width of its 95% interval."""
    row = LINEAR_CHANGES.loc[(outcome, document, by)]
    return row.change_decile_1_to_10, 1.96 * row.se_change


def eval_handles():
    """The legend of the four panels."""
    return [Line2D([], [], color=PAPER, lw=1.6, label='Effect in paper'), Line2D([], [], color=PATENT, lw=1.6, label='Effect in patent'),
            Line2D([], [], color=INK, lw=LW['data'], marker='o', ms=MS['small'], label='Paper improbability'),
            Line2D([], [], color=INK, lw=LW['data'], ls=DASH, marker='o', ms=MS['small'], mfc='white', mew=.7, label='Patent improbability')]


def eval_brackets(ax, m):
    """Above the data, a bracket per line joining deciles 1-3 and 8-10, with the stars of its tail test."""
    lo, hi = ax.get_ylim(); span = hi - lo
    ax.set_ylim(lo, hi + .56 * span)
    for k, (out, along, colr, ls) in enumerate(EVAL_LINES):
        row = TAIL_TESTS.loc[(m, out, along)]
        y, h, tick = hi + (.05 + .125 * (3 - k)) * span, .032 * span, .016 * span
        for left, right in ((1, 3), (8, 10)):
            ax.plot([left, left, right, right], [y - tick, y, y, y - tick], color=colr, ls=ls, lw=.7, clip_on=False)
        ax.plot([2, 2, 9, 9], [y, y + h, y + h, y], color=colr, ls=ls, lw=.7)
        ax.plot([2, 9], [y, y], ls='none', marker='o', ms=1.8, color=colr, mfc=colr if along == 'paper' else 'white', mew=.5)
        sig = row.stars != 'n.s.'
        ax.text(5.5, y + h - .006 * span, row.stars, color=colr, ha='center', va='bottom', fontsize=TYPE['small'],
                fontweight='bold' if sig else 'normal', bbox=dict(facecolor='white', edgecolor='none', pad=.15))


def draw_evaluation(ax, m, first=True):
    """One panel: the four lines, the slopes with 95% intervals at the right, the brackets."""
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=0)
    for k, (out, along, colr, ls) in enumerate(EVAL_LINES):
        face = colr if along == 'paper' else 'white'
        ax.plot(DECILES, eval_line(m, out, along), color=colr, ls=ls, lw=LW['data'], marker='o', ms=MS['small'], mfc=face, mew=.7)
        b, e = eval_ci(m, out, along)
        ax.errorbar(10.95 + .24 * k, b, yerr=e, fmt='o', color=colr, ms=MS['small'], mfc=face, mew=.7, capsize=1.2,
                    elinewidth=LW['err'], capthick=LW['err'])
    ax.axvline(10.6, color='#d4d4d4', lw=LW['ref'], zorder=0)
    ax.set_xlim(.5, 11.95); ax.set_ylim(*EVAL_LIM)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    lo, hi = EVAL_LIM
    ticks = [v for v in ax.get_yticks() if lo <= v <= hi]
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:+.2f}'.replace('-', '−').replace('+0.00', '0')))
    eval_brackets(ax, m)
    ax.set_xticks([*range(1, 11), 11.31], ['1', '', '', '', '5', '', '', '', '', '10', 'pairs\n1→10'])
    ax.tick_params(axis='x', pad=1.5)
    open_axes(ax, grid='y')
    if not first:
        ax.tick_params(labelleft=False)


def draw_evaluation_row(c, letters='ABCD'):
    """The four panels in one row, one per outcome, lettered `letters` (none when empty)."""
    W, H = size_mm(c)
    L, gap, R, B, T = 13.0, 3.6, 1.5, 9.5, 11.0
    aw = (W - L - R - 3 * gap) / 4
    mm = mm_canvas(c)
    c.legend(handles=eval_handles(), loc='upper center', bbox_to_anchor=(.5, 1), ncol=4, borderaxespad=0, handlelength=2.6, columnspacing=2.2)
    axes = []
    for k, m in enumerate(OUTCOMES):
        x = L + k * (aw + gap)
        ax = ax_at(c, x, B, aw, H - B - T)
        draw_evaluation(ax, m, first=k == 0)
        if k == 0:
            ax.set_ylabel('Change in percentile (0–1 scale)\nfrom improbability decile 1')
        if letters:
            mm.text(x - (L - .2 if k == 0 else 2.2), H - T + 4.6, letters[k], fontsize=TYPE['letter'], fontweight='bold', va='center')
        mm.text(x + 1.5, H - T + 4.6, EVAL_TITLE[m], fontsize=TYPE['title'], fontweight='bold', va='center', ha='left')
        axes.append(ax)
    mm.text(L + (W - L - R) / 2, .6, 'Improbability decile', ha='center', va='bottom', fontsize=TYPE['label'])
    return axes


# PPP and other documents in each improbability decile
OUTCOME_COLOR = {'citations': INK, 'foundation': CITATION_TYPE['F'][1], 'extension': CITATION_TYPE['E'][1], 'generalization': CITATION_TYPE['G'][1]}
OUTCOME_HEADS = {'citations': 'Citations (C5)', 'foundation': 'Foundation (F5)', 'extension': 'Extension (E5)', 'generalization': 'Generalization (G5)'}
PPP_PROFILES = CROSSING = None


def ppp_strip(c, side, m, names=True, xlabel=True):
    """One measure: the mean percentile (points) of the PPP documents (top) and of the others (bottom) in every decile; the
    colour runs from the panel's lowest to its highest mean; outlined, the two cells of the crossing test."""
    W_, H_ = size_mm(c)
    L, B = 1.5, (7.5 if xlabel else 4.5)          # the strips have one width; the group names stand in the left gutter
    ax = ax_at(c, L, B, W_ - L - 1.0, H_ - B - 1.0)
    t = PPP_PROFILES[PPP_PROFILES.domain.eq(side) & PPP_PROFILES.outcome.eq(m)]
    M = 100 * np.vstack([t[t.group.eq('PPP')].sort_values('improbability_decile')['mean'].to_numpy(), t[~t.group.eq('PPP')].sort_values('improbability_decile')['mean'].to_numpy()])
    cmap = LinearSegmentedColormap.from_list('', ['#ffffff', OUTCOME_COLOR[m]])
    lo, hi = float(M.min()), float(M.max())
    ax.imshow(M, cmap=cmap, vmin=lo - .12 * (hi - lo), vmax=hi, aspect='auto', extent=[.5, N_DEC + .5, 1.5, -.5])
    for i in range(2):
        for k in range(N_DEC):
            dark = (M[i, k] - lo) / (hi - lo) > .55
            ax.text(k + 1, i, f'{M[i, k]:.0f}', ha='center', va='center', fontsize=TYPE['small'] - .5, color='white' if dark else INK)
    r = CROSSING[CROSSING.domain.eq(side) & CROSSING.outcome.eq(m)].iloc[0]
    for i, k in ((0, r.ppp_decile), (1, r.other_decile)):
        ax.add_patch(Rectangle((k - .5, i - .5), 1, 1, fill=False, ec=INK, lw=LW['bold'] * .6, zorder=5))
    ax.set_xticks(range(1, N_DEC + 1)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    ax.set_yticks([0, 1]); ax.set_yticklabels(['PPP', 'Other'] if names else ['', ''])
    ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    if xlabel:
        ax.set_xlabel('Improbability decile', labelpad=1.0)
    return ax


def ppp_deciles(fig):
    """The eight strips: papers above, patents below, one column per outcome, with the crossing test under each."""
    W, H = size_mm(fig)
    head, lab_w, note_h = 4.5, 14.0, 3.6
    row_h, col_w = (H - head) / 2, (W - lab_w) / len(OUTCOMES)
    mm = mm_canvas(fig)
    for j, m in enumerate(OUTCOMES):
        mm.text(lab_w + col_w * j + 1.5 + (col_w - 2.5) / 2, H - .3, OUTCOME_HEADS[m], ha='center', va='top', fontsize=TYPE['title'],
                fontweight='bold', color=OUTCOME_COLOR[m])
    for i, (side, who, colr) in enumerate((('paper', 'Papers', PAPER), ('patent', 'Patents', PATENT))):
        y_top = head + row_h * i
        mm.text(1.8, H - y_top - (row_h - note_h) / 2, who, rotation=90, ha='center', va='center', fontsize=TYPE['title'], fontweight='bold',
                color=colr)
        for j, m in enumerate(OUTCOMES):
            pc_ = cell(fig, lab_w + col_w * j, y_top, col_w, row_h - note_h)
            ppp_strip(pc_, side, m, names=j == 0, xlabel=True)
            r = CROSSING[CROSSING.domain.eq(side) & CROSSING.outcome.eq(m)].iloc[0]
            word = 'lowest' if r.ppp_on_average == 'higher' else 'highest'
            other = 'highest' if r.ppp_on_average == 'higher' else 'lowest'
            txt = (f"PPP {word} − other {other}: {100 * r.difference:+.1f}".replace('-', '−') + (stars(r.p) or ' n.s.'))
            mm.text(lab_w + col_w * j + 1.5, H - y_top - row_h + note_h - .4, txt, ha='left', va='top',
                    fontsize=TYPE['small'], color=INK if r.p < .05 else GRAY)


# cross scoring: every pair document read by the model of its own domain and by that of the other
GAP_CAP = 6                                   # years between a document and its cross checkpoint: 1, 2, ..., 6 or more
READINGS = COEFFICIENTS = COEFFICIENT = CROSS_OUTCOMES = KINDS = KIND_OUTCOMES = None


def draw_readings():
    """The two readings of every pair document: four panels for the papers (top) and for the patents (bottom)."""
    SCOL = {'paper': PAPER, 'patent': PATENT}
    SNAME = {'paper': 'Pair papers', 'patent': 'Pair patents'}
    ONAME = {'paper': 'technology', 'patent': 'science'}          # the other domain of each side
    fig = canvas(FULL_WIDTH, 112)
    fig.set_layout_engine('constrained')
    axs = fig.subplots(2, 4)
    for r_, s in enumerate(('paper', 'patent')):
        f, colr = READINGS[s], SCOL[s]
        m = f.cross_score.notna() & f.own_score.notna()
        ax = axs[r_, 0]                                             # the two readings
        bins = np.linspace(0, 4, 81)
        ax.hist(f.own_score[m], bins=bins, histtype='stepfilled', color=colr, alpha=.28, lw=0, density=True, label='own domain (O)')
        ax.hist(f.cross_score[m], bins=bins, histtype='step', color=colr, lw=LW['data'], density=True, label=f'{ONAME[s]} (X)')
        ax.set_xlabel('Log pseudo-perplexity (nats per token)')
        ax.set_ylabel(f'{SNAME[s]}\ndensity')
        ax.set_yticks([])
        ax.legend(loc='upper right', fontsize=TYPE['small'], frameon=False, handlelength=1.2)
        ax.set_title(f"mean gap G = {f.score_gap[m].mean():+.2f} (PPPL × {np.exp(f.score_gap[m].mean()):.2f})", fontsize=TYPE['small'], loc='left', color=GRAY, pad=2)
        ax = axs[r_, 1]                                             # where it sits among each domain's own documents
        pb = np.linspace(0, 100, 41)
        ax.hist(f.own_percentile.dropna(), bins=pb, histtype='stepfilled', color=colr, alpha=.28, lw=0, density=True, label='among its own cohort')
        ax.hist(f.cross_percentile.dropna(), bins=pb, histtype='step', color=colr, lw=LW['data'], density=True, label=f"among {ONAME[s]}'s documents")
        ax.axhline(.01, color=GRAY, lw=LW['ref'], ls=':')
        ax.set_xlabel('Percentile of the score')
        ax.set_yticks([])
        ax.set_xticks([0, 50, 100])
        ax.legend(loc='upper center', fontsize=TYPE['small'], frameon=False, handlelength=1.2)
        ax.set_title(f"medians {np.nanmedian(f.own_percentile):.0f} and {np.nanmedian(f.cross_percentile):.0f}", fontsize=TYPE['small'], loc='left', color=GRAY, pad=2)
        ax = axs[r_, 2]                                             # the age of the cross checkpoint
        g = f[m].assign(gy=f.checkpoint_gap_years[m].clip(upper=GAP_CAP)).groupby('gy')[['own_score', 'cross_score']].mean()
        ax.plot(g.index, g.cross_score, color=colr, lw=LW['data'], marker='o', ms=MS['small'] + .6, label='X')
        ax.plot(g.index, g.own_score, color=colr, lw=LW['thin'], marker='o', ms=MS['small'], mfc='white', ls=DASH, label='O')
        ax.set_xticks(range(1, GAP_CAP + 1), [str(k) for k in range(1, GAP_CAP)] + [f'{GAP_CAP}+'])
        ax.set_xlabel('Year − cross checkpoint (years)')
        ax.set_ylabel('Mean score')
        ax.legend(loc='center right', fontsize=TYPE['small'], frameon=False, handlelength=1.6)
        ax.set_title(f'{(f.checkpoint_gap_years[m] == 1).mean():.0%} at the usual lag (1)', fontsize=TYPE['small'], loc='left', color=GRAY, pad=2)
        ax = axs[r_, 3]                                             # own improbability against the other domain's reading
        d_ = f.dropna(subset=['improbability_decile', 'cross_z', 'gap_z']).groupby('improbability_decile')[['cross_z', 'gap_z']].mean()
        ax.plot(d_.index, d_.cross_z, color=colr, lw=LW['data'], marker='o', ms=MS['small'] + .6, label=f'unfamiliar to {ONAME[s]} (zX)')
        ax.plot(d_.index, d_.gap_z, color=INK, lw=LW['thin'], marker='s', ms=MS['small'], ls=DASH, label='gap (zG)')
        ax.axhline(0, color=GRAY, lw=LW['ref'])
        ax.set_xticks([1, 5, 10])
        ax.set_xlabel(f"{'Paper' if s == 'paper' else 'Patent'} improbability decile")
        ax.set_ylabel('Mean z within the cell')
        ax.legend(loc='upper left', fontsize=TYPE['small'], frameon=False, handlelength=1.6)
        ax.set_title(f"r = {signed(f.improbability.corr(f.cross_z), 2)} with zX, {signed(f.improbability.corr(f.gap_z), 2)} with zG", fontsize=TYPE['small'], loc='left', color=GRAY, pad=2)
    for ax, lt in zip(axs[0], 'ABCD'):
        ax.text(-.02, 1.09, lt, transform=ax.transAxes, fontsize=TYPE['letter'], fontweight='bold', ha='right', va='bottom')
    return fig


def coefficient_panel(ax, spec, terms, colr, title, ylabels):
    """Per-SD coefficients of two terms of one specification for every outcome: the own-domain term (circle) and the other
    domain's (diamond), 95 % intervals; pale symbols are not significant at 5 %."""
    for i, (y_, _) in enumerate(CROSS_OUTCOMES):
        for v, mk, off in zip(terms, ('o', 'D'), (-.17, .17)):
            r = COEFFICIENT.loc[(spec, y_, v)]
            a_ = 1. if r.p < ALPHA else .35
            ax.plot([r.estimate - 1.96 * r.se, r.estimate + 1.96 * r.se], [i + off] * 2, color=colr, lw=LW['err'], alpha=a_, solid_capstyle='butt')
            ax.plot([r.estimate], [i + off], mk, color=colr, ms=MS['small'] + (1.4 if mk == 'o' else 1.0), mfc=colr if mk == 'o' else 'white', mew=.8, alpha=a_)
    ax.axvline(0, color=GRAY, lw=LW['axis'])
    ax.set_ylim(len(CROSS_OUTCOMES) - .5, -.5)
    ax.set_yticks(range(len(CROSS_OUTCOMES)), [l for _, l in CROSS_OUTCOMES] if ylabels else [''] * len(CROSS_OUTCOMES))
    ax.tick_params(axis='y', length=0)
    ax.axhline(3.5, color=GRID, lw=LW['ref']); ax.axhline(7.5, color=GRID, lw=LW['ref'])
    ax.set_title(title, fontsize=TYPE['title'], fontweight='bold', color=colr, loc='left', pad=4)
    for s_ in ('top', 'right', 'left'):
        ax.spines[s_].set_visible(False)
    ax.grid(axis='x', color=GRID, lw=LW['grid']); ax.set_axisbelow(True)


def draw_outcomes():
    """The coefficients of a document's improbability and of its unfamiliarity to the other domain, both in one model, for every outcome."""
    spec = 'own and other domain'
    lim = 1.12 * float((COEFFICIENTS[COEFFICIENTS.specification.eq(spec)].estimate.abs() + 1.96 * COEFFICIENTS[COEFFICIENTS.specification.eq(spec)].se).max())
    fig = canvas(FULL_WIDTH, 96)
    a1 = fig.add_axes([.31, .2, .32, .7]); a2 = fig.add_axes([.66, .2, .32, .7])
    coefficient_panel(a1, spec, ("paper's improbability", "paper's unfamiliarity to technology"), PAPER, "The paper's language", True)
    coefficient_panel(a2, spec, ("patent's improbability", "patent's unfamiliarity to science"), PATENT, "The patent's language", False)
    for a_ in (a1, a2):
        a_.set_xlim(-lim, lim)
        a_.set_xlabel('Change per SD (percentile points; citers: points)')
    h = [Line2D([], [], color=INK, marker='o', lw=0, ms=MS['small'] + 1.4, label='unfamiliar to its own domain (improbability)'),
         Line2D([], [], color=INK, marker='D', lw=0, ms=MS['small'] + 1.0, mfc='white', mew=.8, label="unfamiliar to the other domain (cross score), both in one model")]
    fig.legend(handles=h, loc='lower center', bbox_to_anchor=(.62, .005), ncol=2, frameon=False, fontsize=TYPE['legend'], handletextpad=.3, columnspacing=1.4)
    return fig


def draw_kinds():
    """The nine kinds of a document by its two readings against the middle-middle kind, one map per outcome."""
    LV = ['low', 'middle', 'high']
    fig = canvas(FULL_WIDTH, 104)
    vmax = float(np.nanpercentile(KINDS.estimate.abs(), 97))
    for r_, (pf, colr, own_name, other_name) in enumerate((('paper', PAPER, 'science', 'technology'), ('patent', PATENT, 'technology', 'science'))):
        for c_, (y_, lab_) in enumerate(KIND_OUTCOMES[pf]):
            ax = fig.add_axes([.085 + c_ * .183, .62 - r_ * .47, .15, .15 * FULL_WIDTH / 104])
            t = KINDS[(KINDS.document == pf) & (KINDS.outcome == y_)]
            Z = t.pivot(index='own_level', columns='cross_level', values='estimate').loc[LV, LV].to_numpy(float)
            Pv = t.pivot(index='own_level', columns='cross_level', values='p').loc[LV, LV].to_numpy(float)
            Nn = t.pivot(index='own_level', columns='cross_level', values='pairs').loc[LV, LV].to_numpy(float)
            ax.imshow(Z, origin='lower', cmap='BrBG', vmin=-vmax, vmax=vmax, extent=(-.5, 2.5, -.5, 2.5), aspect='equal', interpolation='nearest')
            for i in range(3):
                for j in range(3):
                    txt = '0' if (i, j) == (1, 1) else f"{signed(Z[i, j], 1)}{stars(Pv[i, j])}"
                    rgb = plt.get_cmap('BrBG')(float(np.clip(.5 + .5 * Z[i, j] / vmax, 0, 1)))[:3]
                    dark = .299 * rgb[0] + .587 * rgb[1] + .114 * rgb[2] < .55             # the cell's luminance decides the ink
                    ax.text(j, i + .1, txt, ha='center', va='center', fontsize=TYPE['small'], color='white' if dark else INK)
                    ax.text(j, i - .27, f'{int(Nn[i, j]):,}', ha='center', va='center', fontsize=4.2, color='white' if dark else '#333333')
            ax.set_xticks(range(3), LV); ax.set_yticks(range(3), LV if c_ == 0 else [''] * 3)
            ax.tick_params(length=0, labelsize=TYPE['small'], pad=1.5)
            for s_ in ax.spines.values():
                s_.set_visible(False)
            ax.set_title(lab_, fontsize=TYPE['small'], fontweight='bold', loc='left', pad=3)
            ax.set_xlabel(f'unfamiliar to {other_name}', fontsize=TYPE['small'], labelpad=1.5)
            if c_ == 0:
                ax.set_ylabel(f"{'Paper' if pf == 'paper' else 'Patent'}: unfamiliar\nto {own_name}", fontsize=TYPE['small'], color=colr, fontweight='bold')
    fig.text(.995, .012, 'Against the middle–middle kind; percentile points (citing groups: points of the citing patents); small numbers: pairs.',
             fontsize=5.6, color=GRAY, ha='right', va='bottom')
    return fig


# the lines of Figure 3 c, d within each field of the paper and each CPC section of the patent
FLOOR, MIN_FIT = 2000, 300                    # a group has a panel of its own from 2,000 pairs; its lines are estimated from 300
AXIS_NAME = {'paper': 'paper improbability', 'patent': 'patent improbability'}
MIRROR_ARROW = {'paper': 'Higher paper improbability', 'patent': 'Higher patent improbability'}
SIDE_NAME = {'paper': {'paper': 'Papers', 'patent': 'Paired patents'}, 'patent': {'paper': 'Paired papers', 'patent': 'Patents'}}
# the four lines of a half panel: letter, name, colour, outcome
MIRROR_TYPES = [('C', 'Citations', INK, 'citations'), ('F', *CITATION_TYPE['F'], 'foundation'), ('E', *CITATION_TYPE['E'], 'extension'),
                ('G', *CITATION_TYPE['G'], 'generalization')]
MIRROR_LABEL_MM = 13.5             # room for the end labels beyond decile 10, each side
ROW_HEAD, ROW_AX, ROW_TICK, ROW_GAP = 4.6, 25.0, 3.2, 2.6      # a row: its head, the axes, the decile labels; the gap below
M_TOP, M_BOTTOM, M_LEFT, M_RIGHT, COL_GAP = 12.0, 10.0, 6.0, 1.5, 4.0
GROUP_FITS = LABEL_OF = PAIRS_OF = DRAWN = FLAGGED = TOO_SMALL = END_CONTRASTS = SUMMARY_ROWS = None


def group_lines(kind, g, axis):
    """The lines of one group's mirrored panel: side -> [(letter, colour, change from decile 1 in points, P at decile 10)]."""
    out = {}
    for side in DOCUMENTS:
        out[side] = []
        for m, _, colr, col in MIRROR_TYPES:
            res = GROUP_FITS[(kind, g, side, col)][axis]
            out[side].append((m, colr, res['line'], float(res['d10_minus_d1']['p'])))
    return out


def tick_step(ylim):
    """The step of the ordinate ticks, by the height of the ordinate."""
    return 2 if ylim <= 7 else 4 if ylim <= 13 else 5


def group_mirror(fig, mm, x, y, w, kind, g, axis, ylim, arrows):
    """One mirrored panel, its axes x, y mm from the figure's lower left and w x ROW_AX mm (the design of Figure 3 C, D, as figure3.draw_mirror draws it, at a
    smaller size); arrows: the bottom panel of a column, which carries the arrows of rising improbability."""
    span = N_DEC - 1
    unit = (w - 2 * MIRROR_LABEL_MM) / (2 * span)                  # mm per decile
    xlim = span + MIRROR_LABEL_MM / unit
    ax = ax_at(fig, x, y, w, ROW_AX)
    ax.set_xlim(-xlim, xlim); ax.set_ylim(-ylim, ylim)
    step = tick_step(ylim)
    ticks_y = [v for v in range(-int(ylim // step) * step, int(ylim) + 1, step)]
    for v in ticks_y:
        if v:
            ax.plot([-span - .5, span + .5], [v, v], color=GRID, lw=LW['grid'], zorder=0)
    ax.plot([-span - .5, span + .5], [0, 0], color=GRAY, lw=LW['ref'], zorder=1)
    gap = mm_to_data(ax, dy_mm=2.5)                                # one text line of an end label
    dec = np.arange(1, N_DEC + 1)
    lines = group_lines(kind, g, axis)
    for side, sign in (('paper', -1), ('patent', 1)):
        ends = [float(np.clip(vals[-1], -ylim, ylim)) for _, _, vals, _ in lines[side]]
        for (m, colr, vals, p), yl in zip(lines[side], stack_labels(ends, gap)):
            gx, gy = smooth_curve(vals)
            ax.plot(sign * (gx - 1), gy, color=colr, lw=LW['data'], zorder=3, clip_on=True)
            ax.plot(sign * (dec[1:-1] - 1), vals[1:-1], 'o', ms=1.4, mfc=colr, mec='white', mew=.3, alpha=.6, zorder=4)
            sig = p < ALPHA
            ax.plot([sign * span], [vals[-1]], 'o', ms=MS['data'] - .5, mfc=colr if sig else 'white', mec='white' if sig else colr,
                    mew=.7, zorder=5)
            ax.plot([sign * (span + .28), sign * (span + .85)], [float(np.clip(vals[-1], -ylim, ylim)), yl], color=colr, lw=.5, zorder=2)
            ax.text(sign * (span + 1.0), yl, f"{m} {signed(vals[-1])}{stars(p) if sig else ' n.s.'}", color=colr, fontsize=TYPE['small'] - .3,
                    va='center', ha='right' if sign < 0 else 'left')
    tick = mm_to_data(ax, dx_mm=.7)
    ax.plot([0, 0], [-ylim, ylim], color=INK, lw=LW['axis'], zorder=2, solid_capstyle='butt')
    for v in ticks_y:
        ax.plot([-tick, tick], [v, v], color=INK, lw=LW['axis'], zorder=2)
        if v:
            ax.text(-1.7 * tick, v, signed(v, 0), ha='right', va='center', fontsize=TYPE['small'] - .5, zorder=7,
                    bbox=dict(facecolor='white', edgecolor='none', pad=.25))
    ax.plot([0], [0], 'o', ms=MS['data'] - .5, mfc=GRAY, mec='white', mew=.5, zorder=6)
    ticks = list(range(-span, span + 1))
    ax.set_xticks(ticks, [str(abs(t) + 1) if abs(t) + 1 in (1, 5, 10) else '' for t in ticks])
    ax.tick_params(axis='x', length=1.4, pad=1.2, labelsize=TYPE['small'])
    ax.set_yticks([])
    for s_ in ('top', 'right', 'left'):
        ax.spines[s_].set_visible(False)
    ax.spines['bottom'].set_bounds(-span - .5, span + .5)
    ax.patch.set_alpha(0)
    # the head of the panel: the group and its pairs
    name = LABEL_OF[(kind, g)]
    mm.text(x, y + ROW_AX + ROW_HEAD / 2 - .3, name, fontsize=TYPE['label'], fontweight='bold', va='center', ha='left')
    mm.text(x + text_width_mm(fig, name, TYPE['label'], 'bold') + 1.8, y + ROW_AX + ROW_HEAD / 2 - .3, f'{PAIRS_OF[(kind, g)]:,} pairs',
            fontsize=TYPE['small'], va='center', ha='left', color=GRAY)
    if arrows:
        x0 = x + w / 2
        for sign in (-1, 1):
            mm.annotate('', xy=(x0 + sign * span * unit, y - 5.0), xytext=(x0 + sign * 1.5 * unit, y - 5.0),
                        arrowprops=dict(arrowstyle='->', color=GRAY, lw=LW['arrow']))
            mm.text(x0 + sign * (span + 1.5) / 2 * unit, y - 5.9, MIRROR_ARROW[axis], ha='center', va='top', fontsize=TYPE['small'],
                    color=GRAY)
        mm.text(x0, y - 4.6, 'decile', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
    return ax


def small_multiples(kind, axis):
    """One mirrored panel per drawn group, two columns, a common ordinate; the groups below the floor are named underneath."""
    groups = DRAWN[kind]
    top = max(float(np.abs(GROUP_FITS[(kind, g, side, col)][axis]['line']).max()) for g in groups for side in DOCUMENTS for col in OUTCOMES)
    ylim = float(np.ceil(1.1 * top))
    ylim = ylim + (ylim % 2)                                     # an even limit
    n_rows = int(np.ceil(len(groups) / 2))
    row_h = ROW_HEAD + ROW_AX + ROW_TICK + ROW_GAP
    note = FLAGGED[kind] + TOO_SMALL[kind]
    H_FIG = M_TOP + n_rows * row_h - ROW_GAP + M_BOTTOM + (3.2 if note else 0)
    PW = (FULL_WIDTH - M_LEFT - M_RIGHT - COL_GAP) / 2
    fig = canvas(FULL_WIDTH, H_FIG)
    mm = mm_canvas(fig)
    span_, unit_ = N_DEC - 1, (PW - 2 * MIRROR_LABEL_MM) / (2 * (N_DEC - 1))
    bottom = M_BOTTOM + (3.2 if note else 0)
    for j in range(2):
        x = M_LEFT + j * (PW + COL_GAP)
        for side, sign, colr in (('paper', -1, PAPER), ('patent', 1, PATENT)):
            mm.text(x + PW / 2 + sign * (span_ / 2 + .5) * unit_, H_FIG - M_TOP + .6, SIDE_NAME[axis][side], ha='center', va='bottom',
                    fontsize=TYPE['title'], fontweight='bold', color=colr)
    for i, g in enumerate(groups):
        r, j = divmod(i, 2)
        x = M_LEFT + j * (PW + COL_GAP)
        y_top = H_FIG - M_TOP - r * row_h
        last_in_column = i + 2 >= len(groups)
        group_mirror(fig, mm, x, y_top - ROW_HEAD - ROW_AX, PW, kind, g, axis, ylim, arrows=last_in_column)
    y_mid = bottom + (n_rows * row_h - ROW_GAP) / 2
    mm.text(2.3, y_mid, 'Change in rank from decile 1 (percentile points)', rotation=90, ha='center', va='center', fontsize=TYPE['label'])
    handles = [Line2D([], [], color=colr, lw=LW['data'], label=f'{m}  {nm}') for m, nm, colr, _ in MIRROR_TYPES]
    handles += [Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc=INK, mec=INK, mew=.7, label='decile 10 against decile 1: P < 0.05'),
                Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc='white', mec=INK, mew=.7, label='n.s.')]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.5, 1 - .3 / H_FIG), ncol=len(handles), frameon=False,
               fontsize=TYPE['legend'], handlelength=1.8, columnspacing=1.5, handletextpad=.5)
    if note:
        mm.text(M_LEFT, 1.4, f"Not drawn (fewer than {FLOOR:,} pairs): "
                + ', '.join(f"{LABEL_OF[(kind, g)]} ({PAIRS_OF[(kind, g)]:,})" for g in note) + '.',
                fontsize=TYPE['small'], color=GRAY, va='bottom', ha='left')
    return fig


# the summary of all groups: every group's sixteen changes as coloured cells
DIVERGING = LinearSegmentedColormap.from_list('blue_grey_red', ['#0d366b', '#2a78d6', '#9ec5f4', '#cde2fb', '#f0efec',
                                                                '#fad5d3', '#f4a9a6', '#e34948', '#7a1f1f'])
# the four blocks of columns: the improbability the pairs are ordered by, whose outcome, the head
SUMMARY_BLOCKS = [('paper', 'paper', 'Papers'), ('paper', 'patent', 'Paired patents'), ('patent', 'paper', 'Paired papers'), ('patent', 'patent', 'Patents')]
CELL_W, CELL_H, LABEL_W, BLOCK_GAP, AXIS_GAP = 7.9, 4.7, 41.0, 1.6, 3.4
TOP_S, BOTTOM_S, KIND_GAP = 15.0, 11.0, 2.4
VLIM = 6.0


def draw_summary():
    """Every group's sixteen changes from decile 1 to decile 10 as coloured cells: a row per group, a column per line."""
    n_rows = len(SUMMARY_ROWS)
    H_FIG = TOP_S + n_rows * CELL_H + 2 * KIND_GAP + BOTTOM_S
    fig = canvas(FULL_WIDTH, H_FIG)
    mm = mm_canvas(fig)
    # the columns' left edges
    x, xs = LABEL_W, {}
    for b, (axis, side, _) in enumerate(SUMMARY_BLOCKS):
        if b:
            x += AXIS_GAP if b == 2 else BLOCK_GAP
        for o in 'CFEG':
            xs[(axis, side, o)] = x
            x += CELL_W
    # the heads
    for axis, x0, x1 in (('paper', xs[('paper', 'paper', 'C')], xs[('paper', 'patent', 'G')] + CELL_W),
                         ('patent', xs[('patent', 'paper', 'C')], xs[('patent', 'patent', 'G')] + CELL_W)):
        mm.text((x0 + x1) / 2, H_FIG - 2.2, f'Along {AXIS_NAME[axis]}', ha='center', va='center', fontsize=TYPE['title'], fontweight='bold')
        mm.plot([x0, x1], [H_FIG - 4.4, H_FIG - 4.4], color=INK, lw=LW['axis'])
    for axis, side, label in SUMMARY_BLOCKS:
        x0 = xs[(axis, side, 'C')]
        mm.text(x0 + 2 * CELL_W, H_FIG - 7.2, label, ha='center', va='center', fontsize=TYPE['label'], fontweight='bold',
                color=PAPER if side == 'paper' else PATENT)
        for o, colr in zip('CFEG', (INK, CITATION_TYPE['F'][1], CITATION_TYPE['E'][1], CITATION_TYPE['G'][1])):
            mm.text(xs[(axis, side, o)] + CELL_W / 2, H_FIG - 11.6, o, ha='center', va='center', fontsize=TYPE['label'], fontweight='bold', color=colr)
    mm.text(LABEL_W - 1.2, H_FIG - 11.6, 'pairs', ha='right', va='center', fontsize=TYPE['small'], color=GRAY)
    y = H_FIG - TOP_S
    last_kind = 'all'
    for kind, g, _ in SUMMARY_ROWS:
        if kind != last_kind:
            y -= KIND_GAP
            last_kind = kind
        y -= CELL_H
        n_pairs = PAIRS_OF[(kind, g)]
        flagged = n_pairs < FLOOR
        mm.text(0.6, y + CELL_H / 2, LABEL_OF[(kind, g)], ha='left', va='center', fontsize=TYPE['small'] + (.4 if kind == 'all' else 0),
                fontweight='bold' if kind == 'all' else 'normal', color=GRAY if flagged else INK)
        mm.text(LABEL_W - 1.2, y + CELL_H / 2, f'{n_pairs:,}', ha='right', va='center', fontsize=TYPE['small'], color=GRAY)
        for axis, side, _ in SUMMARY_BLOCKS:
            for o in 'CFEG':
                r = END_CONTRASTS.loc[(kind, g, side, o, axis)]
                x0 = xs[(axis, side, o)]
                if pd.isna(r['diff']):
                    mm.add_patch(plt.Rectangle((x0 + .25, y + .25), CELL_W - .5, CELL_H - .5, fc='#f6f6f4', ec='none'))
                    mm.text(x0 + CELL_W / 2, y + CELL_H / 2, '–', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
                    continue
                v = float(r['diff'])
                sig = r.p < ALPHA
                face = DIVERGING(.5 + .5 * float(np.clip(v / VLIM, -1, 1)))
                if flagged:                    # below the floor: the value in grey on a grey cell, no colour
                    mm.add_patch(plt.Rectangle((x0 + .25, y + .25), CELL_W - .5, CELL_H - .5, fc='#f6f6f4', ec='#dededa', lw=.5))
                else:
                    mm.add_patch(plt.Rectangle((x0 + .3, y + .3), CELL_W - .6, CELL_H - .6, fc=face if sig else 'white', ec=face, lw=.8))
                dark = sig and not flagged and abs(v) / VLIM > .62
                label = f"{signed(v)}{stars(r.p) if sig else ''}"
                mm.text(x0 + CELL_W / 2, y + CELL_H / 2 - .05, label, ha='center', va='center',
                        fontsize=TYPE['small'] - (.7 if len(label) < 8 else 1.3), color='white' if dark else (GRAY if (flagged or not sig) else INK))
    # the key
    yk = 5.2
    mm.text(0.6, yk + 1.1, 'Change of the rank from decile 1 to decile 10 (percentile points):', fontsize=TYPE['small'], va='center', ha='left')
    x0 = 72.0
    for i, v in enumerate(np.linspace(-VLIM, VLIM, 25)):
        mm.add_patch(plt.Rectangle((x0 + i * 1.3, yk), 1.32, 2.2, fc=DIVERGING(.5 + .5 * v / VLIM), ec='none'))
    for v in (-VLIM, 0, VLIM):
        mm.text(x0 + (v + VLIM) / (2 * VLIM) * 24 * 1.3 + .65, yk - 1.5, (signed(v, 0) if v else '0') + (' or less' if v < 0 else ' or more' if v > 0 else ''),
                ha='center', va='center', fontsize=TYPE['small'] - .5, color=GRAY)
    mm.text(x0 + 25 * 1.3 + 4.0, yk + 1.1, 'filled: P < 0.05      outlined: not significant', fontsize=TYPE['small'], va='center', ha='left', color=GRAY)
    mm.text(0.6, 1.0, f'Grey rows: groups with fewer than {FLOOR:,} pairs (estimated, not drawn in the panels); –: fewer than {MIN_FIT} pairs, not estimated.',
            fontsize=TYPE['small'], va='center', ha='left', color=GRAY)
    return fig


# --- from the tidy tables to the figures ---------------------------------------------------------------------------

def holm(p):
    """Holm's adjustment of a set of P values (a pandas Series; the adjusted values keep its index)."""
    ordered = p.sort_values()
    steps = (len(p) - np.arange(len(p))) * ordered.to_numpy()
    return pd.Series(np.minimum(1, np.maximum.accumulate(steps)), index=ordered.index).reindex(p.index)


def starred(value, p, decimals=1):
    """'+1.2***': a signed number with the stars of its two-sided test (no star when P is 0.05 or more). A value that
    rounds to zero keeps the sign of the estimate ('−0.0' for −0.04)."""
    return signed(value, decimals) + stars(p)


def _large(draw, size):
    """A figure of `size` inches in the look of the large panels."""
    large_style()
    fig = plt.figure(figsize=size)
    draw(fig)
    return fig


def share_differences(shares):
    """PPP minus non-PPP documents in the Foundation, Extension and Generalization shares, for every choice of the
    documents compared, of the PPP membership and of the patent clock (ppp_share_differences.parquet)."""
    global SHARE_GAPS, SAMPLE_NAMES, MEMBER_NAMES
    letter_of = {name.lower(): code for code, (name, _) in CITATION_TYPE.items()}
    SHARE_GAPS = shares.assign(side=shares.domain, component=shares.citation_type.map(letter_of), sample=shares.documents_compared,
                               membership=shares.ppp_membership, patent_basis=shares.patent_clock.replace({'': '-', 'first publication': 'public'}),
                               pp_difference=shares.difference_points, se_pp=shares.se_points)
    SAMPLE_NAMES = {name: name for name in shares.documents_compared.unique()}
    MEMBER_NAMES = {name: name for name in shares.ppp_membership.unique()}
    return _large(draw_share_differences, (22, 14))


def ppp_by_decile(profiles, crossing):
    """The mean rank of PPP and of other documents in each improbability decile, with the two cells of the crossing test
    outlined (ppp_decile_profiles.parquet, ppp_crossing_tests.parquet)."""
    global PPP_PROFILES, CROSSING
    PPP_PROFILES, CROSSING = profiles, crossing
    print_style()
    fig = canvas(180, 62)
    ppp_deciles(fig)
    return fig


def patent_groups(profiles, slopes):
    """The citation percentile along the patent's own improbability for PPP patents, non-PPP patents citing papers and other
    patents, over five and over ten years (patent_group_profiles.parquet, patent_group_slopes.parquet)."""
    global GROUP_PROFILES, GROUP_SLOPES
    GROUP_PROFILES = profiles.rename(columns={'window_years': 'window', 'improbability_decile': 'decile'})
    GROUP_SLOPES = slopes.rename(columns={'window_years': 'window', 'p': 'slope_p'})
    large_style()
    fig = plt.figure(figsize=(17, 6.8))
    axes = fig.subplots(1, 2, sharey=True, gridspec_kw={'wspace': .1})
    for ax, years in zip(axes, (5, 10)):
        draw_patent_groups(ax, years)
        ax.set_title(f'{years}-year citations (patents filed 1980–{LAST_CITING_YEAR - years})', loc='left', fontsize=SIZE['legend'] + 3, fontweight='bold')
    axes[1].set_ylabel('')
    lo = float((GROUP_PROFILES.change - 1.96 * GROUP_PROFILES.change_se).min())
    hi = float((GROUP_PROFILES.change + 1.96 * GROUP_PROFILES.change_se).max())
    axes[0].set_ylim(lo - .08 * (hi - lo), hi + .45 * (hi - lo))
    fig.subplots_adjust(left=.08, right=.99, top=.9, bottom=.14)
    return fig


def lines_by_sample(table):
    """The sixteen lines of Figure 3 c, d on the common sample and on larger samples (lines_by_sample.parquet)."""
    global SAMPLE_LABELS, SAMPLE_SLOPES
    SAMPLE_LABELS = {name: name for name in table['sample'].unique()}
    SAMPLE_SLOPES = {(r['sample'], r.outcome, r.document, r.ordered_by): (r.change_decile_1_to_10, r.se) for _, r in table.iterrows()}
    return _large(draw_samples, (26, 6.5))


def lines_under_checks(table):
    """The sixteen lines of Figure 3 c, d under every check, in the order of the table (lines_under_checks.parquet)."""
    global CHECK_ROWS, CHECK_SLOPES
    CHECK_ROWS = list(dict.fromkeys(zip(table.kind, table.check)))
    CHECK_SLOPES = {(r.kind, r.check, r.outcome, r.document, r.ordered_by): (r.change_decile_1_to_10, r.se, r.p) for r in table.itertuples()}
    return _large(draw_checks, (26, 10))


def patent_clocks(table):
    """The patent's lines of Figure 3 c, d with its citation window on each clock (patent_lines_by_clock.parquet)."""
    global CLOCK_SLOPES, CLOCK_ORDER, CLOCK_LABELS
    CLOCK_SLOPES = table.rename(columns={'outcome': 'measure', 'ordered_by': 'along', 'change_decile_1_to_10': 'slope_1to10', 'se': 'slope_se'})
    CLOCK_ORDER = list(table.clock.unique())
    CLOCK_LABELS = {name: name for name in CLOCK_ORDER}
    return _large(draw_clocks, (24, 5.5))


def separate_panels(profiles, contrasts, trends):
    """Figure 3 c, d with one panel per outcome, from the tables of data/figure3: the four lines of an outcome, their linear
    changes from decile 1 to 10 with 95% intervals, and the tests of deciles 8-10 against 1-3 (panels A to D)."""
    global EVALUATION_LINES, LINEAR_CHANGES, TAIL_TESTS, EVAL_LIM
    EVALUATION_LINES = {}
    for (outcome, document, by), g in profiles.groupby(['outcome', 'document', 'ordered_by']):
        EVALUATION_LINES.setdefault((outcome, document), {})[by] = g.sort_values('improbability_decile').mean_rank.to_numpy()
    LINEAR_CHANGES = trends.set_index(['outcome', 'document', 'ordered_by']).sort_index()
    tails = contrasts[contrasts.contrast.eq('deciles 8-10 minus deciles 1-3')]
    TAIL_TESTS = tails.assign(stars=tails.p.map(star)).set_index(['outcome', 'document', 'ordered_by']).sort_index()
    drawn = [(eval_line(outcome, document, by), eval_ci(outcome, document, by)) for outcome in OUTCOMES for document, by, _, _ in EVAL_LINES]
    lo = min(min(line.min(), change - half) for line, (change, half) in drawn)
    hi = max(max(line.max(), change + half) for line, (change, half) in drawn)
    EVAL_LIM = (lo - .06 * (hi - lo), hi + .06 * (hi - lo))
    print_style()
    width, height = figure3.FIG3_CF[2], figure3.FIG3_CF[3]
    fig = canvas(width, height)
    draw_evaluation_row(cell(fig, 0, 0, width, height), letters='ABCD')
    return fig


def two_readings(documents):
    """Every pair document under the model of its own domain and under that of the other domain (two_readings.parquet)."""
    global READINGS
    d = documents.assign(score_gap=documents.cross_score - documents.own_score, improbability_decile=documents.improbability_decile.astype(float),
                         checkpoint_gap_years=documents.checkpoint_gap_years.astype(float))
    READINGS = {domain: d[d.domain.eq(domain)] for domain in DOCUMENTS}
    print_style(dpi=110)
    return draw_readings()


def cross_outcomes(coefficients):
    """Which unfamiliarity goes with the outcomes: the coefficients of the model with both readings of both documents
    (cross_coefficients.parquet)."""
    global COEFFICIENTS, COEFFICIENT, CROSS_OUTCOMES
    COEFFICIENTS = coefficients
    COEFFICIENT = coefficients.set_index(['specification', 'outcome', 'term']).sort_index()
    CROSS_OUTCOMES = [(outcome, outcome) for outcome in coefficients.outcome.unique()]
    print_style(dpi=110)
    return draw_outcomes()


def cross_kinds(kinds):
    """The nine kinds of papers, and of patents, by their two readings (cross_kinds.parquet)."""
    global KINDS, KIND_OUTCOMES
    KINDS = kinds
    KIND_OUTCOMES = {document: [(outcome, outcome) for outcome in kinds[kinds.document.eq(document)].outcome.unique()] for document in DOCUMENTS}
    print_style(dpi=110)
    return draw_kinds()


def _set_groups(groups, contrasts, lines=None):
    """The fields and sections, the contrasts between the ends of their lines and (for the panels) the lines themselves,
    in the layout of the drawing code."""
    global GROUP_FITS, LABEL_OF, PAIRS_OF, DRAWN, FLAGGED, TOO_SMALL, END_CONTRASTS, SUMMARY_ROWS
    kind = {'all pairs': 'all', 'field of the paper': 'field', 'CPC section of the patent': 'section'}
    letter_of = {'citations': 'C', 'foundation': 'F', 'extension': 'E', 'generalization': 'G'}
    g = groups.assign(kind=groups.grouping.map(kind))
    LABEL_OF = {(r.kind, r.group): r.label for r in g.itertuples()}
    PAIRS_OF = {(r.kind, r.group): int(r.pairs) for r in g.itertuples()}
    order = {k: list(g[g.kind.eq(k)].group) for k in ('field', 'section')}
    DRAWN = {k: [name for name in order[k] if PAIRS_OF[(k, name)] >= FLOOR] for k in order}
    FLAGGED = {k: [name for name in order[k] if MIN_FIT <= PAIRS_OF[(k, name)] < FLOOR] for k in order}
    TOO_SMALL = {k: [name for name in order[k] if PAIRS_OF[(k, name)] < MIN_FIT] for k in order}
    SUMMARY_ROWS = [('all', 'All pairs', None)] + [(k, name, None) for k in ('field', 'section') for name in order[k]]
    ends = contrasts[contrasts.contrast.eq('decile 10 minus decile 1')]
    ends = ends.assign(kind=ends.grouping.map(kind), letter=ends.outcome.map(letter_of), diff=ends.difference_points)
    END_CONTRASTS = ends.set_index(['kind', 'group', 'document', 'letter', 'ordered_by']).sort_index()
    if lines is not None:
        p_end = ends.set_index(['kind', 'group', 'document', 'outcome', 'ordered_by']).p.sort_index()
        GROUP_FITS = {}
        for (grouping, group, document, outcome, by), d in lines.groupby(['grouping', 'group', 'document', 'outcome', 'ordered_by'], sort=False):
            fit = GROUP_FITS.setdefault((kind[grouping], group, document, outcome), {})
            fit[by] = {'line': d.sort_values('improbability_decile').change_points.to_numpy(),
                       'd10_minus_d1': {'p': p_end.loc[(kind[grouping], group, document, outcome, by)]}}


def lines_within_groups(groups, lines, contrasts, grouping='field of the paper', ordered_by='paper'):
    """One mirrored panel per field of the paper, or per CPC section of the patent (`grouping`), with the pairs ordered
    by the paper's or by the patent's improbability (groups.parquet, lines_by_group.parquet, contrasts_by_group.parquet)."""
    _set_groups(groups, contrasts, lines)
    print_style(dpi=110)
    return small_multiples({'field of the paper': 'field', 'CPC section of the patent': 'section'}[grouping], ordered_by)


def all_lines_by_group(groups, contrasts):
    """All sixteen changes from decile 1 to decile 10 for all pairs and for every field and section (groups.parquet,
    contrasts_by_group.parquet)."""
    _set_groups(groups, contrasts)
    print_style(dpi=110)
    return draw_summary()
