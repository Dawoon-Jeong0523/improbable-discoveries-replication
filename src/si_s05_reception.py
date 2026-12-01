"""Supplementary section S5, the parts on how improbable papers and patents are received.

The figures of those parts, in the order of the Supplementary Materials: the peak of the citation profile, hits and
failures, and longer citation windows; Figure 2 C-J under other samples, clocks and summary statistics; the hit
probabilities by citation type; the citation types at five and at ten years; and the documents published after the base
encoder. (The contrasts by field and the stock-market value of patents are tables, built in the notebook.) Each function
that draws a figure takes the tidy tables of data/si/s05_reception and returns the figure.

The figures come in two formats. The printed ones (180 mm wide, 6 to 7 point type) use style.print_style; the large
panels (18-point labels, saved trimmed) use si_s05_words.large_panel_style.
"""
import re

import math

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator, NullFormatter

from . import si_s03
from .si_s05_words import large_panel_style
from .si_s07 import PANEL_GRID, SIZE, forest, quiet_axes
from .style import CITATION_TYPE, FULL_WIDTH, GRAY, GRID, INK, LIGHT, LW, MM, PAPER, PATENT, TYPE, print_style
from .style import ax_at, canvas, letter, mm_canvas, open_axes, size_mm

DECILES = np.arange(1, 11)
DOMAIN_COLOR = {'paper': PAPER, 'patent': PATENT}
DOMAIN_NAME = {'paper': 'Paper', 'patent': 'Patent'}
# the four outcomes of Figure 2 C-J: name in the tables, short name in the figures, colour, marker
OUTCOMES = [('citations', 'C5', INK, 'o'), ('foundation', 'F5', CITATION_TYPE['F'][1], 's'),
            ('extension', 'E5', CITATION_TYPE['E'][1], 'D'), ('generalization', 'G5', CITATION_TYPE['G'][1], '^')]
SHORT = {outcome: short for outcome, short, *_ in OUTCOMES}
KIND = {'citations': 'Citation', 'foundation': 'Foundation', 'extension': 'Extension', 'generalization': 'Generalization'}


# ── the printed figures on the citation profile, hits and failures: helpers ─────────────────────────────────────────────
N_FIFTIETHS = 50
AXIS_LABEL = {'paper': 'Paper improbability decile', 'patent': 'Patent improbability decile'}
UPPER_TAIL = ['#7fcdbb', '#2c9c8a', '#01665E']       # top 10%, 5%, 1%
LOWER_TAIL = ['#d8b365', '#8C510A']                  # bottom 10%, uncited
TAILS = [('top 1%', 'Top 1%'), ('top 5%', 'Top 5%'), ('top 10%', 'Top 10%'), ('bottom 10%', 'Bottom 10%'),
         ('uncited in 5 years', 'Uncited in 5 years')]
SUBSETS = [('all papers', 'All papers'), ('articles', 'Articles'),
           ('articles, ≥ 10 references, ≥ 100 tokens', 'Articles, ≥ 10 refs, ≥ 100 tokens'),
           ('core-journal articles', 'Core-journal articles')]
OUTCOME_CLASSES = ['Uncited', 'Cited, below the median', 'Median to 90th', '90th to 99th', 'Top 1%']
WINDOW_COLOR = {'3 years': '#f3c1cf', '5 years': '#e0789a', '10 years': '#b73a63', 'all years': '#5e1030'}
TOP5 = 'top 5% of the cell, observed over expected'


def years_observed(cohorts, last_citing_year):
    """The years over which the citations of a set of cohorts are observed, shortest to longest: '2010–2015' -> '10–15'."""
    first, last = (int(year) for year in cohorts.split('–'))
    return f'{last_citing_year - last}–{last_citing_year - first}'


def new_figure(height, width=FULL_WIDTH):
    """An empty figure of the printed width, in mm; the panels are laid out by matplotlib."""
    return plt.figure(figsize=(width * MM, height * MM), layout='constrained')


def decile_axis(ax, domain='paper', label=True):
    """The ten improbability deciles on the horizontal axis, labelled at 1, 5 and 10."""
    ax.set_xlim(.4, 10.6)
    ax.set_xticks(DECILES, [str(d) if d in (1, 5, 10) else '' for d in DECILES])
    if label:
        ax.set_xlabel(AXIS_LABEL[domain])
    ax.grid(axis='y', color=GRID, lw=LW['grid'])
    ax.set_axisbelow(True)


def panel_title(ax, panel, title=None):
    """The panel letter in bold and the title of the panel, above its left edge."""
    ax.set_title(f'$\\bf{{{panel}}}$  {title}' if title else f'$\\bf{{{panel}}}$', loc='left', fontsize=TYPE['title'], pad=4)


def fiftieth_x(fiftieth):
    """The centre of a fiftieth on the decile axis."""
    return (np.asarray(fiftieth, dtype=float) - .5) / (N_FIFTIETHS / 10) + .5


def decile_line(ax, t, color, label=None, scale=1.0, ls='-', marker='o', ms=2.6):
    """One line across the deciles with its 95 % intervals; t: the ten rows of the line (improbability_decile, value, se)."""
    t = t.sort_values('improbability_decile')
    ax.errorbar(t.improbability_decile.to_numpy(float), scale * t.value.to_numpy(), yerr=1.96 * scale * t.se.to_numpy(), color=color,
                lw=LW['data'], ls=ls, marker=marker, ms=ms, mec='white', mew=.4, elinewidth=LW['err'], capsize=0, label=label)


def reference_line(ax, y=1.0):
    ax.axhline(y, color=GRAY, lw=LW['ref'], zorder=0)


def one_line(by_decile, domain, quantity, population):
    """The rows of one line of the table of decile summaries."""
    return by_decile[(by_decile.domain == domain) & (by_decile.quantity == quantity) & (by_decile.population == population)]


def draw_tails(ax, rates):
    """Observed over expected rates of the five tails on a logarithmic axis (upper tails solid, lower tails dashed)."""
    for (tail, label), colr in zip(TAILS, UPPER_TAIL[::-1] + LOWER_TAIL):
        t = rates[rates.citation_tail == tail].rename(columns={'observed_over_expected': 'value'})
        decile_line(ax, t, colr, label, ms=2.2, ls='-' if tail.startswith('top') else '--')
    ax.set_yscale('log')
    ax.yaxis.set_major_locator(FixedLocator([.5, .7, 1, 1.4, 2]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
    ax.yaxis.set_minor_formatter(NullFormatter())
    reference_line(ax)


def draw_fiftieths(ax, fiftieths, column, line, fit, colr, inner=False):
    """The fiftieths (dots), the deciles (line) and the quadratic fitted within cells (dashed), moved to the level of the
    dots. inner: the quadratic is drawn for the 2nd to the 49th fiftieth only."""
    ax.plot(fiftieth_x(fiftieths.index), fiftieths[column], 'o', ms=1.8, color=colr, alpha=.45, mec='none', label='Fiftieths')
    decile_line(ax, line, colr, 'Deciles')
    curve = fit.linear * fiftieths.mean_improbability + fit.quadratic * fiftieths.mean_improbability ** 2
    curve = curve - curve.mean() + fiftieths[column].mean()
    shown = fiftieths.index.isin(range(2, N_FIFTIETHS)) if inner else np.ones(len(fiftieths), bool)
    ax.plot(fiftieth_x(fiftieths.index[shown]), curve[shown], color=INK, lw=LW['thin'], ls='--', label='Quadratic')


# ── the citation profile at its probable end ────────────────────────────────────────────────────────────────────────
def citation_profile(by_decile, by_fiftieth, fits):
    """Papers: (A) the mean five-year citation percentile by improbability decile and by fiftieth, with the quadratic fitted
    within cells; (B) the same by decile within subsets of the papers; (C) the citation count ranked within the cell.
    A panel of a quadratic notes its turning point when the curve has a maximum inside the data, and otherwise why it
    has none."""
    print_style()
    fiftieths = by_fiftieth[by_fiftieth.domain == 'paper'].set_index('fiftieth')
    fig = new_figure(62)
    axs = fig.subplots(1, 3)
    for ax, quantity, column, ylabel, panel, title in (
            (axs[0], 'citation percentile', 'mean_citation_percentile', "Mean percentile (Figure 2's y)", 'A', 'Paper improbability and citations'),
            (axs[2], 'rank within the cell', 'mean_rank_in_cell', 'Mean rank within the cell', 'C', 'Five-year count ranked in the cell')):
        fit = fits[(fits.domain == 'paper') & (fits.outcome == quantity)].iloc[0]
        draw_fiftieths(ax, fiftieths, column, one_line(by_decile, 'paper', quantity, 'all papers'), fit, PAPER, inner=True)
        if fit.quadratic < 0 and .005 < fit.share_below_turning_point < .995:
            px = 10 * fit.share_below_turning_point + .5
            ax.axvline(px, color=GRAY, lw=LW['ref'], ls=':')
            ax.text(px + .2, .04, f'turning point at the\n{100 * fit.share_below_turning_point:.0f}th percentile',
                    transform=ax.get_xaxis_transform(), fontsize=TYPE['small'], color=GRAY, va='bottom')
        else:
            why = 'the quadratic is convex' if fit.quadratic >= 0 else 'the curve turns outside the data'
            ax.text(.03, .04, f'no turning point:\n{why}', transform=ax.transAxes, fontsize=TYPE['small'], color=GRAY, va='bottom')
        decile_axis(ax)
        ax.set_ylabel(ylabel)
        panel_title(ax, panel, title)
    axs[0].legend(loc='upper right')
    ax = axs[1]
    for (population, label), colr in zip(SUBSETS, [PAPER, '#7a1f33', '#d98ba0', GRAY]):
        decile_line(ax, one_line(by_decile, 'paper', 'citation percentile', population), colr, label, ms=2.2)
    decile_axis(ax)
    ax.set_ylabel("Mean percentile (Figure 2's y)")
    ax.legend(loc='lower left', fontsize=TYPE['small'], handlelength=1.2, borderaxespad=.2)
    panel_title(ax, 'B', 'Within subsets')
    return fig


def paper_tails(hit_rates, quantiles, classes):
    """Papers: (A) observed over expected rates of the upper and lower tails by improbability decile; (B) the quantiles of
    log(1 + citations) in each decile less the same quantile of the cell; (C) the share of each decile in five outcome
    classes."""
    print_style()
    fig = new_figure(64)
    axs = fig.subplots(1, 3)
    ax = axs[0]
    draw_tails(ax, hit_rates[hit_rates.domain == 'paper'])
    decile_axis(ax)
    ax.set_ylabel('Observed / expected in the cell')
    ax.legend(loc='center left', fontsize=TYPE['small'], ncol=1, handlelength=1.4)
    panel_title(ax, 'A', 'Both tails')

    ax = axs[1]
    fan = quantiles.pivot(index='improbability_decile', columns='citation_quantile', values='difference_from_cell')
    cmap = plt.get_cmap('RdPu')
    for i, q in enumerate(fan.columns):
        ax.plot(fan.index, fan[q], color=cmap(.3 + .7 * i / (len(fan.columns) - 1)), lw=LW['data'], marker='o', ms=2, label=f'q = {q:g}')
    reference_line(ax, 0)
    decile_axis(ax)
    ax.set_ylabel('Quantile of log(1 + count) − cell quantile')
    ax.legend(loc='lower left', fontsize=TYPE['small'], ncol=2)
    panel_title(ax, 'B', 'Quantile profile')

    ax = axs[2]
    shares = classes.pivot(index='improbability_decile', columns='outcome_class', values='share')[OUTCOME_CLASSES]
    bottom = np.zeros(len(shares))
    for (name, share), colr in zip(shares.items(), [LOWER_TAIL[1], LOWER_TAIL[0], '#e0e0e0', UPPER_TAIL[0], UPPER_TAIL[2]]):
        ax.bar(shares.index, share, bottom=bottom, color=colr, width=.8, label=name, lw=0)
        bottom += share.to_numpy()
    ax.set_xlim(.4, 10.6)
    ax.set_xticks(DECILES, [str(d) if d in (1, 5, 10) else '' for d in DECILES])
    ax.set_xlabel(AXIS_LABEL['paper'])
    ax.set_ylabel('Share of the decile')
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.25), fontsize=TYPE['small'], ncol=2)
    panel_title(ax, 'C', 'Outcome classes')
    return fig


def patent_risk(by_decile, by_fiftieth, fits, hit_rates, windows):
    """Patents: (A) the mean citation percentile by decile and fiftieth with the quadratic; (B) the mean count relative to
    the cell and (C) the spread of the rank, for patents and papers; (D) hits and failures, observed over expected;
    (E) mean against standard deviation of log(1 + citations), one point per decile; (F) the mean rank on longer windows."""
    print_style()
    fiftieths = by_fiftieth[by_fiftieth.domain == 'patent'].set_index('fiftieth')
    fig = new_figure(100)
    axs = fig.subplots(2, 3)
    ax = axs[0, 0]
    fit = fits[(fits.domain == 'patent') & (fits.outcome == 'citation percentile')].iloc[0]
    draw_fiftieths(ax, fiftieths, 'mean_citation_percentile', one_line(by_decile, 'patent', 'citation percentile', 'all patents'), fit, PATENT)
    decile_axis(ax, 'patent', label=False)
    ax.set_ylabel("Mean percentile (Figure 2's y)")
    ax.legend(loc='best', fontsize=TYPE['small'])
    panel_title(ax, 'A', 'Patent improbability and citations')

    for ax, quantity, level, ylabel, panel, title in (
            (axs[0, 1], 'count relative to the cell', 1.0, 'Mean count, relative to the cell (×)', 'B', 'Mean count'),
            (axs[0, 2], 'SD of the rank within the cell', 1 / math.sqrt(12), 'SD of the rank within the cell', 'C', 'Spread')):
        decile_line(ax, one_line(by_decile, 'patent', quantity, 'all patents'), PATENT, 'Patents', ms=2.2)
        decile_line(ax, one_line(by_decile, 'paper', quantity, 'all papers'), PAPER, 'Papers', ms=2.2, ls='--')
        reference_line(ax, level)                        # the cell's mean count; the SD of a uniform rank
        decile_axis(ax, 'patent', label=False)
        ax.set_ylabel(ylabel)
        ax.legend(loc='best', fontsize=TYPE['small'])
        panel_title(ax, panel, title)

    ax = axs[1, 0]
    draw_tails(ax, hit_rates[hit_rates.domain == 'patent'])
    decile_axis(ax, 'patent')
    ax.set_ylabel('Observed / expected in the cell')
    ax.legend(loc='best', fontsize=TYPE['small'])
    panel_title(ax, 'D', 'Both tails')

    ax = axs[1, 1]
    for domain, population, label in (('paper', 'all papers', 'Papers'), ('patent', 'all patents', 'Patents')):
        xs = one_line(by_decile, domain, 'log count minus the cell mean', population).set_index('improbability_decile').value.sort_index()
        ys = one_line(by_decile, domain, 'SD of the log count', population).set_index('improbability_decile').value.sort_index()
        ax.plot(xs, ys, color=DOMAIN_COLOR[domain], lw=LW['thin'], marker='o', ms=2.4, label=label)
        for d in (1, 10):
            ax.annotate(str(d), (xs[d], ys[d]), xytext=(3, 3), textcoords='offset points', fontsize=TYPE['small'], color=DOMAIN_COLOR[domain])
    ax.set_xlabel('Return: mean log(1 + count) − cell mean')
    ax.set_ylabel('Risk: SD of log(1 + count) in the cell')
    ax.grid(color=GRID, lw=LW['grid'])
    ax.legend(loc='best', fontsize=TYPE['small'])
    panel_title(ax, 'E', 'Risk and return by decile')

    ax = axs[1, 2]
    patents = windows[(windows.domain == 'patent') & (windows.quantity == 'rank within the cell')]
    for window, colr in zip(patents.window.drop_duplicates(), ['#9ecae1', '#4292c6', '#08306b']):
        decile_line(ax, patents[patents.window == window], colr, window, ms=2.2)
    decile_axis(ax, 'patent')
    ax.set_ylabel('Mean rank within the cell')
    ax.legend(loc='best', fontsize=TYPE['small'])
    panel_title(ax, 'F', f"Windows (filings {patents.cohorts.iloc[0].replace('filed ', '')})")
    return fig


def paper_windows(windows, delayed):
    """Papers over longer windows: (A-D) the mean rank within the cell of the citations of the first three, five and ten
    years and of all years, for four sets of cohorts, each titled with the years over which its citations are observed;
    (E) the top-5 % rate on the same windows for the first set (solid) and the last (dotted); (F) the share of citations
    that arrive in years 6-10; (G) the papers with the highest sleeping-beauty coefficients; (H) the papers never cited.
    The last citing year is read from the label of the patents' longest window in `windows` ("all years to ...")."""
    print_style()
    last_citing_year = max(int(year) for year in re.findall(r'all years to (\d{4})', ' '.join(windows.window.unique())))
    papers = windows[windows.domain == 'paper']
    ranks, top5 = papers[papers.quantity == 'rank within the cell'], papers[papers.quantity == TOP5]
    cohort_sets = list(ranks.cohorts.drop_duplicates())
    first, last = cohort_sets[0], cohort_sets[-1]        # the shortest and the longest record
    fig = new_figure(104)
    axs = fig.subplots(2, 4)
    lowest, highest = float((ranks.value - 1.96 * ranks.se).min()), float((ranks.value + 1.96 * ranks.se).max())
    for ax, cohorts, panel in zip(axs[0], cohort_sets, 'ABCD'):
        for window, colr in WINDOW_COLOR.items():
            decile_line(ax, ranks[(ranks.cohorts == cohorts) & (ranks.window == window)], colr, window, ms=2.2)
        decile_axis(ax, label=False)
        ax.set_ylim(lowest - .01, highest + .01)
        if panel == 'A':
            ax.set_ylabel('Mean rank within the cell')
        panel_title(ax, panel, f'{cohorts} ({years_observed(cohorts, last_citing_year)} years)')
    axs[0, 0].legend(loc='lower left', fontsize=TYPE['small'])

    ax = axs[1, 0]
    for window, colr in WINDOW_COLOR.items():
        decile_line(ax, top5[(top5.cohorts == first) & (top5.window == window)], colr, window, ms=2.2)
        decile_line(ax, top5[(top5.cohorts == last) & (top5.window == window)], colr, None, ms=2.2, ls=':', marker='s')
    reference_line(ax)
    decile_axis(ax)
    ax.set_ylabel('Top 5% of the cell: observed / expected')
    ax.legend(handles=[Line2D([], [], color=INK, lw=LW['data'], marker='o', ms=2.2, label=first),
                       Line2D([], [], color=INK, lw=LW['data'], ls=':', marker='s', ms=2.2, label=last)],
              loc='lower left', fontsize=TYPE['small'])
    panel_title(ax, 'E', 'Top 5% by window')

    for ax, quantity, colr, scale, level, ylabel, panel, title in (
            (axs[1, 1], 'late share (years 6–10) minus the cell mean', PAPER, 100, 0, 'Share in years 6–10 − cell mean (points)', 'F', 'Late citations'),
            (axs[1, 2], 'top 5% beauty coefficient, observed over expected', PAPER, 1.0, 1.0, 'Observed / expected in the cell', 'G',
             'Top 5% beauty coefficient'),
            (axs[1, 3], 'never cited, observed over expected', LOWER_TAIL[1], 1.0, 1.0, 'Observed / expected in the cell', 'H',
             'Never cited by the end of the data')):
        decile_line(ax, delayed[delayed.quantity == quantity], colr, scale=scale)
        reference_line(ax, level)
        decile_axis(ax)
        ax.set_ylabel(ylabel)
        panel_title(ax, panel, title)
    return fig


# ── Figure 2 C-J under other samples, clocks and summary statistics: the large panels ───────────────────────────────────
# each list: (name of the check in the tables, label in the legend)
CHECK_COLORS = list(plt.cm.tab10.colors)
PAPER_SAMPLES = [('main', '≥ 1 reference (main)'), ('every document', 'Every paper'),
                 ('papers: articles only', 'Articles only'), ('papers: articles with ≥ 5 references', 'Articles, ≥ 5 references'),
                 ('the citing-profile sample', 'Citing-profile sample'),
                 ('C5 percentile ranked within the cells of improbability', 'Percentile within improbability cells')]
PATENT_SAMPLES = [('main', '≥ 1 reference (main)'), ('every document', 'Every patent'),
                  ('deciles within filing year × CPC subclass', 'Deciles within CPC subclass'), ('patents: ≥ 5 references', '≥ 5 references'),
                  ('the citing-profile sample', 'Citing-profile sample'), ('period: patents filed 1980-1989', 'Filed 1980–1989'),
                  ('period: patents filed 1990-1999', 'Filed 1990–1999'), ('period: patents filed 2000-2013', 'Filed 2000–2013'),
                  ('period: patents filed 2014-2020 (windows incomplete)', 'Filed 2014–2020 (windows incomplete)')]
PROFILE_SAMPLES = [('main', 'Citing-profile sample (main: ≥ 5 references, ≥ 5 citers or neighbours)'),
                   ('every document', 'The same, deciles over every document'),
                   ('citing profile: every document with a citer (no minimum)', 'Every document with a citer (≥ 1 reference)'),
                   ('citing profile: articles with a citer', 'Articles with a citer (papers)'),
                   ('citing profile: ≥ 10 references, ≥ 10 citers or neighbours', '≥ 10 references, ≥ 10 citers or neighbours')]
CLOCKS = [('main', 'Filing (main)', PATENT, '-'), ('clock: grant', 'Grant', INK, '--'), ('clock: public', 'Public', GRAY, '-.'),
          ('clock: grant, grant citations only', 'Grant, grant citations only', LIGHT, ':')]
COMPOSITION = [('share_without_references', 'without references', PAPER), ('share_uncited', 'uncited in 5 years', GRAY),
               ('share_in_citing_profile_sample', 'in the citing-profile sample', INK), ('share_articles', 'articles', LIGHT)]


def panel_heading(ax, text, color=None, pad=None):
    """The heading of a large panel, bold, above its left edge."""
    ax.set_title(text, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', **({'color': color} if color else {}),
                 **({'pad': pad} if pad else {}))


def one_profile(profiles, check, domain, outcome):
    """The ten decile means of one outcome under one check."""
    t = profiles[(profiles.check == check) & (profiles.domain == domain) & (profiles.outcome == outcome)]
    return t.sort_values('improbability_decile')


def change_lines(ax, profiles, domain, outcome, checks, legend=True):
    """Each check's change from decile 1 with the 95 % band of its decile means; the first check (main) in ink.

    checks: [(name of the check in the table, label in the legend)]; a check that the domain does not have is left out."""
    have = set(profiles.check[(profiles.domain == domain) & (profiles.outcome == outcome)])
    checks = [(check, label) for check, label in checks if check in have]
    for k, (check, label) in enumerate(checks):
        d = one_profile(profiles, check, domain, outcome)
        y = d['mean'].to_numpy() - d['mean'].iloc[0]
        colr = INK if k == 0 else CHECK_COLORS[(k - 1) % 10]
        ax.fill_between(d.improbability_decile, y - 1.96 * d.se, y + 1.96 * d.se, color=colr, alpha=.12, lw=0)
        ax.plot(d.improbability_decile, y, '-o', color=colr, lw=2.6 if k == 0 else 1.6, ms=3.5, label=label, zorder=3 if k == 0 else 2)
    ax.axhline(0, color=GRAY, lw=.8)
    ax.set_xticks(range(1, 11))
    ax.set_xlabel(f'{DOMAIN_NAME[domain]} improbability decile')
    ax.set_ylabel(f'{SHORT[outcome]} percentile\n(change from decile 1)')
    ax.grid(axis='y', color=PANEL_GRID)
    quiet_axes(ax)
    if legend:
        ax.legend(frameon=False, fontsize=SIZE['legend'] - 2, loc='best')


def tail_checks(contrasts):
    """Deciles 8-10 minus deciles 1-3 of the four outcomes under every check, with 95 % intervals: papers (left) and
    patents (right). The first row is the estimate of Figure 2; dotted lines mark its values."""
    large_panel_style()
    order = list(contrasts.check.drop_duplicates())
    fig = plt.figure(figsize=(21, 11))
    axes = fig.subplots(1, 2, gridspec_kw={'wspace': 1.0})
    for ax, domain in zip(axes, ('paper', 'patent')):
        t = contrasts[contrasts.domain == domain].set_index(['check', 'outcome'])
        checks = [check for check in order if check in t.index.get_level_values('check')]
        rows = [(check,
                 {outcome: (t.loc[(check, outcome), 'difference'], t.loc[(check, outcome), 'se']) for outcome, *_ in OUTCOMES if (check, outcome) in t.index})
                for check in checks]
        forest(ax, rows, 'Deciles 8–10 minus 1–3 (percentile)', OUTCOMES, values=False)
        panel_heading(ax, 'Papers' if domain == 'paper' else 'Patents (filing clock)', DOMAIN_COLOR[domain], pad=34)
    return fig


def citation_samples(profiles, composition):
    """The citation profiles by sample: the change of the citation percentile from decile 1 for papers (left) and patents
    (right), and who is in each paper decile (middle)."""
    large_panel_style()
    fig = plt.figure(figsize=(24, 6.5))
    a, b, c = fig.subplots(1, 3, gridspec_kw={'wspace': .38})
    change_lines(a, profiles, 'paper', 'citations', PAPER_SAMPLES)
    panel_heading(a, 'Papers: C5 by sample', PAPER)
    for population, ls, name in (('papers with ≥ 1 reference', '-', '≥ 1 reference (main)'), ('every paper', '--', 'every paper')):
        t = composition[composition.population == population].set_index('improbability_decile').sort_index()
        for column, label, colr in COMPOSITION:
            if (column == 'share_without_references') != (population == 'every paper'):
                continue
            b.plot(t.index, 100 * t[column], ls=ls, marker='o', color=colr, lw=2, ms=3.5, label=f'{label} ({name})')
    b.set_xticks(range(1, 11))
    b.set_xlabel('Paper improbability decile')
    b.set_ylabel('% of the papers')
    b.set_ylim(0, 100)
    b.legend(frameon=False, fontsize=SIZE['legend'] - 2, loc='center left')
    b.grid(axis='y', color=PANEL_GRID)
    quiet_axes(b)
    panel_heading(b, 'Papers: who is in each decile', PAPER)
    change_lines(c, profiles, 'patent', 'citations', PATENT_SAMPLES)
    panel_heading(c, 'Patents: C5 by sample and period', PATENT)
    return fig


def citing_profile_samples(profiles):
    """The citer shares by citing-profile sample: the change from decile 1 of the percentile of the Foundation, Extension
    and Generalization shares, papers (top) and patents (bottom)."""
    large_panel_style()
    fig = plt.figure(figsize=(22, 11))
    axes = fig.subplots(2, 3, gridspec_kw={'wspace': .32, 'hspace': .42})
    for i, domain in enumerate(('paper', 'patent')):
        for j, outcome in enumerate(('foundation', 'extension', 'generalization')):
            change_lines(axes[i, j], profiles, domain, outcome, PROFILE_SAMPLES, legend=False)
            panel_heading(axes[i, j], f'{DOMAIN_NAME[domain]} {KIND[outcome]}', DOMAIN_COLOR[domain])
    fig.legend(*axes[0, 0].get_legend_handles_labels(), loc='lower center', bbox_to_anchor=(.5, .95), ncol=2, frameon=False,
               fontsize=SIZE['legend'])
    return fig


def patent_clocks(profiles):
    """The patent panels of Figure 2 on the filing, grant and public clocks and on the grant clock with grant citations only
    (bands: 95 % intervals)."""
    large_panel_style()
    fig = plt.figure(figsize=(27, 5.8))
    axes = fig.subplots(1, 4, gridspec_kw={'wspace': .34})
    for ax, (outcome, short, *_) in zip(axes, OUTCOMES):
        for check, label, colr, ls in CLOCKS:
            d = one_profile(profiles, check, 'patent', outcome)
            ax.fill_between(d.improbability_decile, d['mean'] - 1.96 * d.se, d['mean'] + 1.96 * d.se, color=colr, alpha=.15, lw=0)
            ax.plot(d.improbability_decile, d['mean'], ls=ls, color=colr, lw=2, marker='o', ms=3.5, label=label)
        ax.set_xticks(range(1, 11))
        ax.set_xlabel('Patent improbability decile')
        ax.set_ylabel(f'{short} percentile')
        panel_heading(ax, f'Patent {KIND[outcome]}')
        ax.grid(axis='y', color=PANEL_GRID)
        quiet_axes(ax)
    axes[0].legend(frameon=False, fontsize=SIZE['legend'] - 1, loc='best')
    return fig


# ── the median in place of the mean, and other summaries of the token scores ────────────────────────────────────────────
MEDIAN_COLUMNS = [('citations', 'Citations (C5)'), ('foundation', 'Foundation (F5)'), ('extension', 'Extension (E5)'),
                  ('generalization', 'Generalization (G5)')]
# the statistic of the token scores from which improbability is formed: name in the table, label, colour (the mean in its own
# hue; the percentiles on one blue ramp, light to dark)
STATISTICS = [('mean', 'Mean (manuscript)', '#eb6834'), ('10th percentile', '10th percentile', '#86b6ef'),
              ('25th percentile', '25th percentile', '#5598e7'), ('median', 'Median', '#2a78d6'),
              ('75th percentile', '75th percentile', '#1c5cab'), ('90th percentile', '90th percentile', '#104281')]


def median_percentile(profiles, contrasts):
    """Figure 2 C-J with the median percentile of each decile in place of the mean: papers above patents, the pooled line
    in black and a line per field or CPC section, with the test of deciles 8-10 against 1-3 for every line. The panels are
    drawn by the functions of si_s03 that draw its decile figures."""
    print_style()
    view = si_s03._view(profiles.rename(columns={'outcome': 'measure', 'median': 'mean'}), contrasts.rename(columns={'outcome': 'measure'}))
    view['columns'] = [si_s03.column(outcome, head, 'Median percentile') for outcome, head in MEDIAN_COLUMNS]
    return si_s03.decile_figure(view)


def token_statistics(profiles):
    """The pooled profiles of Figure 2 C-J, papers above patents, with improbability formed from the mean of an abstract's
    token scores (orange) and from five of their percentiles (blue, light to dark)."""
    print_style()
    fig, axes = plt.subplots(2, 4, figsize=(7.2, 3.9), sharex=True, constrained_layout=True)
    for i, domain in enumerate(('paper', 'patent')):
        for j, (outcome, short, *_) in enumerate(OUTCOMES):
            ax = axes[i, j]
            for statistic, _, colr in STATISTICS:
                t = profiles[(profiles.statistic == statistic) & (profiles.domain == domain) & (profiles.outcome == outcome)]
                main = statistic == 'mean'
                ax.plot(t.improbability_decile, t['mean'], color=colr, lw=2.0 if main else 1.2, zorder=3 if main else 2,
                        marker='o' if main else None, ms=2.5)
            ax.set_title(f"{'Papers' if domain == 'paper' else 'Patents'}: {short}", loc='left')
            ax.set_xticks([1, 4, 7, 10])
            ax.grid(axis='y', color='#e4e3df', lw=.5)
            for side in ('top', 'right'):
                ax.spines[side].set_visible(False)
            if j == 0:
                ax.set_ylabel('Mean percentile')
            if i == 1:
                ax.set_xlabel('Improbability decile')
    handles = [Line2D([], [], color=colr, lw=2.0 if statistic == 'mean' else 1.2, marker='o' if statistic == 'mean' else None, ms=2.5,
                      label=label) for statistic, label, colr in STATISTICS]
    fig.legend(handles=handles, loc='outside upper center', ncol=len(STATISTICS), frameon=False)
    return fig


# ── the citation types at five and at ten years ─────────────────────────────────────────────────────────────────────────
WINDOW_PAIRS = ((3, 5), (5, 10), (3, 10))            # the pairs of windows compared: (shorter, longer), in years
TYPES = {'foundation': 'Foundation', 'extension': 'Extension', 'generalization': 'Generalization'}
TYPE_COLOR = {'foundation': CITATION_TYPE['F'][1], 'extension': CITATION_TYPE['E'][1], 'generalization': CITATION_TYPE['G'][1]}
DOMAINS = {'paper': dict(label='Papers', color=PAPER, group_name='field'), 'patent': dict(label='Patents', color=PATENT, group_name='Section')}
CELLS = 20                                           # cells per axis of the joint distribution of two percentiles
MIN_COLUMN = .002                                    # a column needs this part of the documents to be drawn


def one_pair(table, domain, citation_type, shorter, longer):
    """The rows of one citation type of one domain at one pair of windows."""
    return table[(table.domain == domain) & (table.citation_type == citation_type) & (table.shorter_window == shorter)
                 & (table.longer_window == longer)]


def window_rank_agreement(windows, by_group):
    """Do documents keep their rank on a citation type from one window to another? Spearman's correlation within cells of
    a document's percentile at two windows: all documents (large dots) and each field or CPC section (small dots)."""
    print_style()
    fig, axes = plt.subplots(1, 2, figsize=(FULL_WIDTH * MM, 66 * MM), constrained_layout=True, sharey=True)
    offset = {'foundation': -.24, 'extension': 0., 'generalization': .24}
    for ax, (domain, v) in zip(axes, DOMAINS.items()):
        for k, (a, b) in enumerate(WINDOW_PAIRS):
            for m in TYPES:
                g = one_pair(by_group, domain, m, a, b)
                r = one_pair(windows, domain, m, a, b).iloc[0]
                ax.scatter(np.full(len(g), k + offset[m]), g.rank_correlation, s=5, color=TYPE_COLOR[m], alpha=.35, lw=0, zorder=2)
                ax.scatter([k + offset[m]], [r.rank_correlation], s=24, color=TYPE_COLOR[m], edgecolor='white', lw=.5, zorder=3,
                           label=TYPES[m] if k == 0 else None)
                ax.text(k + offset[m], np.nanmax([g.rank_correlation.max(), r.rank_correlation]) + .025, f'{r.rank_correlation:.2f}',
                        ha='center', va='bottom', fontsize=TYPE['small'], color=TYPE_COLOR[m])
        ax.set_xticks(range(len(WINDOW_PAIRS)))
        ax.set_xticklabels([f'{a} and {b} years' for a, b in WINDOW_PAIRS])
        ax.set_xlim(-.55, len(WINDOW_PAIRS) - .45)
        ax.set_ylim(0, 1.02)
        ax.grid(axis='y')
        ax.set_axisbelow(True)
        ax.set_title(f"{v['label']} (small dots: each {v['group_name']})", color=v['color'], fontweight='bold')
    axes[0].set_ylabel("Rank correlation within cells\n(the document's percentile at the two windows)")
    axes[1].legend(loc='lower left', ncol=3, columnspacing=.9, handletextpad=.2)
    return fig


def window_transitions(cells, windows, shorter=5, longer=10):
    """From one window to a longer one: for each citation type, the distribution of a document's percentile at the longer
    window (rows) given its percentile at the shorter one (columns; each column sums to one), and the mean percentile at
    the longer window (line); dashed: no change. Papers above patents. A column that holds less than MIN_COLUMN of the
    documents is left blank."""
    print_style()
    cmap = LinearSegmentedColormap.from_list('ink', ['#ffffff', '#c9d3e0', '#6b84a8', '#1f3552'])
    fig, axes = plt.subplots(2, 3, figsize=(FULL_WIDTH * MM, 122 * MM), constrained_layout=True, sharex=True, sharey=True)
    centers = (np.arange(CELLS) + .5) / CELLS
    for i, (domain, v) in enumerate(DOMAINS.items()):
        for j, m in enumerate(TYPES):
            ax = axes[i, j]
            t = one_pair(cells, domain, m, shorter, longer)
            documents, sums = np.zeros((CELLS, CELLS)), np.zeros((CELLS, CELLS))
            documents[t.cell_longer.to_numpy() - 1, t.cell_shorter.to_numpy() - 1] = t.documents.to_numpy()
            sums[t.cell_longer.to_numpy() - 1, t.cell_shorter.to_numpy() - 1] = t.percentile_longer_sum.to_numpy()
            column = documents.sum(axis=0)
            keep = column >= MIN_COLUMN * documents.sum()
            shares = np.full_like(documents, np.nan)
            shares[:, keep] = documents[:, keep] / column[keep]
            im = ax.imshow(shares, origin='lower', extent=[0, 1, 0, 1], cmap=cmap, vmin=0, vmax=.6, aspect='auto', interpolation='nearest')
            ax.plot([0, 1], [0, 1], color=GRAY, lw=LW['ref'], ls='--')
            ax.plot(centers[keep], sums[:, keep].sum(axis=0) / column[keep], color=INK, lw=LW['data'], marker='o', ms=1.6)
            r = one_pair(windows, domain, m, shorter, longer).iloc[0]
            top = 'top tenth' if r.top_tenth >= .05 else f'top {100 * r.top_tenth:.1f}% (ties)'       # the documents above the 90th
            ax.text(.04, .96, f'r = {r.rank_correlation:.2f}\n{top} stays: {100 * r.top_tenth_stays:.0f}%', transform=ax.transAxes, va='top',
                    fontsize=TYPE['small'], bbox=dict(facecolor='white', edgecolor='none', alpha=.8, pad=1.2))
            ax.set_xticks([0, .5, 1])
            ax.set_yticks([0, .5, 1])
            ax.set_xticklabels(['0', '50', '100'])
            ax.set_yticklabels(['0', '50', '100'])
            ax.set_title(f"{v['label']}: {TYPES[m]}", color=TYPE_COLOR[m], fontweight='bold')
            if i == 1:
                ax.set_xlabel(f'Percentile at {shorter} years')
            if j == 0:
                ax.set_ylabel(f'Percentile at {longer} years')
    bar = fig.colorbar(im, ax=axes, shrink=.5, pad=.015, ticks=[0, .2, .4, .6])
    bar.set_label(f"Part of the column's documents (each column: one slice of the {shorter}-year percentile)")
    bar.ax.set_yticklabels(['0', '20%', '40%', '≥ 60%'])
    return fig


# ── before and after the release of BERT-base ───────────────────────────────────────────────────────────────────────────
PERIOD_COLOR = {'before BERT': GRAY, 'after BERT': INK}
BERT_TITLE = {'citations': 'citations', 'foundation': 'Foundation', 'extension': 'Extension', 'generalization': 'Generalization'}


def post_bert(profiles, domain):
    """The decile profiles of the four outcomes before and after the release of BERT-base (95 % intervals)."""
    print_style()
    profiles = profiles[profiles.domain == domain]
    fig, axes = plt.subplots(1, 4, figsize=(FULL_WIDTH * MM, 50 * MM), constrained_layout=True)
    for j, (outcome, title) in enumerate(BERT_TITLE.items()):
        ax = axes[j]
        for period, color in PERIOD_COLOR.items():
            t = profiles[(profiles.outcome == outcome) & (profiles.period == period)]
            if t.empty:
                continue
            ax.plot(t.improbability_decile, t['mean'], color=color, lw=LW['data'], marker='o', ms=2.2, label=period)
            ax.fill_between(t.improbability_decile, t['mean'] - 1.96 * t.se, t['mean'] + 1.96 * t.se, color=color, alpha=.18, lw=0)
        ax.set_xticks([1, 5, 10])
        ax.set_xlabel(f'{DOMAIN_NAME[domain]} improbability decile')
        ax.set_title(f'{DOMAIN_NAME[domain]}s: {title}')
        if j == 0:
            ax.set_ylabel('Mean percentile')
            ax.legend(loc='best')
    return fig


# ── hits: the probability of the top 5% of the cell on every outcome, and on the citation-type shares within
# strata of five-year citations
FMT_PROB = lambda v, _: f'{100 * v:g}%'
STRATA_COLOR = {'1-4': '#c6dbef', '5-9': '#6baed6', '10-24': '#2171b5', '25 or more': '#08306b'}   # few to many citations
HIT_TYPES = {'foundation': 'Foundation (F5)', 'extension': 'Extension (E5)', 'generalization': 'Generalization (G5)'}


def hit_probability(profiles, contrasts):
    """Figure 2 C-J with the probability of a hit (the top 5 % of the cell) in place of the mean percentile: papers above
    patents, the pooled line in black and a line per field or CPC section, with the test of deciles 8-10 against 1-3."""
    print_style()
    view = si_s03._view(profiles.rename(columns={'outcome': 'measure', 'hit_probability': 'mean'}), contrasts.rename(columns={'outcome': 'measure'}))
    view['columns'] = [si_s03.column(outcome, head, 'Hit probability', FMT_PROB, .05) for outcome, head in MEDIAN_COLUMNS]
    return si_s03.decile_figure(view)


def hit_types_by_citations(profiles):
    """The hit probability of the Foundation, Extension and Generalization shares by decile, within strata of five-year
    citations: papers above, patents below (180 x 104 mm)."""
    print_style()
    fig = canvas(FULL_WIDTH, 104)
    W, H = size_mm(fig)
    L, R, T, B, GX, GY = 15.0, 2.0, 7.5, 17.0, 7.0, 7.5
    pw, ph = (W - L - R - 2 * GX) / 3, (H - T - B - GY) / 2
    mm = mm_canvas(fig)
    for i, (domain, name) in enumerate((('paper', 'Papers'), ('patent', 'Patents'))):
        for j, (outcome, head) in enumerate(HIT_TYPES.items()):
            x0, y0 = L + j * (pw + GX), B + (1 - i) * (ph + GY)
            ax = ax_at(fig, x0, y0, pw, ph)
            for stratum, colr in STRATA_COLOR.items():
                t = profiles[(profiles.domain == domain) & (profiles.outcome == outcome) & (profiles.citations_5y == stratum)].sort_values('improbability_decile')
                ax.plot(t.improbability_decile, 100 * t.hit_probability, '-o', color=colr, lw=LW['data'], ms=2.0, mec='white', mew=.3, label=stratum)
            ax.axhline(5, color=GRAY, lw=LW['ref'], ls=(0, (3, 2)), zorder=1)
            ax.set_xlim(.5, 10.5); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
            ax.yaxis.set_major_locator(MaxNLocator(nbins=5, steps=[1, 2, 2.5, 5, 10]))
            ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}%'))
            open_axes(ax, grid='y')
            if i == 0:
                mm.text(x0, H - 2.0, head, ha='left', va='top', fontsize=TYPE['title'], fontweight='bold')
            if j == 0:
                ax.set_ylabel(f'{name}: hit probability')
            if i == 1:
                ax.set_xlabel('Improbability decile')
            letter(fig, 'ABCDEF'[3 * i + j], x0 - 6.5, H - y0 - ph - 4.5)   # above the tick labels
    fig.legend(*ax.get_legend_handles_labels(), loc='lower center', bbox_to_anchor=(.5, 0), ncol=4, frameon=False,
               title='Five-year citations', title_fontsize=TYPE['small'], fontsize=TYPE['small'], handlelength=1.6, columnspacing=1.4)
    return fig
