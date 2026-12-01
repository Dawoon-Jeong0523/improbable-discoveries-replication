"""Robustness of the main results (Supplementary sections S10.3 to S10.8).

The figures of these subsections: the mirrored panels of Figure 3C,D with a hit probability as the outcome (`hit_probability`);
the patent-side results on citations among granted patents only (`grant_citations`, `grant_citations_examiner_windows`);
Figure 3C,D with each half on the largest sample of its side (`side_samples`);
how much of a citation window is observed for the recent filing cohorts and what the missing part does to the estimates
(`windows_observed`, `windows_truncation`); and the patent-side estimates of the main figures on the filing cohorts with
complete windows (`complete_windows`). Each of these functions takes the tables of `data/si/s10_robustness` that its figure
draws and returns the figure at its printed size. `with_stars` writes estimates as the tables of the section print them.
The tables name a figure with its panel letters in lower case ('Figure 3c,d'); the figures letter their panels in capitals.
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from . import stats
from .figure3 import MIRROR_ARROW, MIRROR_LABEL_MM, MIRROR_SPLIT, MIRROR_TITLE, SIDE_NAME, smooth_curve, stack_labels
from .style import (CITATION_TYPE, CITING_PAPERS, DASH, FULL_WIDTH, GRAY, GRID, INK, LW, MS, PAPER, PATENT, TYPE, ax_at, canvas, cell, letter,
                    mm_canvas, mm_to_data, open_axes, print_style, size_mm, text_width_mm)

N_DEC, ALPHA = 10, 0.05                 # deciles of improbability; the level of the tests
SIDES = ('paper', 'patent')
GROUPS = ['PPP patents', 'non-PPP patents citing papers', 'other patents']

# the citation windows on the filing clock (the functions at the end of the module check these years against their tables)
YEARS = (1980, 2020)                    # the filing years of the main analysis
OBS_END = 2025                          # the last observed citing year
COMPLETE_SHARE = 0.95                   # a citing year is complete when 95% of a filing cohort has been granted
H, H20 = 5, 20                          # the windows of Figures 2-4 and of Figure S12, in years
Y5, Y20 = 2013, 1998                    # the last filing cohorts with a complete five-year and twenty-year window
BASE = (2004, 2013)                     # the complete cohorts that are cut to shorter records
PATHS20 = (1990, 1998)                  # the complete cohorts that give the age profile of the twenty-year citers
CODED_FROM = 2001                       # Figure 4I: the first filing cohort of the analysis of examiner-added citations
WINDOW_TYPE_COLORS = {'F': '#09711B', 'E': '#C99A00', 'G': '#6C2C96'}     # the citation types in the figures on the windows
LAST_GRANT = {5: 2020, 10: 2015}        # the last grant cohorts with a closed five-year and ten-year window on the grant clock

# the samples of the two citation records, by the short names the panels use
RECORD_SAMPLE = {'manuscript': 'main record, all cohorts', 'complete': 'main record, complete windows', 'same': 'granted citations, same patents or pairs',
                 'long': 'granted citations, long range', 'late_g': 'granted citations, filed 2014-2020'}
COHORT_SAMPLE = {'all': 'all cohorts', 'complete': 'complete windows'}
EXAMINER_MEASURES = ['examiner-added citations per patent', 'examiner-added share of citations (%)']
HIT_TYPES = [('Citations', 'citations'), ('Foundation', 'foundation'), ('Extension', 'extension'), ('Generalization', 'generalization')]
HIT_NOTE = 'Hit: the top 5% of the cohort cell (citations: of every work of the field and year). In brackets: the hit rate at decile 1.'

# Figure 3C,D on the largest sample of each side: the samples of the three rows
COMMON = 'common sample'
BIG = {'manuscript record': 'largest sample, main record', 'granted citations': 'largest sample, granted citations'}

# the tables the panels read (set by the functions at the end of the module)
HIT_LINES = HIT_TESTS = GRANT_PROFILES = GRANT_ESTIMATES = None
GRANT_LAGS = K_COMPLETE = FIVE_YEAR = TWENTY_YEAR = None
CUT_CONTRASTS = CUT_SLOPES = COHORT_CONTRASTS = COHORT_SLOPES = CUTOFF_CONTRASTS = CUTOFF_SLOPES = WINDOW_ESTIMATES = None
SIDE_LINES = SIDE_ENDS = None


def with_stars(estimate, p, decimals=2):
    """Estimates as the tables of the section print them: the sign, the rounded value and the stars of the P value
    (* P < 0.05, ** P < 0.01, *** P < 0.001). A value without a P value is a level and is written without a sign.
    `decimals` is one number, or one per estimate."""
    digits = [decimals] * len(estimate) if np.isscalar(decimals) else list(decimals)
    cells = ['' if pd.isna(v) else f'{v:.{d}f}' if pd.isna(q) else stats.signed(v, d) + stats.stars(q) for v, q, d in zip(estimate, p, digits)]
    return pd.Series(cells, index=estimate.index)


def side_by_side(table, value, rows=('figure', 'block', 'line'), columns='sample'):
    """One row per estimate and one column per sample (or per value of another column), with the column `value` in the
    cells; rows and columns keep the order they have in the table."""
    rows = list(rows)
    wide = table.pivot(index=rows, columns=columns, values=value)
    return wide.reindex(index=pd.MultiIndex.from_frame(table[rows].drop_duplicates()), columns=pd.Index(table[columns].unique(), name=columns))


# --- helpers of the panels -----------------------------------------------------------------------------------------------


def panel_title(c, s, x=11.5):
    """A panel's title at its top, beside the letter."""
    W, Hh = size_mm(c)
    mm_canvas(c).text(x, Hh - 1.2, s, fontsize=TYPE['title'], fontweight='bold', color=INK, va='top')


def shade_incomplete(ax, first, last, label=True):
    """The filing cohorts whose window is incomplete: a light band (and its label at the foot of the band)."""
    ax.axvspan(first - .5, last + .5, color='#f1f1f1', lw=0, zorder=0)
    if label:
        ax.text((first + last) / 2, .03, 'window\nincomplete', transform=ax.get_xaxis_transform(), fontsize=TYPE['small'], color=GRAY, ha='center',
                va='bottom', linespacing=1.0)


def granted_share(a):
    """The share of a filing cohort granted within a years (the last lag of the curve beyond it)."""
    return 0.0 if a < 0 else float(GRANT_LAGS.share.iloc[min(int(a), len(GRANT_LAGS) - 1)])


# --- S10.3: hit probability in place of the mean rank --------------------------------------------------------------------


def nice_step(top):
    """A tick step giving two to four ticks on either side of zero."""
    for s in (.5, 1, 2, 2.5, 5, 10, 20, 25, 50, 100):
        if top / s <= 4:
            return s
    return 100


def hit_lines(axis, prefix, relative):
    """The lines of c, d on hits: (name, colour, change from decile 1, P of decile 10 against 1, hit rate at decile 1)."""
    out = {}
    for side in SIDES:
        out[side] = []
        for (name, m), colr in zip(HIT_TYPES, (INK, CITATION_TYPE['F'][1], CITATION_TYPE['E'][1], CITATION_TYPE['G'][1])):
            col = f'{prefix}_{m}'
            y = HIT_LINES[(col, side)][axis]
            ch = 100 * (y - y[0]) / y[0] if relative else 100 * (y - y[0])
            out[side].append((name, colr, ch, float(HIT_TESTS.loc[(col, side, axis), 'p']), 100 * y[0]))
    return out


def hit_mirror(c, axis, panel, prefix, relative, ylim, ylabel=True, left=8.5):
    """One mirrored panel on hits (the design of `figure3.draw_mirror`)."""
    W, H = size_mm(c)
    R, B, T = 1.5, 12.5, 12.0
    aw, ah = W - left - R, H - B - T
    span = N_DEC - 1
    unit = (aw - 2 * MIRROR_LABEL_MM) / (2 * span)
    xlim = span + MIRROR_LABEL_MM / unit
    ax = ax_at(c, left, B, aw, ah)
    ax.set_xlim(-xlim, xlim); ax.set_ylim(-ylim, ylim)
    step = nice_step(ylim)
    ticks_y = [v for v in np.arange(-np.floor(ylim / step) * step, ylim + 1e-9, step)]
    for v in ticks_y:
        if abs(v) > 1e-9:
            ax.plot([-span - .5, span + .5], [v, v], color=GRID, lw=LW['grid'], zorder=0)
    ax.plot([-span - .5, span + .5], [0, 0], color=GRAY, lw=LW['ref'], zorder=1)
    gap = mm_to_data(ax, dy_mm=4.9)
    dec = np.arange(1, N_DEC + 1)
    unit_txt = '%' if relative else ''
    for side, sign in (('paper', -1), ('patent', 1)):
        lines = hit_lines(axis, prefix, relative)[side]
        for (name, colr, vals, p, base), y in zip(lines, stack_labels([v[2][-1] for v in lines], gap)):
            gx, gy = smooth_curve(vals)
            ax.plot(sign * (gx - 1), gy, color=colr, lw=LW['data'], zorder=3)
            ax.plot(sign * (dec[1:-1] - 1), vals[1:-1], 'o', ms=1.7, mfc=colr, mec='white', mew=.3, alpha=.6, zorder=4)
            sig = p < ALPHA
            ax.plot([sign * span], [vals[-1]], 'o', ms=MS['data'], mfc=colr if sig else 'white', mec='white' if sig else colr,
                    mew=.7, zorder=5)
            ax.plot([sign * (span + .25), sign * (span + .8)], [vals[-1], y], color=colr, lw=.5, zorder=2)
            ax.text(sign * (span + .95), y, f"{name}\n{stats.signed(vals[-1], 0 if relative else 1)}{unit_txt}"
                    f"{stats.stars(p) if sig else ' n.s.'} ({base:.1f}%)", color=colr, fontsize=TYPE['small'], va='center',
                    ha='right' if sign < 0 else 'left', linespacing=1.0)
    tick = mm_to_data(ax, dx_mm=.7)
    ax.plot([0, 0], [-ylim, ylim], color=INK, lw=LW['axis'], zorder=2, solid_capstyle='butt')
    for v in ticks_y:
        ax.plot([-tick, tick], [v, v], color=INK, lw=LW['axis'], zorder=2)
        if abs(v) > 1e-9:
            ax.text(-1.7 * tick, v, stats.signed(v, 0 if step >= 1 else 1) + unit_txt, ha='right', va='center', fontsize=TYPE['small'],
                    zorder=7, bbox=dict(facecolor='white', edgecolor='none', pad=.3))
    ax.plot([0], [0], 'o', ms=MS['data'], mfc=GRAY, mec='white', mew=.5, zorder=6)
    ticks = list(range(-span, span + 1))
    ax.set_xticks(ticks, [str(abs(t) + 1) if abs(t) + 1 in (1, 5, 10) else '' for t in ticks])
    ax.tick_params(axis='x', length=1.6, pad=1.5)
    ax.set_yticks([])
    for s_ in ('top', 'right', 'left'):
        ax.spines[s_].set_visible(False)
    ax.spines['bottom'].set_bounds(-span - .5, span + .5)
    ax.patch.set_alpha(0)
    mm = mm_canvas(c)
    x0 = left + aw / 2
    for side, sign, colr in (('paper', -1, PAPER), ('patent', 1, PATENT)):
        mm.text(x0 + sign * (span / 2 + .5) * unit, B + ah + 1.0, SIDE_NAME[axis][side], ha='center', va='bottom',
                fontsize=TYPE['title'], fontweight='bold', color=colr)
        mm.annotate('', xy=(x0 + sign * span * unit, B - 6.3), xytext=(x0 + sign * 1.5 * unit, B - 6.3),
                    arrowprops=dict(arrowstyle='->', color=GRAY, lw=LW['arrow']))
        mm.text(x0 + sign * (span + 1.5) / 2 * unit, B - 7.3, MIRROR_ARROW[axis], ha='center', va='top', fontsize=TYPE['small'],
                color=GRAY)
    mm.text(x0, B - 3.6, 'decile', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
    if ylabel:
        text = ('Change in hit probability from\ndecile 1 (% of its rate)' if relative else
                'Change in hit probability from\ndecile 1 (percentage points)')
        mm.text(2.6, B + ah / 2, text, rotation=90, ha='center', va='center', fontsize=TYPE['label'], linespacing=1.1)
    mm.text(.2, H - 3.2, panel, fontsize=TYPE['letter'], fontweight='bold', va='center')
    mm.text(4.4, H - 3.2, MIRROR_TITLE[axis], fontsize=TYPE['title'], fontweight='bold', va='center', ha='left')
    return ax


# --- S10.5: citations among granted patents only -------------------------------------------------------------------------


OUTCOME_NAME = {'citations': 'Citations', 'foundation': 'Foundation', 'extension': 'Extension', 'generalization': 'Generalization'}


RECORD_MARKS = [('manuscript', INK, 'o', INK, 'Manuscript record'), ('complete', INK, 'o', 'white', 'Manuscript record,\ncomplete windows'),
         ('same', PATENT, 's', 'white', 'Granted citations,\nsame patents or pairs'), ('long', PATENT, 's', PATENT, 'Granted citations,\nlong range')]
RECORD_ROW_MM = 6.2                      # the height of a row of the forest panels


def forest_records(c, rows_, title, xlabel, x0):
    """Rows_: (label, {key: (b, se)}) or (header, None); one marker per sample with its 95% interval; returns the axes' bottom (mm)."""
    W, Hh = size_mm(c)
    n = len(rows_)
    y_bottom = Hh - 6.5 - n * RECORD_ROW_MM
    ax = ax_at(c, x0, y_bottom, W - x0 - 2.5, n * RECORD_ROW_MM)
    ax.set_ylim(n - .5, -.5)
    ax.axvline(0, color=GRAY, lw=LW['ref'], zorder=1)
    for i, (lab, vals) in enumerate(rows_):
        ax.text(-.03, i, lab, transform=ax.get_yaxis_transform(), ha='right', va='center', fontsize=TYPE['small'], color=INK,
                fontweight='bold' if vals is None else 'normal')
        if vals is None:
            continue
        for j, (key, colr, mk, mfc, _) in enumerate(RECORD_MARKS):
            b, se = vals[key]
            if pd.isna(b):
                continue
            y = i + (j - (len(RECORD_MARKS) - 1) / 2) * .21
            ax.plot([b - 1.96 * se, b + 1.96 * se], [y, y], color=colr, lw=LW['err'], zorder=3)
            ax.plot(b, y, mk, ms=2.6, mfc=mfc, mec=colr, mew=.7, zorder=4)
    ax.set_yticks([]); ax.spines['left'].set_visible(False)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.set_xlabel(xlabel, labelpad=1.5)
    open_axes(ax, grid='x')
    mm_canvas(c).text(5.0, Hh - 1.2, title, fontsize=TYPE['title'], fontweight='bold', color=INK, va='top')
    return y_bottom


def record_values(figure, contains):
    t = GRANT_ESTIMATES[GRANT_ESTIMATES.figure.eq(figure) & GRANT_ESTIMATES.result.str.contains(contains, regex=False)]
    return [{k: (r[f'{k}_estimate'], r[f'{k}_se']) for k, *_ in RECORD_MARKS} for _, r in t.iterrows()]


def draw_grant_citations():
    """Panels A-G on the tables set by `grant_citations`."""
    PROF_SERIES = [(RECORD_SAMPLE['manuscript'], INK, '-', 'o', f'Manuscript record: filing clock, grant and application citations (filed {YEARS[0]}–{YEARS[1]})'),
                   (RECORD_SAMPLE['complete'], INK, DASH, 'o', f'of which complete windows (filed {YEARS[0]}–{Y5})'),
                   (RECORD_SAMPLE['long'], PATENT, '-', 's', f'Granted citations only, grant clock (granted 1980–{LAST_GRANT[5]})'),
                   (RECORD_SAMPLE['late_g'], PATENT, DASH, 's', f'of which filed {Y5 + 1}–{YEARS[1]}')]
    TITLES = {'citations': 'Citations (C5)', 'foundation': 'Foundation (F5)', 'extension': 'Extension (E5)', 'generalization': 'Generalization (G5)'}
    TOP, KEY, BOTTOM = 50, 9, 80
    fig = canvas(180, TOP + KEY + BOTTOM)
    for i, m in enumerate(OUTCOME_NAME):
        c_ = cell(fig, i * 45, 0, 45, TOP)
        ax = ax_at(c_, 12.0, 9.0, 45 - 12.0 - 1.5, TOP - 9.0 - 6.5)
        for v, colr, ls, mk, _ in PROF_SERIES:
            d = GRANT_PROFILES[GRANT_PROFILES.version.eq(v) & GRANT_PROFILES.section.eq('all') & GRANT_PROFILES.measure.eq(m)].sort_values('decile')
            y = 100 * (d['mean'] - d['mean'].mean())
            ax.fill_between(d.decile, y - 196 * d.se, y + 196 * d.se, color=colr, alpha=.12, lw=0)
            ax.plot(d.decile, y, ls=ls, marker=mk, ms=MS['small'], lw=LW['data'], color=colr, mfc=colr if ls == '-' else 'white', mew=.6)
        ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
        ax.set_xlim(.6, 10.4); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.set_xlabel('Patent improbability decile', labelpad=1.5)
        if i == 0:
            ax.set_ylabel('Mean percentile, centred (points)')
        open_axes(ax, grid='y')
        mm_canvas(c_).text(12.0, TOP - 1.2, TITLES[m], fontsize=TYPE['title'], fontweight='bold', color=INK, va='top')
        letter(c_, 'ABCD'[i])
    # the key of a-d
    key = cell(fig, 0, TOP, 180, KEY)
    mk_ = mm_canvas(key)
    x, y = 12.0, 6.6
    for k, (v, colr, ls, mk, lab) in enumerate(PROF_SERIES):
        mk_.plot([x, x + 6], [y, y], color=colr, lw=LW['data'], ls=ls)
        mk_.plot(x + 3, y, mk, ms=MS['small'], color=colr, mfc=colr if ls == '-' else 'white', mew=.6)
        mk_.text(x + 7.2, y, lab, fontsize=TYPE['small'], color=INK, va='center')
        x, y = (12.0, 2.6) if k == 1 else (x + 7.2 + text_width_mm(key, lab, TYPE['small']) + 6.0, y)      # two series a row
    mk_.text(x, y, 'bands, 95% intervals', fontsize=TYPE['small'], color=GRAY, va='center')
    # e-g: the contrasts
    names4 = list(OUTCOME_NAME.values())
    c_ = cell(fig, 0, TOP + KEY, 52, BOTTOM)
    yb = forest_records(c_, [(n_, v_) for n_, v_ in zip(names4, record_values('Figure 2g-j', 'patents, '))], 'Figure 2G–J: patents', 'Deciles 8–10 minus 1–3\n(points)', 24.0)
    letter(c_, 'E')
    mk_ = mm_canvas(c_)
    y = yb - 13.0
    for key_, colr, mk, mfc, lab in RECORD_MARKS:
        mk_.plot([8.0, 14.0], [y, y], color=colr, lw=LW['err'])
        mk_.plot(11.0, y, mk, ms=2.6, mfc=mfc, mec=colr, mew=.7)
        mk_.text(16.0, y, lab, fontsize=TYPE['small'], color=INK, va='center', linespacing=1.0)
        y -= 5.6 if '\n' in lab else 4.2
    mk_.text(8.0, y + .6, 'bars, 95% intervals (panels E–G)', fontsize=TYPE['small'], color=GRAY, va='center')
    for k_, x_, side, title in (('F', 52, 'patent', "Figure 3C,D: the patent's outcomes"), ('G', 116, 'paper', "Figure 3C,D: the paper's outcomes")):
        c_ = cell(fig, x_, TOP + KEY, 64, BOTTOM)
        rows_ = []
        for axis in ('paper', 'patent'):
            rows_.append((f'Along {axis} improbability', None))
            rows_ += [(n_, v_) for n_, v_ in zip(names4, record_values('Figure 3c,d', f"along {axis} improbability, the {side}'s"))]
        forest_records(c_, rows_, title, 'Decile 10 minus decile 1 (points)', 27.0)
        letter(c_, k_)
    return fig


EXAMINER_SERIES = [('PPP patents', 'PPP patents', PATENT, 'o', 'PPP'), ('non-PPP patents citing papers', 'Non-PPP patents citing papers', CITING_PAPERS, 'D', 'Citing papers'),
             ('other patents', 'Other patents', GRAY, 's', 'Other')]
EXAMINER_WINDOWS = [('5 y', '-'), ('10 y', DASH)]


def examiner_panel(c, D, S_, ylabel, unit, legend):
    """One measure on both windows: its mean per decile of the patent's own improbability by group, 5 years solid, 10 years dashed,
    bands 95 %; the per-SD slopes of the pooled model as a table."""
    W, Hh = size_mm(c)
    ax = ax_at(c, 11.5, 9.0, W - 11.5 - 1.5, Hh - 9.0 - 2.5)
    for w_, ls in EXAMINER_WINDOWS:
        for g_, lab, colr, mk, _ in EXAMINER_SERIES:
            d = D[(D.window == w_) & (D.group == g_)].sort_values('decile')
            ax.fill_between(d.decile, d['mean'] - 1.96 * d.se, d['mean'] + 1.96 * d.se, color=colr, alpha=.10, lw=0)
            ax.plot(d.decile, d['mean'], ls=ls, marker=mk, ms=MS['small'], lw=LW['data'], color=colr, mfc=colr if ls == '-' else 'white', mew=.6)
    lo, hi = float((D['mean'] - 1.96 * D.se).min()), float((D['mean'] + 1.96 * D.se).max())
    rows_c = [(g_, short, colr) for g_, _, colr, _, short in EXAMINER_SERIES]
    room_top, room_bottom = (2.9 * len(rows_c) + 1.2 if legend else 1.5), 2.7 * (len(rows_c) + 2) + .6
    per_mm = (hi - lo) / (Hh - 9.0 - 2.5 - room_top - room_bottom)
    ax.set_ylim(lo - room_bottom * per_mm, hi + room_top * per_mm)
    ax.set_xlim(.6, 10.4); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    ax.set_yticks([v for v in MaxNLocator(nbins=5).tick_values(lo, hi) if lo - 2 * per_mm <= v <= hi + 2 * per_mm])      # the lines' range only
    ax.set_xlabel('Patent improbability decile', labelpad=1.5)
    ax.set_ylabel(ylabel)
    open_axes(ax, grid='y')
    if legend:
        handles = [Line2D([], [], color=colr, lw=LW['data'], marker=mk, ms=MS['small'], label=lab) for _, lab, colr, mk, _ in EXAMINER_SERIES]
        ax.legend(handles=handles, loc='upper left', ncol=1, handlelength=2.0, borderaxespad=.1, fontsize=TYPE['small'])
    sl = {w_: S_[S_.window == w_].set_index('term') for w_, _ in EXAMINER_WINDOWS}
    mm = mm_canvas(c)
    x_r = [W - 17.0, W - 2.5]
    x_l = x_r[0] - 12.5 - max(text_width_mm(c, short, TYPE['small'], 'bold') for _, short, _ in rows_c)
    y0 = 9.0 + .8 + 2.7 * len(rows_c)
    mm.text(x_l, y0 + 2.7, f'Per SD of improbability, within cell ({unit})', fontsize=TYPE['small'], color=INK, va='bottom')
    for x_, (w_, ls) in zip(x_r, EXAMINER_WINDOWS):
        mm.text(x_, y0 + .1, w_.replace(' y', '-year'), fontsize=TYPE['small'], color=INK, ha='right', va='bottom')
        x_line = x_ - text_width_mm(c, w_.replace(' y', '-year'), TYPE['small']) - 1.0
        mm.plot([x_line - 4.2, x_line], [y0 + 1.1, y0 + 1.1], color=INK, lw=LW['data'], ls=ls)
    for i, (g_, short, colr) in enumerate(rows_c):
        y = y0 - 2.7 * (i + .5)
        mm.text(x_l, y, short, fontsize=TYPE['small'], color=colr, va='center', fontweight='bold')
        for x_, (w_, _) in zip(x_r, EXAMINER_WINDOWS):
            r = sl[w_].loc[g_]
            mm.text(x_, y, f"{stats.signed(r['b'], 2)}{stats.stars(r['p'])}", fontsize=TYPE['small'], color=INK, ha='right', va='center')


# --- S10.6: Figure 3C,D on the largest sample of each side ---------------------------------------------------------------


TYPE_OUTCOMES = ['foundation', 'extension', 'generalization']


SIDE_TITLE = {'paper': 'Along paper improbability (as Figure 3C)', 'patent': 'Along patent improbability (as Figure 3D)'}
SIDE_TYPES = [('C', 'Citations', INK, 'citations'), ('F', *CITATION_TYPE['F'], 'foundation'), ('E', *CITATION_TYPE['E'], 'extension'), ('G', *CITATION_TYPE['G'], 'generalization')]
SIDE_ROWS = [   # the row's name, what it is, and the sample each half is taken from
    ('The common sample of Figure 3:', 'every outcome of both documents observed', {'paper': COMMON, 'patent': COMMON}),
    ('Each side on its largest sample:', "the manuscript's record (filing clock, citations of granted patents and of pre-grant publications)",
     {'paper': BIG['manuscript record'], 'patent': BIG['manuscript record']}),
    ('Each side on its largest sample:', "the patent's outcomes on citations among granted patents only (grant clock); the paper's half as above",
     {'paper': BIG['manuscript record'], 'patent': BIG['granted citations']}),
]
SIDE_LABEL_MM = 14.5             # room for the end labels beyond decile 10, each side
ROW_HEAD, ROW_AX, ROW_TICK, ROW_GAP = 8.4, 25.0, 3.2, 2.8     # a row in mm: its two head lines, the axes, the decile labels; the gap below
M_TOP, M_BOTTOM, M_LEFT, M_RIGHT, COL_GAP = 14.5, 8.6, 6.0, 1.5, 4.0
ARROW_LW = 0.8


def half_lines(version, side, axis):
    """One half of a mirrored panel: (letter, colour, change from decile 1 at deciles 1..10 in percentile points, P of
    decile 10 against decile 1) for the four lines of one document on one sample."""
    out = []
    for m, _, colr, col in SIDE_TYPES:
        vals = 100 * np.asarray(SIDE_LINES[version][(col, side)][axis], float)
        out.append((m, colr, vals - vals[0], float(SIDE_ENDS.loc[(version, side, axis, col), 'p'])))
    return out


def half_size(version, side):
    """The sample of one half in words: the pairs behind its citation line and, when they differ, behind its citation-type lines."""
    n_c = int(SIDE_ENDS.loc[(version, side, 'paper', 'citations'), 'n'])
    n_t = {int(SIDE_ENDS.loc[(version, side, 'paper', c), 'n']) for c in TYPE_OUTCOMES}
    assert len(n_t) == 1
    n_t = n_t.pop()
    return f'{n_c:,} pairs' if n_c == n_t else f'{n_c:,} pairs; F, E, G: {n_t:,}'


def side_mirror(fig, mm, x, y, w, versions, axis, ylim, last):
    """One mirrored panel (the design of `figure3.draw_mirror`, smaller), its axes x, y mm from the figure's lower left and
    w x ROW_AX mm: the lines along one improbability as smoothed curves from a shared origin (decile 1) in the middle, the paper's
    ranks on the left half and the patent's on the right, each from its own sample; the estimates as dots, and at the outer
    ends each line's change at decile 10 with the stars of its test (filled end marker: P < 0.05). last: the bottom row."""
    span = N_DEC - 1
    unit = (w - 2 * SIDE_LABEL_MM) / (2 * span)                  # mm per decile
    xlim = span + SIDE_LABEL_MM / unit
    ax = ax_at(fig, x, y, w, ROW_AX)
    ax.set_xlim(-xlim, xlim); ax.set_ylim(-ylim, ylim)
    even = [v for v in range(-int(ylim), int(ylim) + 1) if v % 2 == 0]
    for v in even:
        if v:
            ax.plot([-span - .5, span + .5], [v, v], color=GRID, lw=LW['grid'], zorder=0)
    ax.plot([-span - .5, span + .5], [0, 0], color=GRAY, lw=LW['ref'], zorder=1)
    gap = mm_to_data(ax, dy_mm=2.55)                               # one text line of an end label
    dec = np.arange(1, N_DEC + 1)
    for side, sign in (('paper', -1), ('patent', 1)):
        lines = half_lines(versions[side], side, axis)
        ends = [vals[-1] for _, _, vals, _ in lines]
        for (m, colr, vals, p), yl in zip(lines, stack_labels(ends, gap)):
            gx, gy = smooth_curve(vals)
            ax.plot(sign * (gx - 1), gy, color=colr, lw=LW['data'], zorder=3)
            ax.plot(sign * (dec[1:-1] - 1), vals[1:-1], 'o', ms=1.5, mfc=colr, mec='white', mew=.3, alpha=.6, zorder=4)
            sig = p < ALPHA
            ax.plot([sign * span], [vals[-1]], 'o', ms=MS['data'] - .4, mfc=colr if sig else 'white', mec='white' if sig else colr,
                    mew=.7, zorder=5)
            ax.plot([sign * (span + .28), sign * (span + .85)], [vals[-1], yl], color=colr, lw=.5, zorder=2)
            ax.text(sign * (span + 1.0), yl, f"{m} {stats.signed(vals[-1])}{stats.stars_ns(p)}", color=colr, fontsize=TYPE['small'], va='center',
                    ha='right' if sign < 0 else 'left')
        # the half's sample, above the axes on the half's side of the middle
        mm.text(x + w / 2 + sign * 1.6, y + ROW_AX + 1.0, half_size(versions[side], side), ha='right' if sign < 0 else 'left', va='bottom',
                fontsize=TYPE['small'], color=GRAY)
    # the y axis at the shared origin: ticks across it, their labels on its left (not at 0, where every line starts)
    tick = mm_to_data(ax, dx_mm=.7)
    ax.plot([0, 0], [-ylim, ylim], color=INK, lw=LW['axis'], zorder=2, solid_capstyle='butt')
    for v in even:
        ax.plot([-tick, tick], [v, v], color=INK, lw=LW['axis'], zorder=2)
        if v:
            ax.text(-1.7 * tick, v, stats.signed(v, 0), ha='right', va='center', fontsize=TYPE['small'] - .5, zorder=7,
                    bbox=dict(facecolor='white', edgecolor='none', pad=.25))
    ax.plot([0], [0], 'o', ms=MS['data'] - .4, mfc=GRAY, mec='white', mew=.5, zorder=6)
    ticks = list(range(-span, span + 1))
    ax.set_xticks(ticks, [str(abs(t) + 1) if abs(t) + 1 in (1, 5, 10) else '' for t in ticks])
    ax.tick_params(axis='x', length=1.4, pad=1.2, labelsize=TYPE['small'])
    ax.set_yticks([])
    for s_ in ('top', 'right', 'left'):
        ax.spines[s_].set_visible(False)
    ax.spines['bottom'].set_bounds(-span - .5, span + .5)
    ax.patch.set_alpha(0)
    if last:                       # the arrows of rising improbability under the bottom row
        x0 = x + w / 2
        for sign in (-1, 1):
            mm.annotate('', xy=(x0 + sign * span * unit, y - 5.0), xytext=(x0 + sign * 1.5 * unit, y - 5.0),
                        arrowprops=dict(arrowstyle='->', color=GRAY, lw=ARROW_LW))
            mm.text(x0 + sign * (span + 1.5) / 2 * unit, y - 5.9, MIRROR_ARROW[axis], ha='center', va='top', fontsize=TYPE['small'],
                    color=GRAY)
        mm.text(x0, y - 4.6, 'decile', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
    return ax


def draw_side_samples():
    """The three rows of mirrored panels on the tables set by `side_samples`."""
    top_ = max(float(np.abs(vals).max()) for _, _, vs in SIDE_ROWS for side in SIDES for axis in ('paper', 'patent')
               for _, _, vals, _ in half_lines(vs[side], side, axis))
    YLIM = float(np.ceil(1.12 * top_ * 2) / 2)                        # the same ordinate in every panel
    row_h = ROW_HEAD + ROW_AX + ROW_TICK + ROW_GAP
    H_FIG = M_TOP + len(SIDE_ROWS) * row_h - ROW_GAP + M_BOTTOM
    PW = (FULL_WIDTH - M_LEFT - M_RIGHT - COL_GAP) / 2
    fig = canvas(FULL_WIDTH, H_FIG)
    mm = mm_canvas(fig)
    span_, unit_ = N_DEC - 1, (PW - 2 * SIDE_LABEL_MM) / (2 * (N_DEC - 1))
    for j, (axis, lt) in enumerate((('paper', 'A'), ('patent', 'B'))):
        x = M_LEFT + j * (PW + COL_GAP)
        mm.text(x, H_FIG - 7.3, lt, fontsize=TYPE['letter'], fontweight='bold', va='center')
        mm.text(x + 4.2, H_FIG - 7.3, SIDE_TITLE[axis], fontsize=TYPE['title'], fontweight='bold', va='center', ha='left')
        for side, sign, colr in (('paper', -1, PAPER), ('patent', 1, PATENT)):
            mm.text(x + PW / 2 + sign * (span_ / 2 + .5) * unit_, H_FIG - M_TOP + .3, SIDE_NAME[axis][side], ha='center', va='bottom',
                    fontsize=TYPE['title'], fontweight='bold', color=colr)
        for i, (_, _, versions) in enumerate(SIDE_ROWS):
            y_top = H_FIG - M_TOP - i * row_h
            side_mirror(fig, mm, x, y_top - ROW_HEAD - ROW_AX, PW, versions, axis, YLIM, last=i == len(SIDE_ROWS) - 1)
    for i, (name, what, _) in enumerate(SIDE_ROWS):                  # the row labels
        y_lab = H_FIG - M_TOP - i * row_h - 2.3
        mm.text(M_LEFT, y_lab, name, fontsize=TYPE['label'], fontweight='bold', va='center', ha='left')
        mm.text(M_LEFT + text_width_mm(fig, name, TYPE['label'], 'bold') + 1.6, y_lab, what, fontsize=TYPE['label'], va='center', ha='left', color=INK)
    y_mid = M_BOTTOM + (len(SIDE_ROWS) * row_h - ROW_GAP) / 2
    mm.text(2.3, y_mid, 'Change in rank from decile 1 (percentile points)', rotation=90, ha='center', va='center', fontsize=TYPE['label'])
    handles = [Line2D([], [], color=colr, lw=LW['data'], label=f'{m}  {name}') for m, name, colr, _ in SIDE_TYPES]
    handles += [Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc=INK, mec=INK, mew=.7, label='decile 10 against decile 1: P < 0.05'),
                Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc='white', mec=INK, mew=.7, label='n.s.')]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.5, 1 - .3 / H_FIG), ncol=len(handles), frameon=False,
               fontsize=TYPE['legend'], handlelength=1.8, columnspacing=1.5, handletextpad=.5)
    return fig


# --- S10.7: citation windows of the recent filing cohorts ----------------------------------------------------------------


def draw_windows_observed():
    """Panels A-D on the tables set by `windows_observed`."""
    SEQ = ['#a6cbe3', '#7fb5d9', '#5a9fd0', '#3987c0', '#1f6eae', '#0d5697', '#08306b']       # one hue, light to dark: the filings of 2014 ... 2020
    PW, PH = 45, 58
    AX = dict(x=11.5, y=9.5, top=7.5, right=2.5)
    fig = canvas(4 * PW, PH)
    # a: the grant lags
    c_ = cell(fig, 0, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    kk = GRANT_LAGS[GRANT_LAGS.k <= 12]
    ax.plot(kk.k, 100 * kk.share, '-o', color=PATENT, ms=MS['small'], lw=LW['data'])
    ax.axhline(100 * COMPLETE_SHARE, color=GRAY, lw=LW['ref'], ls=DASH, zorder=1)
    ax.text(0, 100 * COMPLETE_SHARE - 2.5, f'{COMPLETE_SHARE:.0%}', fontsize=TYPE['small'], color=GRAY, va='top', ha='left')
    ax.plot([K_COMPLETE], [100 * granted_share(K_COMPLETE)], 'o', ms=MS['big'], mfc='white', mec=INK, mew=.8, zorder=5)
    ax.annotate(f'{K_COMPLETE} years:\n{granted_share(K_COMPLETE):.1%}', xy=(K_COMPLETE, 100 * granted_share(K_COMPLETE)), xytext=(K_COMPLETE + .4, 70), fontsize=TYPE['small'],
                ha='left', va='top', linespacing=1.0, arrowprops=dict(arrowstyle='-', lw=.4, color=GRAY, shrinkA=0, shrinkB=3))
    ax.set_xlim(-.5, 12.5); ax.set_ylim(0, 104); ax.set_xticks(range(0, 13, 2)); ax.set_yticks(range(0, 101, 25))
    ax.set_xlabel('Years since filing'); ax.set_ylabel('Share of a filing cohort\ngranted (%)')
    open_axes(ax, grid='y')
    panel_title(c_, 'Grant lags'); letter(c_, 'A')
    # b: the five-year window by filing year
    c_ = cell(fig, PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    u = FIVE_YEAR.loc[BASE[0]:]
    shade_incomplete(ax, Y5 + 1, YEARS[1], label=False)
    ax.plot(u.index, 100 * u.expected_share_observed, '-', color=PATENT, lw=LW['data'], label='Expected from\nthe grant lags')
    ax.plot(u.index, 100 * u.relative_to_last_complete_cohort, 'o', ms=MS['small'] + .4, mfc='white', mec=INK, mew=.7, label=f'Mean count against\nthe {Y5} filings')
    ax.set_xlim(BASE[0] - .8, YEARS[1] + .8); ax.set_ylim(0, 112); ax.set_xticks([2005, 2010, 2015, 2020]); ax.set_yticks(range(0, 101, 25))
    ax.set_xlabel('Filing year'); ax.set_ylabel('Five-year citations\nobserved (%)')
    ax.legend(loc='lower left', fontsize=TYPE['small'], handlelength=1.4, borderaxespad=.3, labelspacing=.6)
    open_axes(ax, grid='y')
    panel_title(c_, 'Five-year window'); letter(c_, 'B')
    # c: lag by lag, the filings of 2014-2020
    c_ = cell(fig, 2 * PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - 8.0, PH - AX['y'] - AX['top'])
    lag_cols = [f'lag{k}_relative' for k in range(H + 1)]
    ends = []
    for colr, y in zip(SEQ, range(Y5 + 1, YEARS[1] + 1)):
        v = 100 * FIVE_YEAR.loc[y, lag_cols].to_numpy(float)
        ax.plot(range(H + 1), v, '-', color=colr, lw=LW['data'])
        ends.append([float(v[-1]), str(y)])
    ax.axhline(100, color=GRAY, lw=LW['ref'], zorder=1)
    ax.set_xlim(-.2, H + .2); ax.set_ylim(0, 125); ax.set_xticks(range(H + 1)); ax.set_yticks(range(0, 126, 25))
    gap_ = 125 / (PH - AX['y'] - AX['top']) * 2.3                                  # labels at least 2.3 mm apart
    ends.sort()
    ys = [e_[0] for e_ in ends]
    for j in range(1, len(ys)):
        ys[j] = max(ys[j], ys[j - 1] + gap_)
    for (v_, lab), yl in zip(ends, ys):
        ax.annotate(lab, xy=(H, v_), xytext=(H + .35, yl), fontsize=TYPE['small'], color=INK, va='center', ha='left', annotation_clip=False,
                    arrowprops=dict(arrowstyle='-', lw=.35, color=GRAY, shrinkA=0, shrinkB=0) if abs(yl - v_) > .3 * gap_ else None)
    ax.set_xlabel('Years from filing to the citing filing'); ax.set_ylabel('Citers at the lag against\nthe complete cohorts (%)')
    open_axes(ax, grid='y')
    panel_title(c_, 'By lag'); letter(c_, 'C')
    # d: the twenty-year windows of Figure S12
    c_ = cell(fig, 3 * PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    e = TWENTY_YEAR.loc[PATHS20[0]:]
    shade_incomplete(ax, Y20 + 1, OBS_END - H20, label=False)
    for lab, name, colr in (('all citers', 'All citers', INK), ('Foundation', 'Foundation', WINDOW_TYPE_COLORS['F']), ('Extension', 'Extension', WINDOW_TYPE_COLORS['E']),
                            ('Generalization', 'Generalization', WINDOW_TYPE_COLORS['G'])):
        ax.plot(e.index, 100 * e[lab], '-', color=colr, lw=LW['data'], label=name)
    ax.set_xlim(PATHS20[0] - .7, OBS_END - H20 + .7); ax.set_ylim(60, 102); ax.set_xticks([1990, 1995, 2000, 2005]); ax.set_yticks(range(60, 101, 10))
    ax.set_xlabel('Filing year'); ax.set_ylabel('Twenty-year citers expected\nto be observed (%)')
    ax.legend(loc='lower left', fontsize=TYPE['small'], handlelength=1.4, borderaxespad=.3)
    open_axes(ax, grid='y')
    panel_title(c_, 'Twenty-year window'); letter(c_, 'D')
    return fig


def draw_windows_truncation():
    """Panels A-D and the key on the tables set by `windows_truncation`."""
    GROUP_STYLE = [(GROUPS[1], 'Non-PPP patents citing papers', CITING_PAPERS, 'D'), (GROUPS[0], 'PPP patents', PATENT, 'o'), (GROUPS[2], 'Other patents', GRAY, 's')]
    PW, PH, KEYH = 45, 60, 11
    AX = dict(x=11.5, y=13.0, top=7.5, right=2.5)
    fig = canvas(4 * PW, PH + KEYH)
    order = list(CUT_CONTRASTS.index)                                                    # everything observed, 11 years, ..., 5 years
    xpos = {r: i for i, r in enumerate(order)}
    xticks = ['all'] + [f"{int(CUT_CONTRASTS.record_years[r])}" for r in order[1:]]
    xcohort = [''] + [f"’{int(CUT_CONTRASTS.as_the_filings_of[r]) % 100:02d}" for r in order[1:]]

    def record_axis(ax):
        """The x axis of panels a and b: the length of the record, with the filing cohort that is observed that long beneath it."""
        ax.set_xlim(-.6, len(order) - .4)
        ax.set_xticks(range(len(order)))
        ax.set_xticklabels([f'{a}\n{b}' for a, b in zip(xticks, xcohort)], linespacing=1.15, fontsize=TYPE['small'])
        ax.set_xlabel('Record length (years)\nand cohort seen that long', labelpad=1.5, linespacing=1.1)

    # a: Figure 2 g's contrast against the length of the record
    c_ = cell(fig, 0, KEYH * 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
    x = [xpos[r] for r in order]
    ax.errorbar(x, CUT_CONTRASTS.contrast_points, yerr=1.96 * CUT_CONTRASTS.se_points, fmt='-o', color=INK, ms=MS['small'] + .4, lw=LW['data'], elinewidth=LW['err'], capsize=0, zorder=4)
    a2 = COHORT_CONTRASTS[~COHORT_CONTRASTS.complete_window]
    xa = [xpos[f'{int(t)} years'] for t in a2.record_years]
    ax.errorbar(xa, a2.contrast_points, yerr=1.96 * a2.se_points, fmt='s', ms=MS['small'] + .6, mfc='white', mec=PATENT, mew=.8, ecolor=PATENT, elinewidth=LW['err'], capsize=0, zorder=5)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_ylabel('Deciles 8–10 minus 1–3\n(percentile points)')
    record_axis(ax)
    open_axes(ax, grid='y')
    panel_title(c_, 'Fig. 2G, record cut'); letter(c_, 'A')
    # b: Figure 4 i's slopes against the length of the record
    c_ = cell(fig, PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
    for term, _, colr, mk in GROUP_STYLE:
        t = CUT_SLOPES[CUT_SLOPES.term.eq(term)].set_index('record').reindex(order)
        ax.errorbar(x, t.b, yerr=1.96 * t.se, fmt='-' + mk, color=colr, ms=MS['small'] + .2, lw=LW['data'], elinewidth=LW['err'], capsize=0, zorder=4)
        a4 = COHORT_SLOPES[COHORT_SLOPES.term.eq(term) & ~COHORT_SLOPES.complete_window]
        ax.plot([xpos[f'{int(t_)} years'] for t_ in a4.record_years], a4.b, mk, ms=MS['small'] + .4, mfc='white', mec=colr, mew=.8, zorder=5)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_ylabel('Examiner-added citations\nper SD of improbability')
    record_axis(ax)
    open_axes(ax, grid='y')
    panel_title(c_, 'Fig. 4I, record cut'); letter(c_, 'B')
    # c: Figure 2 g-j's contrasts by the last filing year included
    c_ = cell(fig, 2 * PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
    MEAS_STYLE = [('citations', 'Citations', INK), ('foundation', 'Foundation', WINDOW_TYPE_COLORS['F']), ('extension', 'Extension', WINDOW_TYPE_COLORS['E']), ('generalization', 'Generalization', WINDOW_TYPE_COLORS['G'])]
    for m, name, colr in MEAS_STYLE:
        t = CUTOFF_CONTRASTS[CUTOFF_CONTRASTS.measure.eq(m)].sort_values('last_filing_year')
        ax.fill_between(t.last_filing_year, t.contrast_points - 1.96 * t.se_points, t.contrast_points + 1.96 * t.se_points, color=colr, alpha=.14, lw=0)
        ax.plot(t.last_filing_year, t.contrast_points, '-o', color=colr, ms=MS['small'], lw=LW['data'])
        below = m == 'generalization'                                                         # the type's name at the line's left end, in its colour
        ax.annotate(name, xy=(Y5, float(t.contrast_points.iloc[0])), xytext=(0, -5.5 if below else 4.5), textcoords='offset points', fontsize=TYPE['small'],
                    color=colr, ha='left', va='top' if below else 'bottom')
    lo, hi = float((CUTOFF_CONTRASTS.contrast_points - 1.96 * CUTOFF_CONTRASTS.se_points).min()), float((CUTOFF_CONTRASTS.contrast_points + 1.96 * CUTOFF_CONTRASTS.se_points).max())
    ax.set_ylim(lo - .16 * (hi - lo), hi + .16 * (hi - lo))
    ax.set_xlim(Y5 - .5, YEARS[1] + .5); ax.set_xticks(range(Y5, YEARS[1] + 1, 1)); ax.set_xticklabels([str(y) if y in (Y5, 2016, 2018, YEARS[1]) else '' for y in range(Y5, YEARS[1] + 1)])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_xlabel('Last filing year included\n(first: 1980)', labelpad=1.5, linespacing=1.1); ax.set_ylabel('Deciles 8–10 minus 1–3\n(percentile points)')
    open_axes(ax, grid='y')
    panel_title(c_, 'Fig. 2G–J by cut-off'); letter(c_, 'C')
    # d: Figure 4 i's slopes by the last filing year included
    c_ = cell(fig, 3 * PW, 0, PW, PH)
    ax = ax_at(c_, AX['x'], AX['y'], PW - AX['x'] - AX['right'], PH - AX['y'] - AX['top'])
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
    for term, _, colr, mk in GROUP_STYLE:
        t = CUTOFF_SLOPES[CUTOFF_SLOPES.term.eq(term)].sort_values('last_filing_year')
        ax.fill_between(t.last_filing_year, t.b - 1.96 * t.se, t.b + 1.96 * t.se, color=colr, alpha=.14, lw=0)
        ax.plot(t.last_filing_year, t.b, '-' + mk, color=colr, ms=MS['small'], lw=LW['data'])
    ax.set_xlim(Y5 - .5, YEARS[1] + .5); ax.set_xticks(range(Y5, YEARS[1] + 1, 1)); ax.set_xticklabels([str(y) if y in (Y5, 2016, 2018, YEARS[1]) else '' for y in range(Y5, YEARS[1] + 1)])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_xlabel(f'Last filing year included\n(first: {CODED_FROM})', labelpad=1.5, linespacing=1.1); ax.set_ylabel('Examiner-added citations\nper SD of improbability')
    open_axes(ax, grid='y')
    panel_title(c_, 'Fig. 4I by cut-off'); letter(c_, 'D')
    # the key
    key = cell(fig, 0, PH, 4 * PW, KEYH)
    mk_ = mm_canvas(key)
    x_, y_ = AX['x'], 7.2
    mk_.plot([x_, x_ + 5], [y_, y_], color=INK, lw=LW['data']); mk_.plot(x_ + 2.5, y_, 'o', ms=MS['small'] + .4, color=INK)
    lab = f'Filings of {BASE[0]}–{BASE[1]} cut to the record (a, b)'
    mk_.text(x_ + 6.2, y_, lab, fontsize=TYPE['small'], va='center')
    x_ += 6.2 + text_width_mm(key, lab, TYPE['small']) + 5.0
    mk_.plot(x_ + 1.2, y_, 's', ms=MS['small'] + .6, mfc='white', mec=PATENT, mew=.8)
    lab = f'Each cohort of {Y5 + 1}–{YEARS[1]} as observed (a; open markers in b)'
    mk_.text(x_ + 3.2, y_, lab, fontsize=TYPE['small'], va='center')
    x_ += 3.2 + text_width_mm(key, lab, TYPE['small']) + 5.0
    mk_.text(x_, y_, 'Bars and bands, 95% intervals', fontsize=TYPE['small'], color=GRAY, va='center')
    x_, y_ = AX['x'], 2.6
    for term, name, colr, mk in GROUP_STYLE:
        mk_.plot([x_, x_ + 5], [y_, y_], color=colr, lw=LW['data']); mk_.plot(x_ + 2.5, y_, mk, ms=MS['small'] + .2, color=colr)
        mk_.text(x_ + 6.2, y_, name, fontsize=TYPE['small'], va='center')
        x_ += 6.2 + text_width_mm(key, name, TYPE['small']) + 5.0
    mk_.text(x_, y_, '(b, d)', fontsize=TYPE['small'], color=GRAY, va='center')
    return fig


# --- S10.8: the main results on the filing cohorts with complete windows -------------------------------------------------


COHORT_MARKS = [('all', INK, 'o', INK, 'All cohorts (the manuscript)'), ('complete', PATENT, 's', 'white', 'Cohorts with complete windows')]
COHORT_ROW_MM = 5.0                      # the height of a row of the forest panels


def forest_cohorts(c, rows_, title, xlabel, x0, right=2.5, nbins=4):
    """rows_: (label, summary row) or (header, None); one marker per sample with its 95% interval (none where there is no SE);
    returns the axes' bottom (mm)."""
    W, Hh = size_mm(c)
    n = len(rows_)
    y_bottom = Hh - 6.5 - n * COHORT_ROW_MM
    ax = ax_at(c, x0, y_bottom, W - x0 - right, n * COHORT_ROW_MM)
    ax.set_ylim(n - .5, -.5)
    ax.axvline(0, color=GRAY, lw=LW['ref'], zorder=1)
    for i, (lab, r) in enumerate(rows_):
        ax.text(-.04, i, lab, transform=ax.get_yaxis_transform(), ha='right', va='center', fontsize=TYPE['small'], color=INK,
                fontweight='bold' if r is None else 'normal')
        if r is None:
            continue
        for j, (key, colr, mk, mfc, _) in enumerate(COHORT_MARKS):
            b, se = r[f'{key}_estimate'], r[f'{key}_se']
            y = i + (j - .5) * .34
            if not pd.isna(se):
                ax.plot([b - 1.96 * se, b + 1.96 * se], [y, y], color=colr, lw=LW['err'], zorder=3)
            ax.plot(b, y, mk, ms=2.6, mfc=mfc, mec=colr, mew=.7, zorder=4)
    ax.set_yticks([]); ax.spines['left'].set_visible(False)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=nbins))
    ax.set_xlabel(xlabel, labelpad=1.5)
    open_axes(ax, grid='x')
    mm_canvas(c).text(5.0, Hh - 1.2, title, fontsize=TYPE['title'], fontweight='bold', color=INK, va='top')
    return y_bottom


def draw_complete_windows():
    """Panels A-F and the key on the table set by `complete_windows`."""
    S_ = WINDOW_ESTIMATES[WINDOW_ESTIMATES.kind.eq('estimate')]
    rows_of = lambda figure, labels, contains='': [(lab, r) for lab, (_, r) in zip(labels, S_[S_.figure.eq(figure) & S_.result.str.contains(contains, regex=False)].iterrows())]
    names4 = ['Citations', 'Foundation', 'Extension', 'Generalization']
    TOP, BOTTOM, KEY5 = 6.5 + 4 * COHORT_ROW_MM + 13.5, 6.5 + 10 * COHORT_ROW_MM + 11.5, 6.0
    fig = canvas(180, TOP + BOTTOM + KEY5)
    for k_, x_, w_, rows_, title, xlabel, x0 in (
            ('A', 0, 43, rows_of('Figure S12c', ['Foundation', 'Extension', 'Generalization']), 'Figure S12C', 'Rank correlation of\nsize and curvature', 21.0),
            ('B', 43, 43, rows_of('Figure 2g-j', names4), 'Figure 2G–J', 'Deciles 8–10 minus 1–3\n(points)', 21.0),
            ('C', 86, 43, rows_of('Figure 4h', ['Early career', 'Mid career', 'Senior']), 'Figure 4H', 'Share of citing teams\n(points per SD)', 18.5),
            ('D', 129, 51, rows_of('Figure 4i', ['Non-PPP patents\nciting papers', 'PPP patents', 'Other patents']), 'Figure 4I', 'Examiner-added\ncitations per SD', 25.5)):
        c_ = cell(fig, x_, 0, w_, TOP)
        forest_cohorts(c_, rows_, title, xlabel, x0, nbins=3)
        letter(c_, k_)
    for k_, x_, axis, title in (('E', 0, 'paper', 'Figure 3C: along paper improbability'), ('F', 90, 'patent', 'Figure 3D: along patent improbability')):
        c_ = cell(fig, x_, TOP, 90, BOTTOM)
        rows_ = []
        for side, head in (('paper', 'Papers' if axis == 'paper' else 'Paired papers'), ('patent', 'Paired patents' if axis == 'paper' else 'Patents')):
            rows_.append((head, None))
            rows_ += rows_of('Figure 3c,d', names4, f"along {axis} improbability, the {side}'s")
        forest_cohorts(c_, rows_, title, 'Decile 10 minus decile 1 (percentile points)', 27.0, right=4.0, nbins=6)
        letter(c_, k_)
    key = cell(fig, 0, TOP + BOTTOM, 180, KEY5)
    mk_ = mm_canvas(key)
    x_, y_ = 8.0, 3.2
    for key_, colr, mk, mfc, lab in COHORT_MARKS:
        mk_.plot([x_, x_ + 6.0], [y_, y_], color=colr, lw=LW['err'])
        mk_.plot(x_ + 3.0, y_, mk, ms=2.6, mfc=mfc, mec=colr, mew=.7)
        mk_.text(x_ + 7.5, y_, lab, fontsize=TYPE['small'], color=INK, va='center')
        x_ += 7.5 + text_width_mm(key, lab, TYPE['small']) + 7.0
    mk_.text(x_, y_, 'Bars, 95% intervals', fontsize=TYPE['small'], color=GRAY, va='center')
    return fig


# --- the tables as the panels read them, and the figures -----------------------------------------------------------------
def _wide(estimates, samples):
    """One row per estimate with its value and standard error on each sample of `samples` (name -> the short key of the
    panels), in the order of the table; `result` joins block and line as the panels look the rows up."""
    keys = ['figure', 'block', 'line']
    rows = estimates.drop_duplicates(keys)[[c for c in estimates.columns if c not in ('sample', 'estimate', 'se', 'p', 'n')]]
    for name, key in samples.items():
        t = estimates.loc[estimates['sample'].eq(name), keys + ['estimate', 'se']]
        rows = rows.merge(t.rename(columns={'estimate': f'{key}_estimate', 'se': f'{key}_se'}), on=keys, how='left')
    return rows.assign(result=rows.block + np.where(rows.figure.eq('Figure 3c,d'), "'s ", ', ') + rows.line)


def _lines_by_axis(lines, value):
    """{(outcome, document): {'paper': the ten values along paper improbability, 'patent': along patent improbability}}."""
    out = {}
    for (outcome, document), t in lines.groupby(['outcome', 'document']):
        by = t.pivot(index='improbability_decile', columns='ordered_by', values=value).sort_index()
        out[(outcome, document)] = {axis: by[axis].to_numpy() for axis in SIDES}
    return out


def _slopes(table):
    """A table of slopes by group under the column names of the panels."""
    return table.rename(columns={'group': 'term', 'estimate': 'b'})


def hit_probability(lines, contrasts):
    """Figure 3C,D with the probability of a hit as the outcome: the change from decile 1 in the probability that the paper
    (left halves) and the paired patent (right halves) are in the top 5% of their reference group."""
    global HIT_LINES, HIT_TESTS
    HIT_LINES = {(f'hit_{outcome}', document): v for (outcome, document), v in _lines_by_axis(lines, 'hit_probability').items()}
    tests = contrasts.assign(measure='hit_' + contrasts.outcome).rename(columns={'hit_change_p': 'p'})
    HIT_TESTS = tests.set_index(['measure', 'document', 'ordered_by']).sort_index()
    print_style()
    lim = max(abs(v[2]).max() for axis in SIDES for side in SIDES for v in hit_lines(axis, 'hit', False)[side])
    ylim = float(np.ceil(1.12 * lim / nice_step(1.12 * lim) * 2) * nice_step(1.12 * lim) / 2)
    fig = canvas(180, 72)
    mm_canvas(fig).text(1.0, 70.5, HIT_NOTE, fontsize=TYPE['small'], color=GRAY, va='top')
    hit_mirror(cell(fig, 0, 6, MIRROR_SPLIT, 66), 'paper', 'C', 'hit', False, ylim)
    hit_mirror(cell(fig, MIRROR_SPLIT, 6, 180 - MIRROR_SPLIT, 66), 'patent', 'D', 'hit', False, ylim, ylabel=False, left=.5)
    return fig


def grant_citations(profiles, estimates):
    """The patent-side results on citations among granted patents only: the decile profiles of Figure 2G-J (A-D) and the
    contrasts of Figure 2G-J and of Figure 3C,D on the two citation records (E-G)."""
    global GRANT_PROFILES, GRANT_ESTIMATES
    GRANT_PROFILES = profiles.rename(columns={'sample': 'version', 'outcome': 'measure', 'improbability_decile': 'decile'}).assign(section='all')
    GRANT_ESTIMATES = _wide(estimates, {RECORD_SAMPLE[k]: k for k in ('manuscript', 'complete', 'same', 'long')})
    print_style()
    return draw_grant_citations()


def grant_citations_examiner_windows(deciles, estimates):
    """Examiner-added citations per patent (A) and their share of the citations (B) by decile of the patent's improbability on
    the granted-citation record: five-year window solid, ten-year window dashed, with the slopes per standard deviation."""
    d = deciles[deciles['sample'].eq(RECORD_SAMPLE['long'])].rename(columns={'improbability_decile': 'decile'})
    d = d.assign(window=d.window_years.astype(str) + ' y')
    e = estimates[estimates.figure.eq('Figure 4i') & estimates['sample'].eq(RECORD_SAMPLE['long'])].rename(columns={'line': 'term', 'estimate': 'b'})
    e = e.assign(window=e.window_years.astype(str) + ' y')
    print_style()
    fig = canvas(126, 72)
    for k_, x_, measure, what, ylabel_, unit_, legend_ in (
            ('A', 0, EXAMINER_MEASURES[0], 'citations', 'Examiner-added citations\nper patent', 'citations', True),
            ('B', 63, EXAMINER_MEASURES[1], 'share', 'Examiner-added share\nof the citations (%)', 'pts', False)):
        c_ = cell(fig, x_, 0, 63, 72)
        examiner_panel(c_, d[d.measure.eq(measure)], e[e.block.str.startswith(f'examiner-added {what} per SD')], ylabel_, unit_, legend_)
        letter(c_, k_)
    return fig



def side_samples(lines, contrasts):
    """Figure 3C,D with each half on the largest sample of its side: the common sample of Figure 3 (top row), each half on
    its side's largest sample on the main record (middle) and with the patent's outcomes on citations among granted patents
    (bottom; its paper half repeats the middle row, since the paper's outcomes do not depend on the patent record).
    lines: the ten deciles of each line and sample; contrasts: decile 10 against decile 1, with its test and its pairs."""
    global SIDE_LINES, SIDE_ENDS
    SIDE_LINES = {sample: _lines_by_axis(t, 'mean_rank') for sample, t in lines.groupby('sample')}
    ends = contrasts.rename(columns={'sample': 'version', 'document': 'side', 'ordered_by': 'axis', 'outcome': 'measure', 'pairs': 'n'})
    SIDE_ENDS = ends.set_index(['version', 'side', 'axis', 'measure']).sort_index()
    print_style()
    return draw_side_samples()


def windows_observed(grant_lags, five_year, twenty_year):
    """How much of a citation window is observed: the grant lags (A), the five-year window by filing year (B) and lag by lag
    for the filings of 2014-2020 (C), and the twenty-year windows of Figure S12 by citation type (D)."""
    global GRANT_LAGS, K_COMPLETE, FIVE_YEAR, TWENTY_YEAR
    assert five_year.loc[five_year.complete_window, 'filing_year'].max() == Y5, 'the last cohort with a complete five-year window'
    assert twenty_year.loc[twenty_year.complete_window, 'filing_year'].max() == Y20, 'the last cohort with a complete twenty-year window'
    GRANT_LAGS = grant_lags.rename(columns={'years_since_filing': 'k', 'share_granted': 'share'})
    K_COMPLETE = int(GRANT_LAGS.loc[GRANT_LAGS.share >= COMPLETE_SHARE, 'k'].min())
    FIVE_YEAR = five_year[five_year.population.eq('all utility patents')].set_index('filing_year')
    by_type = twenty_year.pivot(index='filing_year', columns='citation_type', values='expected_share_observed')
    TWENTY_YEAR = by_type.rename(columns={'foundation': 'Foundation', 'extension': 'Extension', 'generalization': 'Generalization'})
    print_style()
    return draw_windows_observed()


def windows_truncation(cut_contrasts, cut_slopes, cohort_contrasts, cohort_slopes, cutoff_contrasts, cutoff_slopes):
    """What the incomplete record does to the estimates: Figure 2G's contrast (A) and Figure 4I's slopes (B) of the complete
    cohorts cut to shorter records, with the later cohorts as observed, and the contrasts of Figure 2G-J (C) and the slopes
    of Figure 4I (D) by the last filing year included."""
    global CUT_CONTRASTS, CUT_SLOPES, COHORT_CONTRASTS, COHORT_SLOPES, CUTOFF_CONTRASTS, CUTOFF_SLOPES
    assert set(cutoff_contrasts.first_filing_year) == {YEARS[0]} and set(cutoff_slopes.first_filing_year) == {CODED_FROM}, 'the first filing years'
    assert cutoff_contrasts.last_filing_year.agg(['min', 'max']).tolist() == [Y5, YEARS[1]], 'the last filing years included'
    assert cohort_contrasts.loc[cohort_contrasts.complete_window, 'filing_year'].max() == Y5, 'the last cohort with a complete five-year window'
    CUT_CONTRASTS = cut_contrasts[cut_contrasts.cohort.eq(f'{BASE[0]}-{BASE[1]}')].set_index('record')
    CUT_SLOPES, COHORT_SLOPES, CUTOFF_SLOPES = _slopes(cut_slopes), _slopes(cohort_slopes), _slopes(cutoff_slopes)
    COHORT_CONTRASTS, CUTOFF_CONTRASTS = cohort_contrasts, cutoff_contrasts.rename(columns={'outcome': 'measure'})
    print_style()
    return draw_windows_truncation()


def complete_windows(estimates):
    """The patent-side estimates of the main figures on all filing cohorts (filled circles) and on the cohorts with complete
    windows (open squares), with 95% intervals."""
    global WINDOW_ESTIMATES
    WINDOW_ESTIMATES = _wide(estimates, {name: key for key, name in COHORT_SAMPLE.items()})
    print_style()
    return draw_complete_windows()
