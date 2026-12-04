"""Supplementary section S8: examiner-added citations, the analyses behind Figure 4I.

Three figures. `examiner_windows` draws Figure 4I and its inset on the five- and ten-year windows. `examiner_clocks`
draws the examiner-added share on the filing, grant and public clocks. `paired_paper_improbability` sets the examiner-added
share of the patents of patent-paper pairs (PPP patents) against the improbability of the paired paper, and splits the
additional citations that go with it by who added them. Each function takes tidy tables of data/si/s08_examiners and
returns the figure.

A citation's source is who added it, as PatentsView records it: the examiner, the applicant or another source. The
examiner-added share of a patent is the percent of its citations of recorded source that examiners added.

`examiner_windows` is drawn at its printed size with the settings of `style.print_style`. The other two are large panels
with the settings of `si_style` and are saved trimmed.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator

from .stats import signed, stars, stars_ns
from .style import (CITING_PAPERS, DASH, GRAY, INK, LW, MS, PAPER, PATENT, TYPE, ax_at, canvas, cell, letter, mm_canvas, open_axes,
                    print_style, register_fonts, size_mm, text_width_mm)

# the three groups of patents: name in the tables, name in the legend, colour, marker, short name
GROUPS = [('PPP patents', 'PPP patents', PATENT, 'o', 'PPP'), ('non-PPP patents citing papers', 'Non-PPP patents citing papers', CITING_PAPERS, 'D', 'Citing papers'),
          ('other patents', 'Other patents', GRAY, 's', 'Other')]
WINDOWS = [(5, '-'), (10, DASH)]              # years, line style

SIZE = dict(label=18, legend=12, tick=12, note=12, inset=11)   # font sizes of the large panels (points)
GRID = '#eeeeee'
CLOCKS = (('filing', 'Filing (main)'), ('grant', 'Grant'), ('public', 'Public'))
# the three recorded sources of a citation: name in the table, name in the figure
SOURCES = [('examiner', 'Added by the examiner'), ('applicant', 'Added by the applicant'), ('other', 'Other recorded source')]
ROW_LINE = dict(color=GRAY, lw=0.8, ls=(0, (1.5, 2.5)), alpha=0.7, zorder=0)
ROW_SHADE = '#f1f1f1'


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


def quiet_axes(ax):
    """Hide the top and right spines."""
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)


def draw_windows(c, deciles, slopes, ylabel, unit, legend):
    """One measure of Figure 4I on both windows: its mean per decile of the patent's own improbability by group, five years
    solid, ten years dashed, bands 95 %; under the lines the slopes per SD of the pooled model."""
    W, H = size_mm(c)
    ax = ax_at(c, 11.5, 9.0, W - 11.5 - 1.5, H - 9.0 - 2.5)
    for years, ls in WINDOWS:
        for group, lab, colr, mk, _ in GROUPS:
            d = deciles[(deciles.window_years == years) & (deciles.group == group)].sort_values('improbability_decile')
            ax.fill_between(d.improbability_decile, d['mean'] - 1.96 * d.se, d['mean'] + 1.96 * d.se, color=colr, alpha=.10, lw=0)
            ax.plot(d.improbability_decile, d['mean'], ls=ls, marker=mk, ms=MS['small'], lw=LW['data'], color=colr,
                    mfc=colr if ls == '-' else 'white', mew=.6)
    lo, hi = float((deciles['mean'] - 1.96 * deciles.se).min()), float((deciles['mean'] + 1.96 * deciles.se).max())
    rows = [(group, short, colr) for group, _, colr, _, short in GROUPS]
    room_top, room_bottom = (2.9 * len(rows) + 1.2 if legend else 1.5), 2.7 * (len(rows) + 2) + .6
    per_mm = (hi - lo) / (H - 9.0 - 2.5 - room_top - room_bottom)
    ax.set_ylim(lo - room_bottom * per_mm, hi + room_top * per_mm)
    ax.set_xlim(.6, 10.4)
    ax.set_xticks(range(1, 11))
    ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    ax.set_yticks([v for v in MaxNLocator(nbins=5).tick_values(lo, hi) if lo - 2 * per_mm <= v <= hi + 2 * per_mm])      # the lines' range only
    ax.set_xlabel('Patent improbability decile', labelpad=1.5)
    ax.set_ylabel(ylabel)
    open_axes(ax, grid='y')
    if legend:
        handles = [Line2D([], [], color=colr, lw=LW['data'], marker=mk, ms=MS['small'], label=lab) for _, lab, colr, mk, _ in GROUPS]
        ax.legend(handles=handles, loc='upper left', ncol=1, handlelength=2.0, borderaxespad=.1, fontsize=TYPE['small'])
    by_window = {years: slopes[slopes.window_years == years].set_index('term') for years, _ in WINDOWS}
    mm = mm_canvas(c)
    x_r = [W - 17.0, W - 2.5]
    x_l = x_r[0] - 12.5 - max(text_width_mm(c, short, TYPE['small'], 'bold') for _, short, _ in rows)
    y0 = 9.0 + .8 + 2.7 * len(rows)
    mm.text(x_l, y0 + 2.7, f'Per SD of improbability, within cell ({unit})', fontsize=TYPE['small'], color=INK, va='bottom')
    for x_, (years, ls) in zip(x_r, WINDOWS):
        mm.text(x_, y0 + .1, f'{years}-year', fontsize=TYPE['small'], color=INK, ha='right', va='bottom')
        x_line = x_ - text_width_mm(c, f'{years}-year', TYPE['small']) - 1.0
        mm.plot([x_line - 4.2, x_line], [y0 + 1.1, y0 + 1.1], color=INK, lw=LW['data'], ls=ls)
    for i, (group, short, colr) in enumerate(rows):
        y = y0 - 2.7 * (i + .5)
        mm.text(x_l, y, short, fontsize=TYPE['small'], color=colr, va='center', fontweight='bold')
        for x_, (years, _) in zip(x_r, WINDOWS):
            r = by_window[years].loc[group]
            mm.text(x_, y, f"{signed(r['estimate'], 2)}{stars(r['p'])}", fontsize=TYPE['small'], color=INK, ha='right', va='center')


def examiner_windows(citations, share, slopes):
    """Figure 4I on the five- and ten-year windows: (A) examiner-added citations per patent and (B) the examiner-added
    share of the citations of recorded source, by decile of the patent's own improbability."""
    print_style()
    fig = canvas(126, 72)
    counts = citations[citations.citation_type == 'all types']
    shares = share.rename(columns={'share_percent': 'mean'})
    whole = slopes[slopes.citation_type == 'all types']
    for k, x, deciles, measure, ylabel, unit, legend in (
            ('A', 0, counts, 'examiner-added citations per patent', 'Examiner-added citations\nper patent', 'citations', True),
            ('B', 63, shares, 'examiner-added share', 'Examiner-added share\nof the citations (%)', 'pts', False)):
        c = cell(fig, x, 0, 63, 72)
        draw_windows(c, deciles, whole[whole.measure == measure], ylabel, unit, legend)
        letter(c, k)
    return fig


def examiner_clocks(by_clock, clock_slopes):
    """The examiner-added share of a patent's five-year citations by decile of its own improbability, against decile 1, on the
    filing, grant and public clocks; PPP patents against all."""
    si_style()
    fig = plt.figure(figsize=(21, 6.5))
    axes = fig.subplots(1, 3, sharey=True, gridspec_kw={'wspace': .12})
    slope = clock_slopes.set_index(['clock', 'term'])
    for ax, (clock, name) in zip(axes, CLOCKS):
        for group, colr, ls, mk, face in (('all patents', GRAY, '--', 's', 'white'), ('PPP patents', PATENT, '-', 'o', PATENT)):
            d = by_clock[(by_clock.clock == clock) & (by_clock.group == group)].sort_values('improbability_decile')
            ax.fill_between(d.improbability_decile, d.difference_points - 1.96 * d.se, d.difference_points + 1.96 * d.se, color=colr, alpha=.13, lw=0)
            ax.plot(d.improbability_decile, d.difference_points, ls, marker=mk, ms=5, lw=2, color=colr, mfc=face,
                    label=f"{'PPP' if group == 'PPP patents' else 'All'} patents (decile 1: {d.share_decile1_percent.iloc[0]:.0f}%)")
        r = slope.loc[(clock, 'PPP patents minus non-PPP patents')]
        ax.text(.03, .03, f"PPP − non-PPP per SD: {r.estimate:+.2f} pts{stars(r.p)}", transform=ax.transAxes, fontsize=SIZE['note'] - 1, color=INK)
        ax.axhline(0, color=GRAY, lw=.8)
        ax.set_xticks(range(1, 11))
        ax.set_xlabel("Patent's own improbability decile")
        ax.set_title(name, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold')
        ax.legend(frameon=False, fontsize=SIZE['legend'] - 1, loc='upper left')
        ax.grid(axis='y', color=GRID, lw=.8)
        ax.set_axisbelow(True)
        quiet_axes(ax)
    axes[0].set_ylabel('Examiner share of the citations\nagainst decile 1 (percentage points)')
    return fig


def draw_share_by_decile(ax, share_by_decile, share_slopes):
    """The examiner-added share of the PPP patents (the figure says pair patents) by decile of the paired paper's
    improbability and of the patent's own; in the corner the slopes per SD with both improbabilities in one model, those of
    the table of the section (paired_paper_slopes, model 'both improbabilities')."""
    for years, ls in ((5, '-'), (10, '--')):
        for which, colr, mk, lab in (('paired paper', PAPER, 'o', "Paper improbability (the paired paper's)"), ('patent', PATENT, 's', "Patent's own improbability")):
            d = share_by_decile[(share_by_decile.window_years == years) & (share_by_decile.improbability == which)].sort_values('improbability_decile')
            ax.fill_between(d.improbability_decile, d.share_percent - 1.96 * d.se, d.share_percent + 1.96 * d.se, color=colr, alpha=.10, lw=0)
            ax.plot(d.improbability_decile, d.share_percent, ls=ls, marker=mk, ms=6, lw=2, color=colr, mfc=colr if ls == '-' else 'white', mew=1.4,
                    label=f'{lab}, {years}-year')
    lines = []
    both = share_slopes[share_slopes.model == 'both improbabilities'] if 'model' in share_slopes else share_slopes
    for years in (5, 10):
        b = both[both.window_years == years].set_index('term')
        paper, patent = b.loc['paired paper improbability'], b.loc['patent improbability']
        lines.append(f'{years}-year: paper {paper.estimate:+.2f}{stars_ns(paper.p)}, patent {patent.estimate:+.2f}{stars_ns(patent.p)}')
    ax.text(.98, .03, 'per SD, both improbabilities in one model:\n' + '\n'.join(lines), transform=ax.transAxes, ha='right', va='bottom',
            fontsize=SIZE['note'] - 2, color=INK, linespacing=1.3)
    lo, hi = float(share_by_decile.share_percent.min()), float(share_by_decile.share_percent.max())
    ax.set_ylim(lo - .5 * (hi - lo), hi + .45 * (hi - lo))
    ax.set_xticks(range(1, 11))
    ax.set_xlabel('Improbability decile (the pairs)')
    ax.set_ylabel("Pair patent's examiner-added\nshare of the citations (%)")
    ax.legend(frameon=False, fontsize=SIZE['legend'] - 1, loc='upper left', ncol=2, columnspacing=1, handlelength=2.4)
    ax.grid(axis='y', color=GRID, lw=.8)
    ax.set_axisbelow(True)
    quiet_axes(ax)


def row_lines(ax, ys, rows=None, half=.5):
    """Dotted lines between the rows and a light shade behind every other row."""
    ys = sorted(ys, reverse=True)
    for a, b in zip(ys[:-1], ys[1:]):
        ax.axhline((a + b) / 2, **ROW_LINE)
    if rows is not None:
        for y in sorted(rows, reverse=True)[::2]:
            ax.axhspan(y - half, y + half, color=ROW_SHADE, lw=0, zorder=0)


def draw_premium_by_source(ax, premium):
    """Who added the additional citations that go with the paired paper's improbability (the premium, in the words of the
    panel): each source's share of the citations of recorded source (open), of an additional citation in general (diamond,
    95 % interval) and of the additional citations (filled). The filled dot and its arrow are blue where the source adds
    more of the additional citations than of an additional citation in general, gray where it adds fewer."""
    y, ticks, labels, bold = 0, [], [], []
    for years in (5, 10):
        ticks.append(y)
        labels.append(f'{years}-year citations')
        bold.append(True)
        y -= 1
        t = premium[premium.window_years == years].set_index('source')
        for key, lab in SOURCES:
            r = t.loc[key]
            s_, m_, p_, ci_ = 100 * r.share_of_citations, 100 * r.marginal_share, 100 * r.premium_share, 196 * r.marginal_share_se
            colr = PATENT if p_ > m_ else GRAY
            ax.plot(s_, y, 'o', ms=9, mfc='white', mec=GRAY, mew=1.6, zorder=3)
            ax.errorbar(m_, y, xerr=ci_, fmt='D', ms=8, mfc='white', mec=INK, mew=1.5, ecolor=INK, elinewidth=1.1, capsize=3, zorder=4)
            ax.annotate('', xy=(p_, y), xytext=(m_, y), arrowprops=dict(arrowstyle='-|>', color=colr, lw=2.2, shrinkA=5, shrinkB=5))
            ax.plot(p_, y, 'o', ms=9, color=colr, zorder=5)
            ax.text(max(s_, m_ + ci_, p_) + 1.5, y, f'{p_:.0f}% of the premium', va='center', fontsize=SIZE['note'] - 2, color=INK)
            ticks.append(y)
            labels.append(lab)
            bold.append(False)
            y -= 1
        y -= .4
    ax.set_ylim(y + .6, .7)
    row_lines(ax, ticks, rows=[t_ for t_, b_ in zip(ticks, bold) if not b_])
    ax.set_yticks(ticks, labels, fontsize=SIZE['legend'])
    for t_, b_ in zip(ax.get_yticklabels(), bold):
        if b_:
            t_.set_fontweight('bold')
    ax.tick_params(axis='y', length=0)
    ax.set_xlim(0, 118)
    ax.set_xlabel('% of the citations (open), of any extra citation\n(diamond) and of the paper-improbability premium (filled)')
    ax.grid(axis='x', color=GRID, lw=.8)
    ax.set_axisbelow(True)
    quiet_axes(ax)


def paired_paper_improbability(share_by_decile, share_slopes, premium):
    """Examiner-added citations of PPP patents along the paired paper's improbability: (A) the examiner-added share by decile
    of the paper's and of the patent's own improbability, (B) the additional citations split by who added them."""
    si_style()
    fig = plt.figure(figsize=(18, 6.8))
    a, b = fig.subplots(1, 2, gridspec_kw={'width_ratios': [1, 1.05], 'wspace': .55})
    draw_share_by_decile(a, share_by_decile, share_slopes)
    draw_premium_by_source(b, premium)
    a.set_title('A  Examiner-added share by improbability decile', loc='left', fontsize=SIZE['legend'] + 2, fontweight='bold')
    b.set_title('B  Who adds the paper-improbability premium', loc='left', fontsize=SIZE['legend'] + 2, fontweight='bold')
    fig.subplots_adjust(left=.07, right=.98, top=.9, bottom=.16)
    return fig
