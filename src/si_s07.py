"""Supplementary section S7: who writes and who cites improbable work, the analyses behind Figure 4 A-H.

Seven figures. `writing_teams_fine_bins` draws mean improbability along three traits of the writing team on finer bins
(the curves of Figure 4 A, B, D and E, and the share of scientist-inventors over every team, where Figure 4 C and F count
them among the teams that have one). `team_trait_distributions` shows how the three traits are distributed.
`citing_team_checks` repeats the slopes of Figure 4 G, H under every sample and window choice, and `career_start_rules`
the slope of the citing teams' median career age under every rule that dates the start of a career. `funding_agencies`
compares the documents supported by three agencies and the patents of three kinds of assignees, and `funders` the papers
by the funders they acknowledge. `team_age_summaries` repeats Figure 4 A, D with five other summaries of a team's career
age. Each function takes tidy tables of data/si/s07_careers and returns the figure.

The figures on the writing teams, the agencies and the funders are drawn at their printed size with the settings of
`style.print_style`. The two figures on the citing teams are large panels with the settings of `si_style`, and the last
one uses `plain_style`; these three are saved trimmed.
"""
import math

import matplotlib as mpl
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import MaxNLocator

from .figure4 import draw_key
from .stats import stars
from .style import (DASH, EARLY_CAREER, FULL_WIDTH, GRAY, GRID, INK, LW, MM, MS, PAPER, PATENT, SENIOR_CAREER, TYPE, ax_at, canvas, cell,
                    letter, mm_canvas, open_axes, print_style, register_fonts, size_mm)

DOMAINS = (('paper', 'Papers', PAPER), ('patent', 'Patents', PATENT))

# the writing teams: the three traits as the tables name them, and the title of each trait's column of panels
TRAITS = ['career age', 'team size', 'scientist-inventor share']
TRAIT_TITLE = {'career age': 'Career age', 'team size': 'Team size', 'scientist-inventor share': 'Scientist-inventors'}
TRAIT_AXIS = {'career age': "Team's median career age (years)", 'scientist-inventor share': 'Share of scientist-inventors'}
AGE_SHOWN = 50                               # career ages drawn in the fine bins (years)
ROW_HEIGHT, KEY_HEIGHT = 40, 5               # mm

# the citing teams
SIZE = dict(label=18, legend=12, tick=12, note=12, inset=11)   # font sizes of the large panels (points)
PANEL_GRID = '#eeeeee'                       # the grid of the large panels, lighter than the printed figures'
STAGE_SERIES = [('early-career share', 'Early career (≤ 5 y)', EARLY_CAREER, 'o'), ('mid-career share', 'Mid career', GRAY, 'D'),
                ('senior share', 'Senior (≥ 20 y)', SENIOR_CAREER, 's')]
# the rows of the figure on the start of a career: the check, and the name of its rule in that figure
START_RULES = {
    'paper': [('Main: ≥ 1 reference, authors with 2+ research outputs', 'Spell rule, gap 10 y (main)'),
              ('Career start: spell rule, gap 5 y', 'Spell rule, gap 5 y'), ('Career start: spell rule, gap 15 y', 'Spell rule, gap 15 y'),
              ('Career start: first research year', 'First research year'),
              ('Career start: first year of any work', 'First year of any work'),
              ('Every member (one-output IDs too)', 'Every member (one-output IDs too)')],
    'patent': [('Main: ≥ 1 reference, inventors with 2+ patents, filing', 'First utility filing (main)'),
               ('Career start: first patent of any type', 'First patent of any type'),
               ('Every member (one-patent inventors too)', 'Every member (one-patent inventors too)')],
}

# the agencies and the kinds of assignees
AGENCIES = ['NIH', 'NSF', 'DARPA']
ASSIGNEES = ['Firms only', 'Universities only', 'Firm and university']
BAR_COLOR = {'NIH': '#1b9e77', 'NSF': '#d95f02', 'DARPA': '#7570b3', 'Firms only': PATENT, 'Universities only': PAPER,
             'Firm and university': '#5b5b5b'}
ASSIGNEE_LABEL = {'Firms only': 'Firms\nonly', 'Universities only': 'Universities\nonly', 'Firm and university': 'Firm and\nuniversity'}
PERPLEXITY = 'log pseudo-perplexity'

# the funders acknowledged by papers: the eight groups in the order of the legend, and their colours
FUNDER_GROUPS = ['NIH', 'NSF', 'DOE', 'DARPA', 'DoD research offices', 'HHMI', 'ERC', 'NSFC']
FUNDER_COLOR = {'NIH': '#2c7fb8', 'NSF': '#7fcdbb', 'DOE': '#a1dab4', 'DARPA': '#d7301f', 'DoD research offices': '#fc8d59',
                'HHMI': '#6a51a3', 'ERC': '#fdae61', 'NSFC': '#969696', 'Any funder': INK}

# the six summaries of a team's career age
SUMMARY_COLOR = {'Median (Figure 4)': INK, 'Mean': '#7B6D5B', 'Youngest member': '#1F8A70', 'Oldest member': '#C2601A',
                 'First author or inventor': '#7A4FA3', 'Last author or inventor': '#2E7FB8'}


def si_style():
    """Matplotlib settings of the large panels: Helvetica (Nimbus Sans TT), 18-point labels, 12-point legends and ticks,
    figures saved trimmed."""
    register_fonts()
    mpl.rcdefaults()
    mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'], 'axes.labelsize': SIZE['label'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'legend.fontsize': SIZE['legend'], 'xtick.labelsize': SIZE['tick'], 'ytick.labelsize': SIZE['tick'],
                         'pdf.fonttype': 42, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'savefig.facecolor': 'white'})


def plain_style():
    """Matplotlib settings of the figure on the six summaries: Helvetica, no top and right spines, frameless legends, saved
    trimmed."""
    register_fonts()
    mpl.rcdefaults()
    mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'font.size': 11, 'axes.titlesize': 12, 'axes.labelsize': 11, 'axes.edgecolor': INK, 'axes.labelcolor': INK,
                         'axes.spines.top': False, 'axes.spines.right': False, 'xtick.color': INK, 'ytick.color': INK,
                         'legend.frameon': False, 'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                         'pdf.fonttype': 42, 'ps.fonttype': 42})


def quiet_axes(ax):
    """Hide the top and right spines."""
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)


def forest(ax, rows, xlabel, series, zero=True, fmt='{:+.2f}', main=True, values=True):
    """Estimates with their 95 % intervals, one row per check from the top.

    rows: [(label, {series key: (estimate, se)})]; series: [(key, name, colour, marker)]. main: the first row is the main
    estimate (bold label, a dotted line at its value per series); values: the first series' estimates are printed."""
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
    ax.grid(axis='x', color=PANEL_GRID, lw=.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis='y', length=0)
    quiet_axes(ax)
    if len(series) > 1:
        ax.legend(frameon=False, fontsize=SIZE['legend'], loc='lower left', bbox_to_anchor=(0, 1.01), ncol=len(series),
                  borderaxespad=0, handletextpad=.3, columnspacing=1.2)


def writing_teams_fine_bins(fine_bins):
    """Mean improbability of papers (A-C) and patents (D-F) along the team's median career age, its size and its share of
    scientist-inventors, for all documents (coloured) and PPP documents (black, dashed), with 95 % intervals. The first two
    columns are Figure 4 A, B, D and E on finer bins; the third has every team, those without a scientist-inventor in
    its first bin."""
    print_style()
    fig = canvas(FULL_WIDTH, 2 * ROW_HEIGHT + KEY_HEIGHT)
    draw_key(cell(fig, 0, 0, FULL_WIDTH, KEY_HEIGHT), brackets=False)
    for i, (domain, who, colr) in enumerate(DOMAINS):
        d = fine_bins[fine_bins.domain == domain]
        lo, hi = float((d['mean'] - 1.96 * d.se).min()), float((d['mean'] + 1.96 * d.se).max())
        for j, trait in enumerate(TRAITS):
            c_ = cell(fig, 60 * j, KEY_HEIGHT + ROW_HEIGHT * i, 60, ROW_HEIGHT)
            ax = ax_at(c_, 14.5 if j == 0 else 4.0, 9.0, 60 - (14.5 if j == 0 else 4.0) - 2.0, ROW_HEIGHT - 13.5)
            for population, ls, lw, pc, face in (('all documents', '-', LW['data'], colr, colr), ('PPP documents', DASH, LW['thin'], INK, 'white')):
                g = d[(d.attribute == trait) & (d.population == population)].sort_values('value')
                ax.errorbar(g.value, g['mean'], yerr=1.96 * g.se, color=pc, lw=lw, ls=ls, marker='o', ms=MS['small'] - .4, mfc=face, mec=pc,
                            mew=.4, elinewidth=LW['err'], ecolor=pc, capsize=0 if trait == 'career age' else .8, capthick=LW['err'])
            ax.set_ylim(lo - .06 * (hi - lo), hi + .06 * (hi - lo))
            ax.yaxis.set_major_locator(MaxNLocator(4))
            if trait == 'scientist-inventor share':
                ax.set_xlim(-.02, 1.02)
                ax.set_xticks([0, .2, .4, .6, .8, 1], ['0', '0.2', '0.4', '0.6', '0.8', '1'])
            elif trait == 'career age':
                ax.set_xlim(-1, AGE_SHOWN + 1)
            else:
                ax.xaxis.set_major_locator(MaxNLocator(5, integer=True))     # members are counted
            ax.set_xlabel(TRAIT_AXIS.get(trait, 'Authors on the paper' if domain == 'paper' else 'Inventors on the patent'), labelpad=1.5)
            if j == 0:
                ax.set_ylabel(f'{who}: mean improbability\n(SD, centred within the cell)', color=colr, linespacing=1.1)
            else:
                ax.tick_params(labelleft=False)
            if domain == 'paper':
                ax.set_title(TRAIT_TITLE[trait], fontsize=TYPE['title'], fontweight='bold', loc='left', pad=2)
            open_axes(ax, grid='y')
            letter(c_, 'ABCDEF'[3 * i + j])
    return fig


def team_trait_distributions(histograms, densities, notes):
    """Histograms and kernel densities of the team's median career age, its size and its share of scientist-inventors, for
    papers (top) and patents (bottom); all documents filled and solid, PPP documents outlined and dashed. The histogram
    and the density of the share are those of the teams between 0 and 1; the teams with no scientist-inventor and with
    nothing else are given in the note of the panel."""
    print_style()
    fig = canvas(FULL_WIDTH, 96)
    pick = lambda table, domain, trait, population=None: table[(table.domain == domain) & (table.trait == trait)
                                                               & ((table.population == population) if population else True)]
    for i, (domain, who, colr) in enumerate(DOMAINS):
        for j, trait in enumerate(TRAITS):
            note = pick(notes, domain, trait).iloc[0]
            ax = ax_at(fig, 15 + j * 56, 54 - i * 47, 46, 32)
            for population, ls, fill in (('all documents', '-', True), ('PPP documents', DASH, False)):
                bars, curve = pick(histograms, domain, trait, population), pick(densities, domain, trait, population)
                lc = colr if fill else INK
                if fill:
                    ax.bar(bars.bin_left, bars.density, width=bars.bin_width, align='edge', color=colr, alpha=.22, lw=0)
                else:
                    edges = np.r_[bars.bin_left.to_numpy(), bars.bin_left.iloc[-1] + bars.bin_width.iloc[-1]]
                    ax.step(edges, np.r_[bars.density.to_numpy(), bars.density.iloc[-1]], where='post', color=INK, lw=LW['thin'], ls=DASH, alpha=.8)
                ax.plot(curve.value, curve.density, color=lc, lw=LW['data'] if fill else LW['thin'], ls=ls)
            ax.set_xlim(note.axis_minimum, note.axis_maximum)
            ax.set_ylim(0, ax.get_ylim()[1] * 1.3)                 # room for the notes
            if trait == 'team size':
                ax.xaxis.set_major_locator(MaxNLocator(6, integer=True))
            ax.yaxis.set_major_locator(MaxNLocator(3))
            ax.set_xlabel(note.axis_label, labelpad=1.5)
            if j == 0:
                ax.set_ylabel(f'{who}: density', color=colr)
            lines = [text for text in (note.note_all_documents, note.note_ppp_documents) if text]
            ax.text(.98, .97, '\n'.join(lines), transform=ax.transAxes, ha='right', va='top', fontsize=TYPE['small'] - .5, color=INK,
                    linespacing=1.15)
            open_axes(ax, grid='y')
    mm = mm_canvas(fig)
    for k, (lc, ls, lab) in enumerate(((GRAY, '-', "all documents (filled histogram, solid density, in the row's colour)"),
                                       (INK, DASH, 'PPP documents (outlined histogram, dashed density)'))):
        x0 = 15 + k * 90
        mm.plot([x0, x0 + 6], [94, 94], color=lc, lw=LW['data'], ls=ls)
        mm.text(x0 + 7.5, 94, lab, ha='left', va='center', fontsize=TYPE['small'])
    return fig


def _rows(checks, domain, outcomes):
    """The checks of one domain in their order, as the rows `forest` reads: (label, {outcome: (estimate, se)})."""
    d = checks[checks.domain == domain]
    rows = []
    for label in d.check.drop_duplicates():
        r = d[d.check == label].set_index('outcome')
        rows.append((label, {o: (r.loc[o, 'estimate'], r.loc[o, 'se']) for o in outcomes}))
    return rows


def citing_team_checks(checks):
    """The change per SD of improbability in the share of early-career, mid-career and senior citing teams under every
    sample and window choice; papers left (Figure 4G), patents right (Figure 4H). The first row is the main estimate."""
    si_style()
    fig = plt.figure(figsize=(20, 8.5))
    axes = fig.subplots(1, 2, gridspec_kw={'wspace': 1.15})
    for ax, (domain, _, colr) in zip(axes, DOMAINS):
        forest(ax, _rows(checks, domain, [s[0] for s in STAGE_SERIES]), 'Change in the share of citing teams\n(points per SD of improbability)',
               STAGE_SERIES)
        ax.set_title('Papers (Figure 4G)' if domain == 'paper' else 'Patents (Figure 4H)', loc='left', fontsize=SIZE['label'] - 2,
                     fontweight='bold', color=colr, pad=34)
    return fig


def start_rule_rows(checks, outcome='median career age'):
    """The rows of `checks` for the rules that date the start of a career, with each rule named as in the figure on those
    rules: one outcome of the citing teams per SD of improbability (the figure draws their median career age)."""
    names = pd.DataFrame([(domain, check, rule) for domain, pairs in START_RULES.items() for check, rule in pairs],
                         columns=['domain', 'check', 'rule'])
    return names.merge(checks[checks.outcome == outcome], on=['domain', 'check'])[['domain', 'rule', 'estimate', 'se', 'p', 'n']]


def career_start_rules(checks):
    """The citing teams' median career age per SD of improbability under each rule for the start of a career."""
    si_style()
    fig = plt.figure(figsize=(16, 5.5))
    axes = fig.subplots(1, 2, gridspec_kw={'wspace': .7, 'width_ratios': [1, 1]})
    rules = start_rule_rows(checks)
    for ax, (domain, who, colr) in zip(axes, DOMAINS):
        rows = [(r.rule, {'median': (r.estimate, r.se)}) for r in rules[rules.domain == domain].itertuples()]
        forest(ax, rows, "Citing team's median career age\n(years per SD of improbability)", [('median', 'median career age', colr, 'o')])
        ax.set_title(who, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', color=colr)
    return fig


def short_count(n):
    """A count as the bars are labelled: 1.78M, 649k, 16.9k or 7,241."""
    return f'{n / 1e6:.2f}M' if n >= 1e6 else (f'{n / 1e3:.0f}k' if n >= 1e5 else (f'{n / 1e3:.1f}k' if n >= 1e4 else f'{n:,}'))


def bracket_levels(pairs):
    """A level for each pair of bar positions (i, j): short spans first, each on the lowest level where it meets no other
    bracket."""
    levels, placed = {}, []
    for i, j in sorted(pairs, key=lambda p: (p[1] - p[0], p[0])):
        level = 0
        while any(l == level and not (j <= a or i >= b) for (a, b), l in placed):
            level += 1
        placed.append(((i, j), level))
        levels[(i, j)] = level
    return levels


def draw_bars(c, means, tests, order, ylabel, geometric=False, reference=None, reference_label=None, labels=None, bottom=9.5, halo=False):
    """The means of the groups in `order` as bars with 95 % intervals, the population's mean dashed, and a bracket with its
    stars for every pair of groups.

    geometric: the means are of a logarithm and are drawn back-transformed, from 1 (a perfectly predicted text); labels:
    the tick label of a group where it differs from its name; halo: a white edge around the values, where the
    population's line runs through one."""
    W, H = size_mm(c)
    left, right = 12.5, (8.5 if reference is not None else 1.5)
    ax = ax_at(c, left, bottom, W - left - right, H - bottom - 3.0)
    m = means.set_index('group').loc[order]
    scale = np.exp if geometric else (lambda v: v)
    value, lo, hi = scale(m['mean']).to_numpy(), scale(m['mean'] - 1.96 * m.se).to_numpy(), scale(m['mean'] + 1.96 * m.se).to_numpy()
    base = 1.0 if geometric else 0.0
    x = np.arange(len(order))
    ax.bar(x, value - base, bottom=base, width=.62, color=[BAR_COLOR[g] for g in order], lw=0, zorder=2)
    ax.errorbar(x, value, yerr=[value - lo, hi - value], fmt='none', ecolor=INK, elinewidth=LW['err'], capsize=1.6, capthick=LW['err'], zorder=3)
    top = max(hi.max(), base, reference if reference is not None else base)
    low = min(lo.min(), base, reference if reference is not None else base)
    span = top - low
    for xi, v, h in zip(x, value, hi):
        ax.text(xi, max(h, base) + .03 * span, f'{v:.2f}' if geometric else f'{v:+.2f}'.replace('-', '−'), ha='center', va='bottom',
                fontsize=TYPE['small'], color=INK, path_effects=[path_effects.withStroke(linewidth=1.8, foreground='white')] if halo else None)
    if reference is not None:
        ax.axhline(reference, color=GRAY, lw=LW['ref'], ls=(0, (3, 2)), zorder=1)
        ax.text(1.015, reference, reference_label, transform=ax.get_yaxis_transform(), ha='left', va='center', fontsize=TYPE['small'],
                color=GRAY, linespacing=.95)
    p_value = {}
    for row in tests.itertuples():
        i, j = sorted(order.index(g) for g in row.contrast.split(' minus '))
        p_value[(i, j)] = row.p
    levels = bracket_levels(list(p_value))
    y0, step = top + .17 * span, .12 * span
    for (i, j), level in levels.items():
        y = y0 + level * step
        ax.plot([i + .07, i + .07, j - .07, j - .07], [y - .025 * span, y, y, y - .025 * span], color=INK, lw=LW['err'],
                solid_capstyle='butt', zorder=4)
        ax.text((i + j) / 2, y - .012 * span, stars(p_value[(i, j)]) or 'n.s.', ha='center', va='bottom', fontsize=TYPE['small'],
                color=INK if p_value[(i, j)] < .05 else GRAY)
    ax.set_ylim(low - (.06 * span if low < base else 0), y0 + (max(levels.values()) + 1) * step)
    ax.set_xlim(-.6, len(order) - .4)
    ax.set_xticks(x)
    ax.set_xticklabels([f'{(labels or {}).get(g, g)}\nn = {short_count(n)}' for g, n in zip(order, m.n)], fontsize=TYPE['small'])
    ax.tick_params(axis='x', length=0)
    if geometric:                                            # ticks from 1, the base of the bars
        step = .5 if ax.get_ylim()[1] < 4.6 else 1.0
        ax.set_yticks(np.arange(1, ax.get_ylim()[1] - .2 * step, step))
    else:
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_ylabel(ylabel)
    if not geometric:
        ax.axhline(0, color=INK, lw=LW['axis'], zorder=5)
    open_axes(ax, grid='y')
    return ax


def funding_agencies(means, tests, population):
    """Papers supported by exactly one of the NIH, the NSF and DARPA (A, B), and patents by the kinds of their assignees
    (C, D): the geometric mean of the pseudo-perplexity (PPPL) on the left, mean improbability on the right."""
    print_style()
    fig = canvas(124, 111)
    W, H = size_mm(fig)
    head, label_width = 5.0, 6.0
    row_height, column_width = (H - head) / 2, (W - label_width) / 2
    mm = mm_canvas(fig)
    for j, title in enumerate(('Perplexity (geometric-mean PPPL)', 'Improbability (SD within cohort and field)')):
        mm.text(label_width + column_width * (j + .5) + 5.0, H - .4, title, ha='center', va='top', fontsize=TYPE['title'], fontweight='bold')
    reference = population.set_index(['domain', 'measure'])['mean']
    rows = (('paper', 'funding agency', 'Papers, by agency', PAPER, AGENCIES, None),
            ('patent', 'assignee', 'Patents, by assignee', PATENT, ASSIGNEES, ASSIGNEE_LABEL))
    for i, (domain, grouping, who, colr, order, labels) in enumerate(rows):
        mm.text(1.8, H - head - row_height * (i + .5), who, rotation=90, ha='center', va='center', fontsize=TYPE['title'], fontweight='bold',
                color=colr)
        for j, measure in enumerate((PERPLEXITY, 'improbability')):
            geometric = measure == PERPLEXITY
            ylabel = 'Geometric-mean PPPL' if geometric else f"{'Paper' if domain == 'paper' else 'Patent'} improbability (SD)"
            c = cell(fig, label_width + column_width * j, head + row_height * i, column_width, row_height)
            pick = lambda table: table[(table.domain == domain) & (table.grouping == grouping) & (table.measure == measure)]
            level = reference[(domain, measure)]
            draw_bars(c, pick(means), pick(tests), order, ylabel, geometric=geometric, reference=math.exp(level) if geometric else level,
                      reference_label=f'all\n{domain}s', labels=labels, bottom=9.5 if labels is None else 12.0, halo=labels is not None)
            letter(c, 'ABCDEF'[2 * i + j])
    return fig


def panel_title(ax, panel, title):
    """The panel letter in bold and the title of the panel, above its left edge."""
    ax.set_title(f'$\\bf{{{panel}}}$  {title}', loc='left', fontsize=TYPE['title'], pad=4)


def draw_deciles(ax, table, column, colr, label, ls='-', ms=2.6, lw=None):
    """One line across the improbability deciles, with 95 % intervals from the column `se`."""
    t = table.sort_values('improbability_decile')
    ax.errorbar(t.improbability_decile.to_numpy(float), t[column].to_numpy(), yerr=1.96 * t.se.to_numpy(), color=colr, lw=lw or LW['data'],
                ls=ls, marker='o', ms=ms, mec='white', mew=.4, elinewidth=LW['err'], capsize=0, label=label)


def decile_axis(ax):
    """The ten deciles of paper improbability on the horizontal axis, labelled at 1, 5 and 10."""
    deciles = np.arange(1, 11)
    ax.set_xlim(.4, 10.6)
    ax.set_xticks(deciles, [str(d) if d in (1, 5, 10) else '' for d in deciles])
    ax.set_xlabel('Paper improbability decile')
    ax.grid(axis='y', color=GRID, lw=LW['grid'])
    ax.set_axisbelow(True)


def funders(funder_means, rates, funded):
    """Who funds improbable papers, for the papers of the cohorts 2010-2020: (A) mean improbability of the papers that
    acknowledge each funder, in the order of the table, with 95 % intervals; bold: the eight groups and the two
    reference sets. (B) How often the papers of each decile acknowledge each group, observed over expected within year
    and field. (C) Mean five-year citation percentile by decile for papers with and without a funder."""
    print_style()
    fig = plt.figure(figsize=(FULL_WIDTH * MM, 150 * MM), layout='constrained')
    grid = fig.add_gridspec(2, 2, height_ratios=[1.6, 1])

    ax = fig.add_subplot(grid[0, :])
    y = np.arange(len(funder_means))
    mean, se = funder_means['mean'].to_numpy(), funder_means.se.to_numpy()
    single = [kind == 'funder' for kind in funder_means.kind]
    colors = [FUNDER_COLOR.get(name, GRAY if one else INK) for name, one in zip(funder_means.funder, single)]
    ax.errorbar(mean, y, xerr=1.96 * se, fmt='none', ecolor=GRAY, elinewidth=LW['err'])
    ax.scatter(mean, y, c=colors, s=[8 if one else 16 for one in single], zorder=3)
    ax.axvline(0, color=GRAY, lw=LW['ref'])
    ax.set_yticks(y, [f'{name} ({papers:,})' for name, papers in zip(funder_means.funder, funder_means.papers)], fontsize=TYPE['small'])
    for tick, one in zip(ax.get_yticklabels(), single):
        tick.set_fontweight('normal' if one else 'bold')
    ax.set_xlabel('Mean paper improbability of the funded papers (z within the cell)')
    ax.grid(axis='x', color=GRID, lw=LW['grid'])
    panel_title(ax, 'A', 'Funders by the improbability of the papers they fund (cohorts 2010–2020)')

    ax = fig.add_subplot(grid[1, 0])
    for group in FUNDER_GROUPS:
        draw_deciles(ax, rates[rates.funder == group], 'observed_over_expected', FUNDER_COLOR[group], group, ms=1.8, lw=LW['thin'])
    ax.axhline(1.0, color=GRAY, lw=LW['ref'], zorder=0)
    decile_axis(ax)
    ax.set_ylabel('Acknowledged: observed / expected')
    ax.legend(loc='upper left', fontsize=TYPE['small'], ncol=2)
    panel_title(ax, 'B', 'Funders by decile')

    ax = fig.add_subplot(grid[1, 1])
    for funding, colr, ls in (('funded', PAPER, '-'), ('not funded', GRAY, '--')):
        draw_deciles(ax, funded[funded.funding == funding], 'mean', colr, funding.capitalize(), ls=ls, ms=2.2)
    decile_axis(ax)
    ax.set_ylabel("Mean percentile (Figure 2's y)")
    ax.legend(loc='lower left', fontsize=TYPE['small'])
    panel_title(ax, 'C', 'Funded and unfunded papers')
    return fig


def team_age_summaries(contrasts, curves):
    """Figure 4 A, D under six summaries of the team's career age: the contrasts of early-career and senior teams with
    mid-career teams (A-D) and mean improbability along each summary in bins of three years (E-H)."""
    plain_style()
    order = list(SUMMARY_COLOR)
    side_color = {'paper': PAPER, 'patent': PATENT}
    fig, axes = plt.subplots(2, 4, figsize=(8.8, 5.6), gridspec_kw=dict(height_ratios=[1, 1.05], hspace=.62, wspace=.5))
    panel = iter('ABCDEFGH')
    for j, (domain, contrast) in enumerate([('paper', 'early career minus mid career'), ('paper', 'senior minus mid career'),
                                            ('patent', 'early career minus mid career'), ('patent', 'senior minus mid career')]):
        ax = axes[0, j]
        for population, dy, fill in (('all documents', .16, True), ('PPP documents', -.16, False)):
            t = contrasts[(contrasts.domain == domain) & (contrasts.population == population) & (contrasts.contrast == contrast)]
            t = t.set_index('summary').loc[order]
            y = np.arange(len(order))[::-1] + dy
            ax.errorbar(t.estimate, y, xerr=1.96 * t.se, fmt='none', ecolor=side_color[domain] if fill else INK, elinewidth=.9, zorder=2)
            ax.scatter(t.estimate, y, s=22, marker='o' if fill else 'D', facecolor=side_color[domain] if fill else 'white',
                       edgecolor=side_color[domain] if fill else INK, linewidth=.9, zorder=3)
        ax.axvline(0, color=GRAY, lw=.8, zorder=1)
        ax.set_yticks(np.arange(len(order))[::-1])
        ax.set_yticklabels(order if j == 0 else [], fontsize=7)
        ax.tick_params(axis='x', labelsize=7)
        early = contrast.startswith('early')
        ax.set_title(f"{next(panel)}  {'Papers' if domain == 'paper' else 'Patents'}\n{'early-career' if early else 'senior'} − mid-career",
                     loc='left', fontsize=7.5, fontweight='bold', linespacing=1.35)
        ax.set_xlabel('Improbability (SD)', fontsize=7)
        quiet_axes(ax)
        ax.grid(axis='x', color='#e6e5e1', lw=.6, zorder=0)
    axes[0, 0].scatter([], [], s=22, marker='o', facecolor=GRAY, edgecolor=GRAY, label='all documents')
    axes[0, 0].scatter([], [], s=22, marker='D', facecolor='white', edgecolor=INK, linewidth=.9, label='PPP documents')
    axes[0, 0].legend(frameon=False, fontsize=6.5, loc='upper center', bbox_to_anchor=(1.9, -0.28), ncol=2, handletextpad=.3, columnspacing=1.2)
    for j, (domain, population) in enumerate([('paper', 'all documents'), ('paper', 'PPP documents'), ('patent', 'all documents'),
                                              ('patent', 'PPP documents')]):
        ax = axes[1, j]
        for summary in order:
            t = curves[(curves.domain == domain) & (curves.population == population) & (curves.summary == summary)]
            t = t.sort_values('career_age')
            ax.plot(t.career_age, t['mean'], '-', color=SUMMARY_COLOR[summary], lw=1.9 if summary == order[0] else 1.1,
                    zorder=4 if summary == order[0] else 3, label=summary, solid_capstyle='round')
        ax.set_title(f"{next(panel)}  {'Papers' if domain == 'paper' else 'Patents'}, {'all' if population == 'all documents' else 'PPP'}",
                     loc='left', fontsize=7.5, fontweight='bold')
        ax.set_xlabel('Career age (years)', fontsize=7)
        if j == 0:
            ax.set_ylabel('Improbability (SD), team size held fixed', fontsize=7)
        ax.tick_params(labelsize=7)
        ax.set_xticks([0, 10, 20, 30])
        ax.set_xticklabels(['0', '10', '20', '30+'])
        quiet_axes(ax)
        ax.grid(axis='y', color='#e6e5e1', lw=.6, zorder=0)
    handles, labels = axes[1, 0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=6.8, loc='lower center', ncol=6, bbox_to_anchor=(.5, -.035), handlelength=1.6,
               columnspacing=1.3)
    return fig
