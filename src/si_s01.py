"""Figures of SI section S1: the five-year citation counts of this study next to SciSciNet's.

SciSciNet v2 is an independently constructed database of science-of-science measures. The section checks the citation
counts of this study against it and repeats the paper citation results of the main figures with its count. The functions at
the end of the file take tidy tables of data/si/s01_data and return a matplotlib figure.
"""
import matplotlib.pyplot as plt
import numpy as np

from .si_s09 import model_style
from .stats import stars
from .style import FIELDS, GRAY, INK, PAPER

N_DEC = 10                                             # improbability deciles
COUNT_AXIS_END = 3000                                  # panel B of the first figure draws the two counts up to this many citations


# the two counts side by side
SLOT1, SLOT2, SLOT3 = '#2a78d6', '#eb6834', '#1baf7a'          # categorical slots in fixed order


def draw_agreement(cover, H, edges, share):
    """SciSciNet's coverage of the papers of Figure 2C and the agreement of the two five-year counts. (A) By cohort, the
    share SciSciNet holds and, among those, the shares with an identical count and a count within one citation (`cover`,
    the table by cohort). (B) The joint distribution of the two counts (`H` over the count `edges`); the axes are
    log10(count + 1) and end at COUNT_AXIS_END citations, so the cells beyond are not drawn. (C) The distribution of
    SciSciNet's count minus ours (`share`: percent at -4 or less, -3, ..., +3, +4 or more) for the cohorts through 2019 and
    for the cohort of 2020. Drawn near its printed width, so the type keeps its size."""
    from matplotlib.colors import LinearSegmentedColormap, LogNorm
    muted = '#52514e'
    with plt.rc_context({'font.size': 8.5, 'axes.labelsize': 8.5, 'xtick.labelsize': 8, 'ytick.labelsize': 8, 'legend.fontsize': 7.6}):
        fig, axes = plt.subplots(1, 3, figsize=(8.8, 3.25), layout='constrained', gridspec_kw=dict(width_ratios=[1, 1.22, 1]))
        fig.get_layout_engine().set(w_pad=.09, wspace=.03)

        # A: by cohort, at its publication year (a line joins consecutive cohorts).
        ax = axes[0]
        cohorts = [c for c in cover.index if c != 'all']
        xpos = np.array([int(c) for c in cohorts])
        runs = np.split(np.arange(len(xpos)), np.flatnonzero(np.diff(xpos) != 1) + 1)
        for col, colr, label in (('in_sciscinet', SLOT1, 'held by SciSciNet v2 (of all papers)'),
                                 ('c5_within_1', SLOT2, 'count within one citation (of those held)'),
                                 ('c5_equal', SLOT3, 'identical count (of those held)')):
            y = 100 * cover.loc[cohorts, col].to_numpy(dtype=float)
            for k, r in enumerate(runs):
                ax.plot(xpos[r], y[r], lw=1.5, ls='-' if len(r) > 1 else '', color=colr, marker='o', ms=2.9, mec='white', mew=.5,
                        label=label if k == 0 else None, solid_capstyle='round', solid_joinstyle='round', zorder=3)
        ax.set_xticks([1980, 1990, 2000, 2010, 2020])
        ax.set_ylim(0, 104)
        ax.set_xlim(xpos.min() - 1.5, xpos.max() + 1.5)
        ax.set_xlabel('Publication cohort')
        ax.set_ylabel('Share of the papers (%)')
        ax.grid(axis='y', color='#eeeeee', lw=.6, zorder=0)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(.5, -.24), handlelength=1.5, labelspacing=.3, borderaxespad=0)
        ax.set_title('A  Coverage and agreement', loc='left', fontweight='bold', fontsize=9)

        # B: the joint distribution of the two counts
        ax = axes[1]
        tx = np.log10(edges + 1)
        ramp = LinearSegmentedColormap.from_list('blue_ramp', ['#cde2fb', '#86b6ef', '#3987e5', '#1c5cab', '#0d366b'])
        ramp.set_bad('white')
        mesh = ax.pcolormesh(tx, tx, np.ma.masked_less(H.T, 1), cmap=ramp, norm=LogNorm(vmin=1, vmax=H.max()), rasterized=True, zorder=2)
        lim = (tx[0], np.log10(COUNT_AXIS_END + 1))
        ax.plot(lim, lim, color=muted, lw=.6, zorder=3)
        ax.set_xlim(lim)
        ax.set_ylim(lim)
        count_ticks = [0, 1, 10, 100, 1000]
        for axis in (ax.xaxis, ax.yaxis):
            axis.set_ticks([np.log10(c + 1) for c in count_ticks])
            axis.set_ticklabels([f'{c:,}' for c in count_ticks])
        ax.set_xlabel('Five-year citations, our count')
        ax.set_ylabel('Five-year citations, SciSciNet v2')
        ax.set_aspect('equal')
        ax.set_anchor('N')
        cb = fig.colorbar(mesh, ax=ax, fraction=.05, pad=.03, shrink=.8, anchor=(0, 1))
        cb.ax.set_title('papers', fontsize=7.6, pad=4)
        cb.ax.tick_params(labelsize=7.2, length=2)
        cb.outline.set_visible(False)
        ax.text(.05, .95, f"Spearman's ρ = {cover.loc['all', 'spearman_c5']:.3f}", transform=ax.transAxes, ha='left', va='top',
                fontsize=8, color=INK)
        ax.set_title('B  The two counts', loc='left', fontweight='bold', fontsize=9)

        # C: SciSciNet's count minus ours
        ax = axes[2]
        ks = np.arange(-4, 5)
        ax.bar(ks, share['through 2019'], width=.62, color=SLOT1, zorder=2, label='cohorts through 2019')
        ax.plot(ks, share['2020'], ls='', marker='o', ms=4.8, mfc='white', mec=SLOT2, mew=1.3, zorder=3, label='cohort 2020')
        ax.annotate(f"{share['through 2019'][4]:.0f}%", xy=(0, share['through 2019'][4]), xytext=(0, 2), textcoords='offset points',
                    ha='center', va='bottom', fontsize=7.6, color=INK)
        ax.set_xticks(ks)
        ax.set_xticklabels(['≤−4', '', '−2', '', '0', '', '+2', '', '≥+4'])
        ax.set_ylim(0, 1.14 * max(share['through 2019'].max(), share['2020'].max()))
        ax.set_xlabel("SciSciNet's count minus ours")
        ax.set_ylabel('Share of the papers held (%)')
        ax.grid(axis='y', color='#eeeeee', lw=.6, zorder=0)
        ax.set_axisbelow(True)
        ax.legend(frameon=False, loc='upper center', bbox_to_anchor=(.5, -.24), handlelength=1.3, labelspacing=.3, borderaxespad=0)
        ax.set_title('C  The difference', loc='left', fontweight='bold', fontsize=9)
    return fig


def star(p):
    """Significance stars of a two-sided P value (n.s. at P >= 0.05)."""
    return stars(p) or 'n.s.'


# Figure 2C under the two counts
COUNT_STYLE = {'this study': dict(color=INK, ls='-', lw=1.8, label="Our five-year count (Figure 2C)"),
           "this study, ranked over SciSciNet's works": dict(color=GRAY, ls=':', lw=1.6, label="Ours, ranked over SciSciNet's works"),
           'SciSciNet v2': dict(color=PAPER, ls='--', lw=1.8, label="SciSciNet v2's five-year count")}


def draw_deciles(profiles, contrasts):
    """Figure 2C under the two counts: the decile profile of all papers (A) and the contrast of deciles 8-10 against 1-3 for
    all papers and each field (B). `profiles` and `contrasts` are the two tables under the names `version`, `dec`, `diff`."""
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw=dict(width_ratios=[1, 1.15], wspace=.45))
    ax = axes[0]
    for v, kw in COUNT_STYLE.items():
        t = profiles[profiles.version.eq(v) & profiles.group.eq('all')].sort_values('dec')
        ax.plot(t.dec, 100 * t['mean'], marker='o', ms=3.5, **kw)
    ax.set_xticks(range(1, N_DEC + 1))
    ax.set_xlabel('Paper improbability decile')
    ax.set_ylabel('Mean five-year citation percentile')
    ax.set_title('A  All papers', loc='left', fontweight='bold')
    ax.legend(frameon=False, fontsize=9, loc='lower left')
    ax = axes[1]
    rows = ['all'] + FIELDS
    ypos = np.arange(len(rows))[::-1]
    for k, (v, off) in enumerate((('this study', .15), ('SciSciNet v2', -.15))):
        t = contrasts[contrasts.version.eq(v)].set_index('group').reindex(rows)
        kw = COUNT_STYLE[v]
        # the bars span 1.96 standard errors on either side (a 95% interval), in percentile points
        ax.errorbar(100 * t['diff'], ypos + off, xerr=196 * t.se, fmt='o', ms=4.5, color=kw['color'], ecolor=kw['color'],
                    elinewidth=1, capsize=0, label=kw['label'])
    ax.axvline(0, color=GRAY, lw=.8)
    ax.set_yticks(ypos)
    ax.set_yticklabels(['All papers'] + FIELDS)
    ax.set_xlabel('Deciles 8–10 minus deciles 1–3 (percentile points)')
    ax.set_title('B  The tail test by field', loc='left', fontweight='bold')
    ax.legend(frameon=False, fontsize=9, loc='lower right')
    return fig


# the paper lines of Figure 3C, D under the two counts
LINE_STYLE = {'this study': dict(color=INK, ls='-', lw=1.8, label='Our five-year count (Figure 3C)'),
           'SciSciNet v2': dict(color=PAPER, ls='--', lw=1.8, label="SciSciNet v2's five-year count")}


def draw_pair_lines(lines, slopes):
    """The paper lines of Figure 3C, D under the two counts, as the change from decile 1, with the linear change from decile 1
    to 10 at the end of each line. `lines`: {(count, ordering): the ten adjusted means}; `slopes`: the table indexed alike."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True, gridspec_kw=dict(wspace=.12))
    for ax, axis, title in ((axes[0], 'paper', 'A  Along paper improbability'), (axes[1], 'patent', 'B  Along patent improbability')):
        for m, kw in LINE_STYLE.items():
            y = lines[(m, axis)]
            ax.plot(range(1, N_DEC + 1), 100 * (y - y[0]), marker='o', ms=3.5, **kw)
            r = slopes.loc[(m, axis)]          # the fitted change from decile 1 to 10
            ax.annotate(f"{100 * r.along:+.1f} {star(r.p)}", (N_DEC + .25, 100 * (y[-1] - y[0])), color=kw['color'], fontsize=9,
                        va='center')
        ax.axhline(0, color=GRAY, lw=.8)
        ax.set_xticks(range(1, N_DEC + 1))
        ax.set_xlim(.5, N_DEC + 1.6)
        ax.set_xlabel(f'{axis.capitalize()} improbability decile')
        ax.set_title(title, loc='left', fontweight='bold')
    axes[0].set_ylabel("Paper's citation rank, change from decile 1\n(percentile points)")
    axes[0].legend(frameon=False, fontsize=9, loc='lower left')
    return fig


# ── from the tidy tables to the figures ──────────────────────────────────────────────────────────────────────────────────
def agreement_figure(coverage, histogram, difference):
    """The two five-year counts of the papers of Figure 2C: coverage and agreement by cohort (A), the joint distribution
    of the two counts (B) and the distribution of their difference (C)."""
    cover = coverage.set_index('cohort').rename(columns={'share_held': 'in_sciscinet', 'share_within_one': 'c5_within_1',
                                                         'share_equal_count': 'c5_equal', 'rho_counts': 'spearman_c5'})
    edges = np.unique(histogram[['our_count_from', 'our_count_to', 'sciscinet_count_from', 'sciscinet_count_to']].to_numpy())
    papers = np.zeros((len(edges) - 1, len(edges) - 1))
    papers[np.searchsorted(edges, histogram.our_count_from), np.searchsorted(edges, histogram.sciscinet_count_from)] = histogram.papers
    share = {cohorts: rows.sort_values('sciscinet_minus_ours').percent_of_papers.to_numpy()
             for cohorts, rows in difference.groupby('cohorts')}
    model_style()
    return draw_agreement(cover, papers, edges, share)


def beyond_the_axes(histogram):
    """The cells of the joint distribution that panel B of the first figure does not draw: those in which either count
    starts above COUNT_AXIS_END citations."""
    return histogram[(histogram.our_count_from > COUNT_AXIS_END) | (histogram.sciscinet_count_from > COUNT_AXIS_END)]


def deciles_figure(profiles, contrasts):
    """Figure 2C with the count of this study and with SciSciNet's (citation_rank_profiles.parquet and
    citation_rank_contrasts.parquet)."""
    model_style()
    return draw_deciles(profiles.rename(columns={'citation_count': 'version', 'improbability_decile': 'dec'}),
                        contrasts.rename(columns={'citation_count': 'version', 'difference': 'diff'}))


def pair_lines_figure(lines, slopes):
    """The paper lines of Figure 3C, D with the count of this study and with SciSciNet's (pair_lines.parquet and the rows of
    pair_line_slopes.parquet on the sample of Figure 3C, D)."""
    means = {key: rows.sort_values('improbability_decile').mean_rank.to_numpy()
             for key, rows in lines.groupby(['citation_count', 'ordered_by'])}
    main = slopes[slopes.pair_sample.str.contains('Figure 3')]
    model_style()
    return draw_pair_lines(means, main.set_index(['citation_count', 'ordered_by']).rename(columns={'change_decile_1_to_10': 'along'}))
