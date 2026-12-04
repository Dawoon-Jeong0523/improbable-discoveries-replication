"""The patent-paper pairs along an improbability, decile by decile.

Two kinds of panel. A *change* panel draws the change of a rank from decile 1 on citation windows of three, five and ten
years (lighter for the shorter window, with the 95% band of the five-year line) for the paper and for the paired patent. A
*ratio* panel draws the probability that the document is in the top 25, 10, 5 or 1% of its reference population, relative
to decile 1, on a logarithmic axis (`top_panel` brings one cutoff forward, as Figure 1 E and G do with the top 5%).
`grid_panels` sets four such panels in two rows of two (Figure 1 D to G) and `draw_row`
sets them in a row with a note under each; the figures of Supplementary section S10 that repeat Figure 1 D to G are drawn
with the same panels.

The panels read two tables. `lines_of` and `tops_of` bring the tidy tables of data/ into the columns they use, and
`axis_of` says which improbability a figure runs along and how its documents are named.

The type sizes and the line widths of these panels are set here (ROW_TYPE, ROW_LW), not in `style.py`. `smooth_curve` and
`stack_labels` are this module's own: `figure3.py` has the same two functions for Figure 3 C and D (its `stack_labels`
stops after 100 passes, this one after 200).
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FixedLocator, MultipleLocator, NullFormatter
from scipy.interpolate import make_smoothing_spline
from scipy.stats import norm

from .stats import stars
from .style import GRAY, INK, PAPER, PATENT, register_fonts

N_DEC, GRID = 10, '#eeeeee'
WINDOW, WINDOWS = 5, (3, 5, 10)              # years: the window of the main analysis; the windows of a change panel
X, OTHER = 'paper_improbability_decile', 'patent_improbability_decile'
DOCUMENTS = {'paper': ('Paper', PAPER), 'patent': ('Paired patent', PATENT)}


DECILES = np.arange(1, N_DEC + 1)
signed = lambda v, p=None: f'{v:+.1f}'.replace('-', '−') + (stars(p) if p is not None else '')
ROW_W = 180                        # mm: the width of a main figure
ROW_TYPE = dict(letter=9, title=7, label=7, tick=6.5, legend=6, annot=6.5, small=6)       # points: the main figures' sizes
ROW_LW = dict(main=1.6, line=1.1, mean=.9, axis=.5, ref=.6, grid=.35)
ROW_AXES_H = 38.0                  # mm: the height of the axes of every panel
SMOOTH_LAM = 0.5                   # the smoothing spline's roughness penalty, deciles as the unit (Figure 3 C, D)
MM = 1 / 25.4                      # inches per mm
ROW_SHADE = {'Top 25%': .35, 'Top 10%': .55, 'Top 5%': .78, 'Top 1%': 1.0}
WIN_H = 70                          # mm (the width is the row's, ROW_W)
WIN_AXES_W, WIN_AXES_H = 24.3, 38.0                                                       # mm: the axes of every panel
WIN_LEFT, WIN_RIGHT = {'change': 10.4, 'ratio': 10.9}, {'change': 10.3, 'ratio': 9.8}     # mm: the margins of a panel's cell
WIN_NOTE, WIN_XBAND = 14.0, 8.5                                                           # mm: the notes; the ticks and x label
WIN_RIGHT_MAIN, WIN_NOTE_MAIN = {'change': 13.0, 'ratio': 12.4}, 0.8                           # mm: a main figure's margins (starred end labels; no notes)
WIN_LAST = {'change': 1.8, 'ratio': 0.0}                                                  # mm more at the right of the row's last panel, for its labels
WIN_SHADE = {3: .42, 5: .72, 10: 1.0}                                                     # lighter for the shorter window
MIN_TOP_RATE = 0.2                  # % of the pairs of a decile: a top group below it in any decile is not drawn
MAIN_YLABEL = 'Change in rank from decile 1\n(percentile points)'                               # Figure 3 C, D's axis


def row_style(size=11):
    """The settings these figures are drawn with. A figure is saved at its printed size."""
    font = register_fonts()
    mpl.rcdefaults()
    mpl.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': [font, 'DejaVu Sans'], 'mathtext.fontset': 'custom', 'mathtext.rm': font,
        'mathtext.it': font + ':italic', 'mathtext.bf': font + ':bold', 'mathtext.cal': font, 'font.size': size, 'axes.titlesize': size + 1,
        'axes.labelsize': size, 'axes.edgecolor': INK, 'axes.labelcolor': INK, 'axes.spines.top': False, 'axes.spines.right': False,
        'xtick.color': INK, 'ytick.color': INK, 'legend.frameon': False, 'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': None,
        'pdf.fonttype': 42, 'ps.fonttype': 42})


def lines_of(lines):
    """The tidy table of a change panel's lines in the columns the panels read."""
    return lines.rename(columns={'outcome': 'panel', 'window_years': 'window'})


def tops_of(tops, outcome=None):
    """The tidy table of the tops in the columns the panels read (the rows of one outcome, when it is named)."""
    table = tops.rename(columns={'top': 'measure', 'rate_percent': 'level'})
    return table if outcome is None else table[table.outcome == outcome]


def axis_of(lines, ordered_by='paper', names=None, beside=None):
    """What a figure runs along: the improbability whose deciles order the pairs (that of the paper or of the patent), the
    lines of its change panels, the names of the two documents in the panels' corners, and the lines of the figure it is
    set beside, whose range its y axes then cover as well."""
    lines = lines_of(lines)
    pairs = int(lines.loc[lines.window == WINDOW, 'pairs'].iloc[0])
    if ordered_by == 'paper':
        return dict(by=X, xlabel='Paper improbability decile', lines=lines, names=names or {}, who='Paper (red) and paired patent (blue)',
                    beside=None if beside is None else lines_of(beside), pairs=pairs)
    return dict(by=OTHER, xlabel='Patent improbability decile', lines=lines, names=names or {}, who='Patent (blue) and its paired paper (red)',
                beside=None if beside is None else lines_of(beside), pairs=pairs)


def smooth_curve(values, lam=SMOOTH_LAM, n=181):
    """A cubic smoothing spline through the ten deciles, held at decile 1 (the reference): (deciles, values) on a fine grid."""
    grid = np.linspace(1, N_DEC, n)
    return grid, make_smoothing_spline(DECILES.astype(float), np.asarray(values, float), w=np.r_[1e6, np.ones(N_DEC - 1)], lam=lam)(grid)


def stack_labels(ys, gap):
    """Heights for labels of the end values ys, pushed apart by at least `gap` and kept centred on the values."""
    order = np.argsort(ys)
    pos = np.asarray(ys, float)[order].copy()
    for _ in range(200):
        moved = False
        for i in range(1, len(pos)):
            if pos[i] - pos[i - 1] < gap - 1e-9:
                mid = (pos[i] + pos[i - 1]) / 2
                pos[i - 1], pos[i] = mid - gap / 2, mid + gap / 2
                moved = True
        if not moved:
            break
    out = np.empty(len(ys))
    out[order] = pos
    return out


def row_line(ax, values, smooth, log=False, **style):
    """One line over the ten deciles: the smoothing spline (of the logarithm, for a ratio) or straight segments. Returns the
    height at which the line ends."""
    v = np.asarray(values, float)
    if not smooth:
        ax.plot(DECILES, v, **style)
        return v[-1]
    gx, gy = smooth_curve(np.log(v) if log else v)
    gy = np.exp(gy) if log else gy
    ax.plot(gx, gy, **style)
    return gy[-1]


def row_axis(ax, ylabel, xlabel='Paper improbability decile'):
    """The axes of a panel: the deciles 1, 5 and 10 named, a light grid behind the lines."""
    ax.set_xlim(.6, N_DEC + .4)
    ax.set_xticks(DECILES, [str(d) if d in (1, 5, N_DEC) else '' for d in DECILES])
    ax.set_xlabel(xlabel, fontsize=ROW_TYPE['label'], labelpad=1.5)
    ax.set_ylabel(ylabel, fontsize=ROW_TYPE['label'], labelpad=1.5, linespacing=1.1)
    ax.tick_params(axis='both', which='major', labelsize=ROW_TYPE['tick'], length=2, width=ROW_LW['axis'], pad=1.5)
    ax.tick_params(axis='both', which='minor', length=0)
    for side in ('left', 'bottom'):
        ax.spines[side].set_linewidth(ROW_LW['axis'])
    ax.grid(axis='y', color=GRID, lw=ROW_LW['grid'])
    ax.set_axisbelow(True)


def beyond(a, reach=1.0):
    """The x of a mark `a` deciles past decile 10 beside a panel. reach < 1 for an axis wider than the four-panel row's: the
    mark then keeps its distance in mm from the axis's end (at N_DEC + .4)."""
    return N_DEC + a if reach == 1.0 else N_DEC + .4 + (a - .4) * reach


def row_ratio(ax, table, ylim, ticks, smooth, ylabel='Relative to decile 1', by=X, xlabel='Paper improbability decile', reach=1.0,
              star_labels=False):
    """A ratio panel: the tops of `table` as ratios to decile 1 on a logarithmic axis, the probability of a top 25, 10, 5 or
    1% value (darker for the higher bar), each line named where it ends. star_labels: each name with the stars of its ratio
    at decile 10 against 1 ('n.s.' and an open marker when P >= 0.05); the test sets the ratio minus 1 against its
    delta-method standard error under the normal distribution."""
    ax.axhline(1, color=GRAY, lw=ROW_LW['ref'], zorder=1)
    ends = []
    for doc, (label, colour) in DOCUMENTS.items():
        for name, alpha in ROW_SHADE.items():
            r = table[(table.measure == name) & (table.document == doc)].sort_values(by).ratio.to_numpy(float)
            if not len(r):                                             # a threshold the table leaves out
                continue
            end = row_line(ax, r, smooth, log=True, color=colour, alpha=alpha, lw=ROW_LW['line'], zorder=3,
                           **({} if smooth else dict(marker='o', ms=1.8)))
            if smooth:
                ax.plot(DECILES[1:], r[1:], 'o', ms=1.7, mfc=colour, mec='white', mew=.25, alpha=.65 * alpha, zorder=4)
            text = name.lower()
            if star_labels:                                            # the ratio at decile 10 against 1 (delta-method standard error)
                last = table[(table.measure == name) & (table.document == doc)].sort_values(by).iloc[-1]
                p_end = float(2 * norm.sf(abs(last.ratio - 1) / last.se)) if last.se > 0 else np.nan
                text += stars(p_end) or ' n.s.'
                if not p_end < .05:                                    # an open marker where the ratio does not differ from 1
                    ax.plot([N_DEC], [r[-1]], 'o', ms=2.4, mfc='white', mec=colour, mew=.5, alpha=max(alpha, .6), zorder=5)
            ends.append((np.log(end), text, colour, max(alpha, .6)))
    ax.set_yscale('log')
    ax.set_ylim(*ylim)
    gap = 2.35 / ROW_AXES_H * np.log(ylim[1] / ylim[0])                 # two labels at least 2.35 mm apart, in natural logs
    for (y0, name, colour, alpha), y in zip(ends, stack_labels([e[0] for e in ends], gap)):
        ax.plot([beyond(.3, reach), beyond(.85, reach)], [np.exp(y0), np.exp(y)], color=colour, alpha=alpha, lw=.4, clip_on=False, zorder=2)
        ax.text(beyond(1.0, reach), np.exp(y), name, color=colour, alpha=alpha, ha='left', va='center', fontsize=ROW_TYPE['small'],
                clip_on=False)
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_yticklabels([f'×{t:g}' for t in ticks])
    row_axis(ax, ylabel, xlabel)


def win_change(ax, panel, ylabel, smooth, axis, reach=1.0, star_labels=False):
    """A change panel: the line of each window (Figure 3's model fitted on the pairs of that window), lighter for the shorter
    window, with the 95% band of the five-year line; where a line ends, its window and its estimate at decile 10 (filled
    marker: P < 0.05). axis: the improbability the row runs along (see axis_of): its decile column, its lines, the
    documents' names, and the lines of the row it is set beside, whose range the y axis then covers as well."""
    t = axis['lines']
    t = t[t.panel == panel]
    ax.axhline(0, color=GRAY, lw=ROW_LW['ref'], zorder=1)
    ends, seen, last = [], [], {}
    for doc, (label, colour) in DOCUMENTS.items():
        for w in WINDOWS:
            m = t[(t.window == w) & (t.document == doc)].sort_values(axis['by'])
            v, p, alpha = m.change.to_numpy(float), float(m.p.iloc[-1]), WIN_SHADE[w]
            if w == WINDOW:
                low, high = m.ci_low.to_numpy(float), m.ci_high.to_numpy(float)
                if smooth:
                    gx, low_s = smooth_curve(low)
                    ax.fill_between(gx, low_s, smooth_curve(high)[1], color=colour, alpha=.13, lw=0, zorder=2)
                else:
                    ax.fill_between(DECILES, low, high, color=colour, alpha=.13, lw=0, zorder=2)
                seen += [low, high]
                last[doc] = v[-1]
            row_line(ax, v, smooth, color=colour, alpha=alpha, lw=1.4, zorder=4, **({} if smooth else dict(marker='o', ms=2.0)))
            if smooth:
                ax.plot(DECILES[1:-1], v[1:-1], 'o', ms=1.8, mfc=colour, mec='white', mew=.25, alpha=.65 * alpha, zorder=5)
            sig = p < .05
            ax.plot([N_DEC], [v[-1]], 'o', ms=3.0, mfc=colour if sig else 'white', mec='white' if sig else colour, mew=.6, alpha=alpha, zorder=6)
            text = f'{w} y {signed(v[-1])}' + (stars(p) or ' n.s.') if star_labels else f'{w} y  {signed(v[-1])}'
            ends.append((v[-1], text, colour, max(alpha, .6)))
            seen.append(v)
    if axis['beside'] is not None:                                     # the range of the row this one is set beside
        ref = axis['beside'][axis['beside'].panel == panel]
        seen += [ref.change.to_numpy(float)] + [ref.loc[ref.window == WINDOW, c].to_numpy(float) for c in ('ci_low', 'ci_high')]
    lo, hi = min(a.min() for a in seen), max(a.max() for a in seen)
    lo, hi = lo - .04 * (hi - lo), hi + .04 * (hi - lo)
    if star_labels:                                                    # a main figure's narrower panel: the upper name above the lines
        hi += .10 * (hi - lo)
    ax.set_ylim(lo, hi)
    gap = 2.35 / WIN_AXES_H * (hi - lo)                                # two labels at least 2.35 mm apart
    for (y0, text, colour, alpha), y in zip(ends, stack_labels([e[0] for e in ends], gap)):
        ax.plot([beyond(.3, reach), beyond(.85, reach)], [y0, y], color=colour, alpha=alpha, lw=.4, clip_on=False, zorder=2)
        ax.text(beyond(1.0, reach), y, text, color=colour, alpha=alpha, ha='left', va='center', fontsize=ROW_TYPE['small'], clip_on=False)
    # the documents' names, each in the corner on the side to which its five-year line runs
    up = max(last, key=last.get)
    for doc, (label, colour) in DOCUMENTS.items():
        ax.text(.05, .965 if doc == up else .035, axis['names'].get(doc, label), transform=ax.transAxes, color=colour, fontweight='bold',
                fontsize=ROW_TYPE['annot'], ha='left', va='top' if doc == up else 'bottom')
    ax.yaxis.set_major_locator(MultipleLocator(2 if hi - lo > 5 else 1))
    row_axis(ax, ylabel, axis['xlabel'])


def draw_row(panels, notes, smooth, axis, beside=(), main=False):
    """A row of panels (four, or fewer and wider); returns the figure. panels: (letter, title, subtitle, kind, what). kind
    'change': what = (the panel of the lines, the y label), drawn on the three windows; kind 'ratio': what = a table of
    ratios to decile 1, whose top 25, 10, 5 and 1% are drawn. The ratio panels share their y axis, which also covers the
    tables of `beside` (those of the row this one is set beside). notes: the line under each panel, by letter. axis: as in
    win_change. main: the version for a main figure, without the notes and the footer (its caption carries them), with the
    stars of each line's test of decile 10 against decile 1 at the line's end ('n.s.' and an open marker when P >= 0.05)
    and wider right margins for them."""
    row_style()
    tables = {letter_: what[what.measure.isin(ROW_SHADE)] for letter_, _, _, kind, what in panels if kind == 'ratio'}
    span = list(tables.values()) + [t[t.measure.isin(ROW_SHADE)] for t in beside]
    lo = min(t.ratio.min() for t in span) * .93
    hi = max(t.ratio.max() for t in span) * 1.07
    ticks = [t for t in (.4, .5, .6, .7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5) if lo <= t <= hi]
    # the axes' width: the four-panel row's, or what the row's width leaves to another number of panels (the marks beside a
    # wider axis keep their distance in mm: reach)
    last = WIN_LAST[panels[-1][3]] + (.6 if main else 0)               # (a main figure: its starred labels end inside the figure)
    right, note_h = (WIN_RIGHT_MAIN, WIN_NOTE_MAIN) if main else (WIN_RIGHT, WIN_NOTE)
    height = WIN_H - WIN_NOTE + WIN_NOTE_MAIN if main else WIN_H
    margins = sum(WIN_LEFT[kind] + right[kind] for _, _, _, kind, _ in panels) + last
    axes_w = WIN_AXES_W if len(panels) == 4 and not last and not main else (ROW_W - margins) / len(panels)
    reach = WIN_AXES_W / axes_w
    fig = plt.figure(figsize=(ROW_W * MM, height * MM))
    x0 = 0.0
    for letter_, title, subtitle, kind, what in panels:
        ax = fig.add_axes([(x0 + WIN_LEFT[kind]) / ROW_W, (note_h + WIN_XBAND) / height, axes_w / ROW_W, WIN_AXES_H / height])
        if kind == 'change':
            win_change(ax, what[0], what[1], smooth, axis, reach, star_labels=main)
        else:
            row_ratio(ax, tables[letter_], (lo, hi), ticks, smooth, ylabel='Probability relative to decile 1', by=axis['by'],
                      xlabel=axis['xlabel'], reach=reach, star_labels=main)
        if not main:
            fig.text((x0 + 1.2) / ROW_W, (WIN_NOTE - 1.0) / WIN_H, notes[letter_], fontsize=ROW_TYPE['small'], color=INK, ha='left', va='top',
                     linespacing=1.15)
        fig.text((x0 + .4) / ROW_W, (height - 3.3) / height, letter_, fontsize=ROW_TYPE['letter'], fontweight='bold', va='center', ha='left')
        fig.text((x0 + 5.0) / ROW_W, (height - 3.3) / height, title, fontsize=ROW_TYPE['title'], fontweight='bold', va='center', ha='left')
        fig.text((x0 + 5.0) / ROW_W, (height - 6.6) / height, subtitle, fontsize=ROW_TYPE['annot'], va='center', ha='left')
        x0 += WIN_LEFT[kind] + axes_w + right[kind]
    assert abs(x0 + last - ROW_W) < 1e-6, 'the cells do not fill the row'
    if not main:
        foot = (f"{axis['who']}; {axis['pairs']:,} pairs on the five-year window; filled end markers: P < 0.05"
                + ('; dots: the estimates by decile' if smooth else ''))
        fig.text((ROW_W - 1.0) / ROW_W, .8 / WIN_H, foot, fontsize=ROW_TYPE['small'], color=GRAY, ha='right', va='bottom')
    return fig


def tops_drawn(*tables):
    """The thresholds that can be drawn from tables of tops: those whose group holds at least MIN_TOP_RATE % of the pairs in
    every decile, for both documents and in every table given. In the tables of this folder the smallest such group holds
    1.08% of the pairs of a decile, so the four thresholds are drawn in every figure."""
    low = pd.concat([t[t.measure.isin(ROW_SHADE)] for t in tables]).groupby('measure')['level'].min()
    return [m for m in ROW_SHADE if low.get(m, 0.0) >= MIN_TOP_RATE]


def top_words(names):
    """'25, 10, 5 or 1%' for the thresholds named 'Top 25%', ..."""
    n = [m.split()[1].rstrip('%') for m in names]
    return (', '.join(n[:-1]) + ' or ' + n[-1] if len(n) > 1 else n[0]) + '%'


def grid_geometry(panels, extra_right=0.0):
    """The cells of the four panels of a main row set in two rows of two, each as draw_row(main=True) sets it in the row
    (mm): the row's first two cells over its last two. extra_right: mm added to the right margin of every panel."""
    last = WIN_LAST[panels[-1][3]] + .6                                # as in draw_row(main=True)
    margins = sum(WIN_LEFT[kind] + WIN_RIGHT_MAIN[kind] for _, _, _, kind, _ in panels) + last
    axes_w = (ROW_W - margins) / len(panels)                           # the axes width of the row's panels
    row_h = WIN_H - WIN_NOTE + WIN_NOTE_MAIN                           # the row's height
    cells = [WIN_LEFT[kind] + axes_w + WIN_RIGHT_MAIN[kind] + extra_right for _, _, _, kind, _ in panels[:2]]
    return dict(axes_w=axes_w, reach=WIN_AXES_W / axes_w, row_h=row_h, cells=cells, width=sum(cells) + last, height=2 * row_h)


def grid_panels(fig, panels, smooth, axis, beside=(), extra_right=0.0, origin=(0.0, 0.0), size=None, emphasis=None):
    """Draw the four panels in two rows of two into `fig`, each panel exactly as draw_row(main=True) draws it in the row:
    the same axes (the row's width and height), margins, names, marks and type. The two ratio panels (the right column)
    share their y axis, which also covers the tables of `beside`. origin: the lower left corner of the four panels in the
    figure (mm); size: the figure's width and height in mm (those of the four panels alone when not given). emphasis: the
    cutoff that the ratio panels bring forward (`top_panel`); the cutoffs are graded in shade when it is not given."""
    g = grid_geometry(panels, extra_right)
    (ox, oy), (width, height) = origin, size or (g['width'], g['height'])
    tables = {letter_: what[what.measure.isin(ROW_SHADE)] for letter_, _, _, kind, what in panels if kind == 'ratio'}
    span = list(tables.values()) + [t[t.measure.isin(ROW_SHADE)] for t in beside]
    lo, hi = min(t.ratio.min() for t in span) * .93, max(t.ratio.max() for t in span) * 1.07
    ticks = [t for t in (.4, .5, .6, .7, .8, .9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5) if lo <= t <= hi]
    for k, (letter_, title, subtitle, kind, what) in enumerate(panels):
        x0, y0 = ox + sum(g['cells'][:k % 2]), oy + g['height'] - (k // 2 + 1) * g['row_h']     # the panel's cell: left edge, bottom
        ax = fig.add_axes([(x0 + WIN_LEFT[kind]) / width, (y0 + WIN_NOTE_MAIN + WIN_XBAND) / height, g['axes_w'] / width, WIN_AXES_H / height])
        if kind == 'change':
            win_change(ax, what[0], what[1], smooth, axis, g['reach'], star_labels=True)
        elif emphasis is not None:
            top_panel(ax, tables[letter_], (lo, hi), ticks, emphasis, reach=g['reach'], by=axis['by'], xlabel=axis['xlabel'])
        else:
            row_ratio(ax, tables[letter_], (lo, hi), ticks, smooth, ylabel='Probability relative to decile 1', by=axis['by'],
                      xlabel=axis['xlabel'], reach=g['reach'], star_labels=True)
        fig.text((x0 + .4) / width, (y0 + g['row_h'] - 3.3) / height, letter_, fontsize=ROW_TYPE['letter'], fontweight='bold', va='center', ha='left')
        fig.text((x0 + 5.0) / width, (y0 + g['row_h'] - 3.3) / height, title, fontsize=ROW_TYPE['title'], fontweight='bold', va='center', ha='left')
        fig.text((x0 + 5.0) / width, (y0 + g['row_h'] - 6.6) / height, subtitle, fontsize=ROW_TYPE['annot'], va='center', ha='left')
    return g


EMPHASIS_STYLE = dict(lw=1.6, alpha=1.0)              # the line of the cutoff brought forward
OTHER_STYLE = dict(lw=.8, alpha=.5)                   # the lines of the other cutoffs
MAIN_HEADS = [('Rank by total citations', 'Mean percentile at 3, 5 and 10 years'), ('Top 5% in total citations', '5 years, other cutoffs in lighter lines'),
              ('Rank by Foundation citations', 'Mean percentile at 3, 5 and 10 years'), ('Top 5% in Foundation citations', '5 years, other cutoffs in lighter lines')]


def top_panel(ax, table, ylim, ticks, emphasis, reach=1.0, by=X, xlabel='Paper improbability decile', ylabel='Probability relative to decile 1'):
    """A ratio panel with one cutoff brought forward: the probability of a top 25, 10, 5 or 1% value as a ratio to decile 1 on
    a logarithmic axis, the cutoff `emphasis` heavy and named in bold, the others lighter; each name with the stars of its
    ratio at decile 10 against decile 1 ('n.s.' and an open marker when P >= 0.05). The lines are smoothing splines and
    the dots are the estimates."""
    ax.axhline(1, color=GRAY, lw=ROW_LW['ref'], zorder=1)
    ends = []
    for doc, (label, colour) in DOCUMENTS.items():
        for name in ROW_SHADE:
            rows = table[(table.measure == name) & (table.document == doc)].sort_values(by)
            if not len(rows):                                          # a threshold the table leaves out
                continue
            r, heavy = rows.ratio.to_numpy(float), name == emphasis
            style = EMPHASIS_STYLE if heavy else OTHER_STYLE
            end = row_line(ax, r, True, log=True, color=colour, zorder=4 if heavy else 3, **style)
            ax.plot(DECILES[1:], r[1:], 'o', ms=1.9 if heavy else 1.5, mfc=colour, mec='white', mew=.25, alpha=.65 * style['alpha'], zorder=5 if heavy else 4)
            last = rows.iloc[-1]                                       # the ratio at decile 10 against 1 (delta-method standard error)
            p_end = float(2 * norm.sf(abs(last.ratio - 1) / last.se)) if last.se > 0 else np.nan
            if not p_end < .05:                                        # an open marker where the ratio does not differ from 1
                ax.plot([N_DEC], [r[-1]], 'o', ms=2.4, mfc='white', mec=colour, mew=.5, alpha=max(style['alpha'], .6), zorder=6)
            ends.append((np.log(end), name.lower() + (stars(p_end) or ' n.s.'), colour, 1.0 if heavy else .6, heavy))
    ax.set_yscale('log')
    ax.set_ylim(*ylim)
    gap = 2.35 / ROW_AXES_H * np.log(ylim[1] / ylim[0])                 # two labels at least 2.35 mm apart, in natural logs
    for (y0, name, colour, alpha, heavy), y in zip(ends, stack_labels([e[0] for e in ends], gap)):
        ax.plot([beyond(.3, reach), beyond(.85, reach)], [np.exp(y0), np.exp(y)], color=colour, alpha=alpha, lw=.4, clip_on=False, zorder=2)
        ax.text(beyond(1.0, reach), np.exp(y), name, color=colour, alpha=alpha, ha='left', va='center', fontsize=ROW_TYPE['small'],
                fontweight='bold' if heavy else 'normal', clip_on=False)
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_yticklabels([f'×{t:g}' for t in ticks])
    row_axis(ax, ylabel, xlabel)


def main_panels(letters, tops, foundation='foundation citations', title='Foundation citations'):
    """The four panels of Figure 1 D to G: citations and the Foundation citations, each by mean rank on three windows and at
    the top on the five-year window. tops: the tidy table of tops along the improbability the panels run along."""
    a, b, c, d = letters
    return [(a, 'Citations', 'Mean rank', 'change', ('citations', MAIN_YLABEL)), (b, 'Citations', 'Top of the distribution', 'ratio', tops_of(tops, 'citations')),
            (c, title, 'Mean rank', 'change', (foundation, MAIN_YLABEL)), (d, title, 'Top of the distribution', 'ratio', tops_of(tops, foundation))]


def figure1_panels(tops):
    """The four panels of Figure 1 D to G under the names the figure gives them (MAIN_HEADS): the rank by total citations and
    by Foundation citations, and the top of each distribution."""
    return [(letter_, title, subtitle, kind, what)
            for (letter_, _, _, kind, what), (title, subtitle) in zip(main_panels('DEFG', tops), MAIN_HEADS)]


def grid_figure(panels, axis, smooth=True, beside=(), extra_right=0.0):
    """Four panels in two rows of two as a figure of their own."""
    row_style()
    g = grid_geometry(panels, extra_right)
    fig = plt.figure(figsize=(g['width'] * MM, g['height'] * MM))
    grid_panels(fig, panels, smooth, axis, beside, extra_right)
    return fig
