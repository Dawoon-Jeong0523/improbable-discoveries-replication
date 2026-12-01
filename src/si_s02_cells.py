"""SI section S2: why improbability is standardized within field and year. Raw PPPL by first field, by CPC section and by
cohort: its distribution in each field and section, and who would fill the top decile of the raw score.

The tables are those of data/si/s02_improbability (raw_pppl_by_group, raw_pppl_by_cohort, raw_pppl_by_cell,
raw_pppl_top_decile, raw_pppl_histograms).
"""
import numpy as np
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from .style import (CPC_SECTIONS, FULL_WIDTH, GRAY, INK, LW, PAPER, PATENT, TYPE, ax_at, canvas, cell, letter, open_axes,
                    print_style, size_mm)

YEARS = (1980, 2020)                        # papers by publication year, patents by filing year
PPPL_TICKS = [1, 1.5, 2, 3, 5, 8]


def _internal(by_group, by_cohort, by_cell, top_decile, histograms):
    """The tidy tables under the names the drawing code uses."""
    q = {f'log_pppl_p{p}': f'q{p}' for p in (10, 25, 50, 75, 90)}
    common = {'domain': 'side', 'group': 'grp', 'documents': 'n', 'mean_log_pppl': 'mean', 'sd_log_pppl': 'sd', **q}
    g, y, c = (t.rename(columns=common) for t in (by_group, by_cohort, by_cell))
    t = top_decile.rename(columns={'domain': 'side', 'group_or_cohort': 'key', 'documents': 'n', 'in_top_decile': 'top',
                                   'share_of_documents': 'share_all', 'share_of_top_decile': 'share_top'})
    h = histograms.rename(columns={'domain': 'side', 'group': 'grp', 'bin': 'b', 'log_pppl_from': 'x_left', 'log_pppl_to': 'x_right',
                                   'documents': 'n', 'share_of_group': 'share'})
    return g, y, c, t, h


def raw_pppl_cells(by_group, by_cohort, by_cell, top_decile, histograms):
    """Raw PPPL by first field (A) and by CPC section (C), a bar to the median with the quartiles (thick) and the 10th-90th
    percentiles (thin); the distribution of raw log PPPL in each field (B) and section (D) as ridges, on the axis of A and C;
    the median by cohort, with the range of the medians of the fields (sections) of the cohort (E); the cohorts' share of the
    top decile of the raw score (F). No standardized score is drawn. 180 x 176 mm."""
    by_group, by_year, by_cell, top, hist = _internal(by_group, by_cohort, by_cell, top_decile, histograms)
    print_style()
    fig = canvas(FULL_WIDTH, 176)
    LBL, BOT, TOPM = 52.0, 8.0, 5.0              # room for the names; below and above the rows (mm)
    rows = {'paper': (0, 84, 'A', 'B', PAPER), 'patent': (86, 34, 'C', 'D', PATENT)}
    for side, (y_top, h, la, lb, colr) in rows.items():
        g = by_group[by_group.side.eq(side)].sort_values('q50').reset_index(drop=True)
        names = list(g.grp) if side == 'paper' else [f'{s}  {CPC_SECTIONS.get(s, s)}' for s in g.grp]
        yy = np.arange(len(g))
        c = cell(fig, 0, y_top, 112, h)
        letter(c, la)
        W, H = size_mm(c)
        ax = ax_at(c, LBL, BOT, W - LBL - 3, H - BOT - TOPM)
        med, q25, q75, q10, q90 = (np.exp(g[k].to_numpy(float)) for k in ('q50', 'q25', 'q75', 'q10', 'q90'))
        ax.barh(yy, med - 1, left=1, height=.62, color=colr, alpha=.3, lw=0, zorder=2)
        ax.hlines(yy, q10, q90, color=colr, lw=.5, zorder=3)
        ax.hlines(yy, q25, q75, color=colr, lw=1.8, zorder=3)
        ax.plot(med, yy, '|', color=INK, ms=4.5, mew=.9, zorder=4)
        ax.set_xscale('log')
        ax.set_xlim(1, max(PPPL_TICKS[-1], float(q90.max()) * 1.1))
        ax.xaxis.set_major_locator(FixedLocator(PPPL_TICKS))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_yticks(yy, names, fontsize=TYPE['small'])
        ax.set_ylim(-.6, len(g) - .4)
        ax.set_xlabel('Raw PPPL (log scale)', labelpad=1.5)
        ax.text(0, 1.01, 'Papers by first field' if side == 'paper' else 'Patents by CPC Section', transform=ax.transAxes,
                ha='left', va='bottom', fontsize=TYPE['legend'], fontweight='bold')
        open_axes(ax)
        # B, D: the same rows, the distribution of each field's (section's) raw log PPPL as a ridge on the axis of A (C); the
        # ridges share one vertical scale (share of the documents per unit of log PPPL), the tallest rising 2.2 rows
        c2 = cell(fig, 113, y_top, 67, h)
        letter(c2, lb)
        W2, H2 = size_mm(c2)
        ax2 = ax_at(c2, 4.0, BOT, W2 - 6.0, H - BOT - TOPM)
        hs = hist[hist.side.eq(side)]
        dens = lambda d: d.share.to_numpy(float) / (d.x_right - d.x_left).to_numpy(float)
        scale = 2.2 / max(float(dens(d).max()) for _, d in hs.groupby('grp'))
        for k in range(len(g) - 1, -1, -1):              # from the top row down, so that a lower ridge lies in front
            d = hs[hs.grp.eq(g.grp[k])].sort_values('b')
            xs = np.exp((d.x_left.to_numpy(float) + d.x_right.to_numpy(float)) / 2)
            ys = k - .35 + scale * dens(d)
            ax2.fill_between(xs, k - .35, ys, color=colr, alpha=.55, lw=0, zorder=10 + len(g) - k)
            ax2.plot(xs, ys, color='white', lw=.5, zorder=10 + len(g) - k)
            ax2.plot([med[k]] * 2, [k - .35, k - .35 + scale * float(np.interp(np.log(med[k]), np.log(xs), dens(d)))], color=INK,
                     lw=.6, zorder=10 + len(g) - k)
        ax2.set_xscale('log')
        ax2.set_xlim(*ax.get_xlim())
        ax2.xaxis.set_major_locator(FixedLocator(PPPL_TICKS))
        ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
        ax2.xaxis.set_minor_locator(NullLocator())
        ax2.set_yticks(yy, [])
        ax2.set_ylim(-.6, len(g) + 1.4)
        ax2.set_xlabel('Raw PPPL (log scale)', labelpad=1.5)
        ax2.text(0, 1.01, 'Distribution of raw log PPPL', transform=ax2.transAxes, ha='left', va='bottom', fontsize=TYPE['legend'],
                 fontweight='bold')
        open_axes(ax2)
    # E: the median by cohort, with the range of the medians of the fields (sections) of the cohort
    c = cell(fig, 0, 124, 88, 52)
    letter(c, 'E')
    W, H = size_mm(c)
    ax = ax_at(c, 11.5, 9.0, W - 14.0, H - 15.0)
    years = np.arange(YEARS[0], YEARS[1] + 1)
    for side, colr, lab in (('paper', PAPER, 'Papers'), ('patent', PATENT, 'Patents')):
        y_ = by_year[by_year.side.eq(side)].set_index('year').reindex(years)
        band = by_cell[by_cell.side.eq(side)].groupby('year').q50.agg(['min', 'max']).reindex(years)
        ok = band['min'].notna().to_numpy()
        ax.fill_between(years, np.exp(band['min']), np.exp(band['max']), where=ok, color=colr, alpha=.15, lw=0)
        ax.plot(years, np.exp(y_.q50), '-o', color=colr, ms=1.8, lw=.9, label=lab)
    ax.set_yscale('log')
    ax.yaxis.set_major_locator(FixedLocator(PPPL_TICKS))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_ylabel('Median raw PPPL (log scale)')
    ax.set_xlabel('Publication or filing year')
    ax.legend(loc='upper left', fontsize=TYPE['small'], frameon=False)
    open_axes(ax)
    # F: the cohorts in the top decile of the raw score pooled over the cells
    c = cell(fig, 92, 124, 88, 52)
    letter(c, 'F')
    W, H = size_mm(c)
    ax = ax_at(c, 11.5, 9.0, W - 14.0, H - 15.0)
    for side, colr, lab in (('paper', PAPER, 'Papers'), ('patent', PATENT, 'Patents')):
        t = top[top.side.eq(side) & top.dimension.eq('cohort') & top.score.eq('raw log PPPL')]
        r = t.assign(year=t.key.astype(int)).set_index('year').ratio.reindex(years)
        ax.plot(years, r, '-o', ms=1.8, color=colr, lw=.9, label=lab)
    ax.axhline(1, color=GRAY, lw=LW['ref'], ls=':', zorder=1)
    ax.set_yscale('log')
    ax.yaxis.set_major_locator(FixedLocator([.25, .5, 1, 2, 4]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_ylabel('Share of the top decile ÷\nshare of the cohort\'s documents')
    ax.set_xlabel('Publication or filing year')
    ax.legend(loc='lower left', fontsize=TYPE['small'], frameon=False)
    open_axes(ax)
    return fig
