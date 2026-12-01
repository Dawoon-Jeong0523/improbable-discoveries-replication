"""Figures and comparisons of SI section S9: the encoders the annual chains start from.

The primary chains start from BERT-base; this section sets them beside chains that start from SciBERT (papers) and
from BERT for Patents (patents). The functions at the end of the file take tidy tables of data/si/s09_encoders and
return a matplotlib figure or a table.
"""
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

from .figure3 import smooth_curve, stack_labels
from .stats import signed, stars_ns
from .style import (CITATION_TYPE, DASH, FULL_WIDTH, GRAY, GRID, INK, LW, MS, PAPER, PATENT, TYPE, ax_at, canvas, mm_canvas, mm_to_data, open_axes,
                    print_style, register_fonts, text_width_mm)

N_DEC = 10                                    # deciles
ALPHA = 0.05                                  # the level of the tests marked in the figures
DOCUMENTS = ('paper', 'patent')
YEARS = (1980, 2020)                          # the cohorts of the paired documents
# the pairs of chains compared on the same documents: domain, first chain, second chain
COMPARISONS = [('paper', 'OA_BERT', 'OA_SciBERT'), ('patent', 'Pat_BERT', 'Pat_PatBERT'), ('patent', 'Pat_BERT_filing', 'Pat_PatBERT'),
               ('patent', 'Pat_BERT_filing', 'Pat_BERT')]

# the raw scores along the distance between checkpoint and document are drawn in the look of the language-model figures
DARK, MUTED, RULE, SURFACE = '#0b0b0b', '#52514e', '#e6e5e1', '#fcfcfb'
DELTA_LO, DELTA_HI = -25, 25                  # checkpoint year minus document year
# letter, title, the clock, the primary chain, the chain that starts from a domain model
RAW_PANELS = [('A', 'Papers', 'publication', 'OA_BERT', 'OA_SciBERT'), ('B', 'Patents', 'filing', 'Pat_BERT_filing', 'Pat_PatBERT_filing')]
PROFILES = MATRIX = SCORES = AGREEMENT = BY_YEAR = LINES = ENDS = SPEC_CHAINS = None


def model_style():
    """Matplotlib settings of the language-model figures: Helvetica (Nimbus Sans TT), 11-point type, no top and right
    spines, figures saved trimmed to their content."""
    register_fonts()
    mpl.rcdefaults()
    mpl.rcParams.update({'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'],
                         'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
                         'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
                         'font.size': 11, 'axes.titlesize': 12, 'axes.labelsize': 11, 'axes.edgecolor': INK, 'axes.labelcolor': INK,
                         'axes.spines.top': False, 'axes.spines.right': False, 'xtick.color': INK, 'ytick.color': INK, 'legend.frameon': False,
                         'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': 'tight', 'pdf.fonttype': 42, 'ps.fonttype': 42})


def raw_profile(chain, clock):
    """The profile of one chain on one clock, indexed by the distance between the checkpoint and the document."""
    rows = PROFILES[(PROFILES.chain == chain) & (PROFILES.clock == clock)]
    return rows.set_index('checkpoint_minus_document_year').sort_index()


RAW_COLOR = {'OA_BERT': PAPER, 'Pat_BERT_filing': PATENT,                   # the colours of papers and of patents
             'OA_SciBERT': '#0FA3A3', 'Pat_PatBERT_filing': '#C2601A'}      # the chains initialised from domain models
RAW_NAME = {'OA_BERT': 'OA_BERT (PaperBERT; from BERT-base)', 'OA_SciBERT': 'OA_SciBERT (from SciBERT)',
            'Pat_BERT_filing': 'Pat_BERT_filing (PatentBERT; from BERT-base)',
            'Pat_PatBERT_filing': 'Pat_PatBERT_filing (from BERT for Patents)'}
RAW_SHORT = {'OA_BERT': 'BERT-base', 'OA_SciBERT': 'SciBERT', 'Pat_BERT_filing': 'BERT-base',
             'Pat_PatBERT_filing': 'BERT for Patents'}


def draw_raw(chains_of, labelled):
    """Two panels, papers and patents, each with its own PPPL scale: the geometric-mean PPPL at each Δ for the chains
    `chains_of(base, domain)` names, with a dot at Δ = −1. With `labelled` (two chains in a panel), a legend and a
    label at each line's end; without it (one chain), the chain is named in the title."""
    fig, axes = plt.subplots(1, 2, figsize=(7.3, 3.15))                     # near the printed width: the type keeps its size
    for ax, (letter, title, clock_name, base, dom) in zip(axes, RAW_PANELS):
        chains = chains_of(base, dom)
        for chain in chains:
            p = raw_profile(chain, clock_name).pseudo_perplexity
            ax.plot(p.index, p.to_numpy(), lw=1.7, color=RAW_COLOR[chain], solid_capstyle='round', solid_joinstyle='round', zorder=4,
                    label=RAW_NAME[chain])
            ax.scatter([-1], [p.loc[-1]], s=34, color=RAW_COLOR[chain], edgecolor=SURFACE, linewidth=1.2, zorder=5)
            if labelled:
                ax.annotate(RAW_SHORT[chain], xy=(DELTA_HI, p.loc[DELTA_HI]), xytext=(4, 0), textcoords='offset points',
                            fontsize=7.5, color=MUTED, va='center', ha='left', zorder=6)
        lo, hi = ax.get_ylim()
        ax.plot([0, 0], [lo, hi], color=MUTED, lw=.8, ls='--', zorder=3)    # Δ = 0, drawn over the data range only
        ax.set_ylim(lo, hi + (0.27 if labelled else 0) * (hi - lo))         # labelled: a band above the lines for the legend
        name = '' if labelled else f' ({base})'
        ax.set_title(f'{title}{name}: Δ from the {clock_name} year', color=DARK, loc='left', pad=6, fontsize=8.8)
        ax.text(-0.15, 1.03, letter, transform=ax.transAxes, fontsize=11, fontweight='bold', color=DARK, va='bottom', ha='left')
        ax.set_ylabel('Geometric-mean PPPL', color=MUTED, fontsize=8.5)
        ax.set_facecolor(SURFACE)
        ax.grid(axis='y', color=RULE, lw=0.6, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, length=2.5, labelsize=8)
        for sp in ax.spines.values():
            sp.set_color(RULE)
        ax.set_xlim(DELTA_LO - 1, DELTA_HI + (15 if labelled else 1))
        ax.set_xticks(range(-20, 21, 10))
        if labelled:
            ax.legend(frameon=False, loc='upper left', fontsize=7.3, borderaxespad=0.3, handlelength=1.6, labelspacing=.3)
    fig.supxlabel('Δ  =  checkpoint year − document year     (left of the dashed line the checkpoint predates the document; '
                  'dot: Δ = −1, the checkpoint that scores it)', color=MUTED, fontsize=7.6)
    fig.patch.set_facecolor(SURFACE)
    fig.tight_layout(w_pad=1.6)
    return fig


# the year matrix: the adjusted score of every cohort under every checkpoint
DIVERGING = LinearSegmentedColormap.from_list('blue_grey_red', ['#0d366b', '#2a78d6', '#9ec5f4', '#cde2fb', '#f0efec',
                                                                '#fad5d3', '#f4a9a6', '#e34948', '#7a1f1f'])
HEAT_PANELS = [('OA_BERT', 'Papers · OA_BERT'), ('OA_SciBERT', 'Papers · OA_SciBERT'),
               ('Pat_BERT', 'Patents (grant cohorts) · Pat_BERT'), ('Pat_PatBERT', 'Patents (grant cohorts) · Pat_PatBERT'),
               ('Pat_BERT_filing', 'Patents (filing cohorts) · Pat_BERT_filing'), ('Pat_PatBERT_filing', 'Patents (filing cohorts) · Pat_PatBERT_filing')]


def draw_year_matrix():
    """Six heat maps, one per chain: the adjusted score by document cohort (rows) and checkpoint year (columns). The colour
    scale is the same in the six maps and ends at the 98th percentile of their absolute values; a cell beyond it takes the
    darkest colour."""
    DIVERGING.set_bad(SURFACE)
    grids = [(title, MATRIX[MATRIX.chain == chain].pivot(index='document_year', columns='checkpoint_year', values='residual').sort_index())
             for chain, title in HEAT_PANELS]
    v = float(np.nanquantile(np.abs(np.concatenate([g.to_numpy().ravel() for _, g in grids])), 0.98))

    fig, axes = plt.subplots(3, 2, figsize=(11, 4.3 * 3), squeeze=False, layout='constrained')
    for ax, (title, g) in zip(axes.ravel(), grids):
        x, y = g.columns.to_numpy(), g.index.to_numpy()
        im = ax.imshow(np.ma.masked_invalid(g.to_numpy()), cmap=DIVERGING, vmin=-v, vmax=v, origin='lower', aspect='auto',
                       interpolation='nearest', extent=[x.min() - .5, x.max() + .5, y.min() - .5, y.max() + .5])
        lo, hi = max(x.min() - .5, y.min() - .5), min(x.max() + .5, y.max() + .5)
        ax.plot([lo, hi], [lo, hi], ls='--', lw=1.2, color=DARK, zorder=4)
        ax.annotate('Δ = 0', xy=(hi, hi), xytext=(-6, -10), textcoords='offset points', fontsize=8, color=DARK, ha='right',
                    va='top', zorder=5)
        ax.set_title(title, color=DARK, loc='left', pad=8)
        ax.set_xlabel('checkpoint year', color=MUTED)
        ax.set_ylabel('document cohort year', color=MUTED)
        ax.set_facecolor(SURFACE)
        ax.tick_params(colors=MUTED, length=3)
        for sp in ax.spines.values():
            sp.set_color(RULE)
    cb = fig.colorbar(im, ax=axes.ravel().tolist(), orientation='horizontal', fraction=0.05, pad=0.02, aspect=44)
    cb.set_label('residual log PPPL   —   cool = the checkpoint is LESS surprised   ·   warm = more surprised', color=MUTED)
    cb.outline.set_edgecolor(RULE)
    cb.ax.tick_params(colors=MUTED, length=3)
    fig.suptitle('Year matrix — document cohort × checkpoint', fontsize=12, color=DARK)
    fig.patch.set_facecolor(SURFACE)
    return fig


# the same paired documents under two chains
def draw_scores():
    """Three panels for the papers (top) and three for the patents (bottom): the two improbabilities document by document,
    where the documents of each decile under the first chain go under the second (percent of the row), and the rank
    correlation within each cohort year. The first panel shows the documents within 3.5 SD under both chains; the
    correlation printed in it is over all the documents compared."""
    SHOW = [('paper', 'OA_BERT', 'OA_SciBERT', PAPER, 'Pair papers'), ('patent', 'Pat_BERT', 'Pat_PatBERT', PATENT, 'Pair patents')]
    fig = canvas(FULL_WIDTH, 108)
    axs = fig.subplots(2, 3, gridspec_kw=dict(left=.075, right=.985, top=.93, bottom=.095, wspace=.36, hspace=.42, width_ratios=[1, 1, 1.15]))
    for i, (s, b_, a_, colr, who) in enumerate(SHOW):
        A, B = SCORES[(s, b_)], SCORES[(s, a_)]
        ok = (A.improbability.notna() & B.improbability.notna() & A.improbability_decile.notna() & B.improbability_decile.notna()).to_numpy()
        A, B = A[ok], B[ok]
        cmap = LinearSegmentedColormap.from_list('', ['#ffffff', colr])
        r = AGREEMENT[(AGREEMENT.domain == s) & (AGREEMENT.first_chain == b_) & (AGREEMENT.second_chain == a_)].iloc[0]
        ax = axs[i, 0]                                           # the two improbabilities, document by document
        ax.hexbin(A.improbability, B.improbability, gridsize=70, extent=(-3.5, 3.5, -3.5, 3.5), bins='log', cmap=cmap, linewidths=0, mincnt=1)
        ax.plot([-3.5, 3.5], [-3.5, 3.5], color=INK, lw=LW['ref'], ls=DASH)
        ax.set_xlim(-3.5, 3.5); ax.set_ylim(-3.5, 3.5); ax.set_aspect('equal')
        ax.set_xlabel(f'Improbability, {b_} (SD)'); ax.set_ylabel(f'Improbability, {a_} (SD)')
        ax.text(.04, .96, f"r = {r.pearson:.2f}\n{int(r.documents):,} documents", transform=ax.transAxes, va='top', fontsize=TYPE['small'], color=INK)
        ax.set_title(who, fontsize=TYPE['title'], fontweight='bold', color=colr, loc='left', pad=3)
        open_axes(ax)
        ax = axs[i, 1]                                           # where the documents of each decile go
        M = pd.crosstab(A.improbability_decile.to_numpy().astype(int), B.improbability_decile.to_numpy().astype(int), normalize='index').to_numpy()
        ax.imshow(100 * M, origin='lower', cmap=cmap, vmin=0, vmax=100 * M.max(), extent=(.5, N_DEC + .5, .5, N_DEC + .5), aspect='equal')
        for k in range(N_DEC):
            ax.text(k + 1, k + 1, f'{100 * M[k, k]:.0f}', ha='center', va='center', fontsize=TYPE['small'] - 1, color='white' if M[k, k] > .55 * M.max() else INK)
        ax.set_xticks([1, 5, 10]); ax.set_yticks([1, 5, 10])
        ax.set_xlabel(f'Decile, {a_}'); ax.set_ylabel(f'Decile, {b_}')
        ax.set_title(f"{r.same_decile:.0%} in the same decile, {r.within_one_decile:.0%} within one", fontsize=TYPE['small'], color=GRAY, loc='left', pad=3)
        for sp_ in ax.spines.values():
            sp_.set_visible(False)
        ax.tick_params(length=0)
        ax = axs[i, 2]                                           # each cohort year
        others = iter((DASH, ':'))
        for (s2, b2, a2), yr in BY_YEAR.items():
            if s2 == s:
                main = (b2, a2) == (b_, a_)
                ax.plot(yr.index, yr.to_numpy(), color=colr if main else GRAY, lw=LW['data'] if main else LW['thin'] + .2,
                        ls='-' if main else next(others), label=f'{b2} and {a2}')
        ax.set_ylim(0, 1); ax.set_xlim(YEARS[0], YEARS[1])
        ax.set_xlabel('Publication year' if s == 'paper' else 'Filing year'); ax.set_ylabel('Rank correlation within the year')
        ax.legend(loc='lower left', fontsize=TYPE['small'], frameon=False, handlelength=2.2)
        open_axes(ax, grid='y')
    for ax, lt in zip(axs[0], 'ABC'):
        ax.text(-.2, 1.1, lt, transform=ax.transAxes, fontsize=TYPE['letter'], fontweight='bold', ha='right', va='bottom')
    return fig


# Figure 3 C, D under each combination of chains
MIRROR_TITLE = {'paper': 'Along paper improbability (as Figure 3C)', 'patent': 'Along patent improbability (as Figure 3D)'}
MIRROR_ARROW = {'paper': 'Higher paper improbability', 'patent': 'Higher patent improbability'}
# the two documents of a pair, named from the improbability on the x axis: the document whose improbability varies, and its pair
SIDE_NAME = {'paper': {'paper': 'Papers', 'patent': 'Paired patents'},      # along paper improbability
             'patent': {'paper': 'Paired papers', 'patent': 'Patents'}}     # along patent improbability
MIRROR_TYPES = [('C', 'Citations', INK), ('F', *CITATION_TYPE['F']), ('E', *CITATION_TYPE['E']), ('G', *CITATION_TYPE['G'])]
# the rows of the figure: the combination of chains (`specification` in the tables) and its name in the figure; 'the manuscript'
# is the combination of the primary chains, which the table of the SI calls Primary
SPEC_ROWS = {'the manuscript': "The manuscript's chains", 'BERT-base, grant-year patent chain': 'BERT-base, grant-year patent chain',
             'domain models': 'Domain models', 'SciBERT for the papers alone': 'SciBERT for the papers alone',
             'BERT for Patents alone': 'BERT for Patents alone'}
MIRROR_LABEL_MM = 14.5             # room for the end labels beyond decile 10, each side
# the figure's geometry in mm: a row is its label, the axes and the decile labels; the gap below it
ROW_HEAD, ROW_AX, ROW_TICK, ROW_GAP = 4.8, 23.0, 3.2, 2.2
M_TOP, M_BOTTOM, M_LEFT, M_RIGHT, COL_GAP = 14.5, 8.6, 6.0, 1.5, 4.0


def mirror_lines(spec, axis):
    """The lines of one mirrored panel, for both documents: (letter, colour, change from decile 1 at deciles 1..10 in
    percentile points, P of decile 10 against decile 1)."""
    out = {}
    for document in DOCUMENTS:
        out[document] = []
        for letter, name, colour in MIRROR_TYPES:
            key = (spec, document, name.lower(), axis)
            out[document].append((letter, colour, LINES.loc[key].to_numpy(float), float(ENDS.loc[key, 'p'])))
    return out


def encoder_mirror(fig, mm, x, y, w, spec, axis, ylim, last):
    """One mirrored panel (the design of Figure 3 C, D at a smaller size), its axes x, y mm from the figure's lower left and
    w x ROW_AX mm: the lines along one improbability as smoothed curves from a shared origin (decile 1) in the middle, the paper's
    ranks on the left half and the patent's on the right, the estimates as dots, and at the outer ends each line's change at
    decile 10 with the stars of its test (filled end marker: P < 0.05). last: the bottom row, which carries the arrows."""
    span = N_DEC - 1
    unit = (w - 2 * MIRROR_LABEL_MM) / (2 * span)                  # mm per decile
    xlim = span + MIRROR_LABEL_MM / unit
    ax = ax_at(fig, x, y, w, ROW_AX)
    ax.set_xlim(-xlim, xlim); ax.set_ylim(-ylim, ylim)
    even = [v for v in range(-int(ylim), int(ylim) + 1) if v % 2 == 0]
    for v in even:
        if v:
            ax.plot([-span - .5, span + .5], [v, v], color=GRID, lw=LW['grid'], zorder=0)
    ax.plot([-span - .5, span + .5], [0, 0], color=GRAY, lw=LW['ref'], zorder=1)
    gap = mm_to_data(ax, dy_mm=2.55)                               # one text line of an end label
    dec = np.arange(1, N_DEC + 1)
    lines = mirror_lines(spec, axis)
    for side, sign in (('paper', -1), ('patent', 1)):
        ends = [vals[-1] for _, _, vals, _ in lines[side]]
        for (m, colr, vals, p), yl in zip(lines[side], stack_labels(ends, gap)):
            gx, gy = smooth_curve(vals)
            ax.plot(sign * (gx - 1), gy, color=colr, lw=LW['data'], zorder=3)
            ax.plot(sign * (dec[1:-1] - 1), vals[1:-1], 'o', ms=1.5, mfc=colr, mec='white', mew=.3, alpha=.6, zorder=4)
            sig = p < ALPHA
            ax.plot([sign * span], [vals[-1]], 'o', ms=MS['data'] - .4, mfc=colr if sig else 'white', mec='white' if sig else colr,
                    mew=.7, zorder=5)
            ax.plot([sign * (span + .28), sign * (span + .85)], [vals[-1], yl], color=colr, lw=.5, zorder=2)
            ax.text(sign * (span + 1.0), yl, f"{m} {signed(vals[-1])}{stars_ns(p)}", color=colr, fontsize=TYPE['small'], va='center',
                    ha='right' if sign < 0 else 'left')
    # the y axis at the shared origin: ticks across it, their labels on its left (not at 0, where every line starts)
    tick = mm_to_data(ax, dx_mm=.7)
    ax.plot([0, 0], [-ylim, ylim], color=INK, lw=LW['axis'], zorder=2, solid_capstyle='butt')
    for v in even:
        ax.plot([-tick, tick], [v, v], color=INK, lw=LW['axis'], zorder=2)
        if v:
            ax.text(-1.7 * tick, v, signed(v, 0), ha='right', va='center', fontsize=TYPE['small'] - .5, zorder=7,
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
                        arrowprops=dict(arrowstyle='->', color=GRAY, lw=LW['arrow']))
            mm.text(x0 + sign * (span + 1.5) / 2 * unit, y - 5.9, MIRROR_ARROW[axis], ha='center', va='top', fontsize=TYPE['small'],
                    color=GRAY)
        mm.text(x0, y - 4.6, 'decile', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
    return ax


def draw_encoder_lines():
    """One row of two mirrored panels per combination of chains: (A) the pairs ordered by paper improbability, (B) by patent
    improbability; the ordinate is the same in every panel."""
    rows_ = list(SPEC_ROWS)
    top_ = float(LINES[LINES.index.get_level_values('specification').isin(rows_)].abs().max())
    YLIM = float(np.ceil(1.12 * top_ * 2) / 2)                        # the same ordinate in every panel
    row_h = ROW_HEAD + ROW_AX + ROW_TICK + ROW_GAP
    H_FIG = M_TOP + len(rows_) * row_h - ROW_GAP + M_BOTTOM
    PW = (FULL_WIDTH - M_LEFT - M_RIGHT - COL_GAP) / 2
    fig = canvas(FULL_WIDTH, H_FIG)
    mm = mm_canvas(fig)
    span_, unit_ = N_DEC - 1, (PW - 2 * MIRROR_LABEL_MM) / (2 * (N_DEC - 1))
    for j, (axis, lt) in enumerate((('paper', 'A'), ('patent', 'B'))):
        x = M_LEFT + j * (PW + COL_GAP)
        mm.text(x, H_FIG - 7.3, lt, fontsize=TYPE['letter'], fontweight='bold', va='center')
        mm.text(x + 4.2, H_FIG - 7.3, MIRROR_TITLE[axis], fontsize=TYPE['title'], fontweight='bold', va='center', ha='left')
        for side, sign, colr in (('paper', -1, PAPER), ('patent', 1, PATENT)):
            mm.text(x + PW / 2 + sign * (span_ / 2 + .5) * unit_, H_FIG - M_TOP + .3, SIDE_NAME[axis][side], ha='center', va='bottom',
                    fontsize=TYPE['title'], fontweight='bold', color=colr)
        for i, spec in enumerate(rows_):
            y_top = H_FIG - M_TOP - i * row_h
            encoder_mirror(fig, mm, x, y_top - ROW_HEAD - ROW_AX, PW, spec, axis, YLIM, last=i == len(rows_) - 1)
    for i, spec in enumerate(rows_):                                  # the row labels: the specification and its two chains
        y_lab = H_FIG - M_TOP - i * row_h - ROW_HEAD / 2 + .2
        name = SPEC_ROWS[spec] + ':'
        mm.text(M_LEFT, y_lab, name, fontsize=TYPE['label'], fontweight='bold', va='center', ha='left')
        mm.text(M_LEFT + text_width_mm(fig, name, TYPE['label'], 'bold') + 1.6, y_lab,
                f'papers scored by {SPEC_CHAINS[spec][0]}, patents by {SPEC_CHAINS[spec][1]}', fontsize=TYPE['label'], va='center', ha='left', color=INK)
    y_mid = M_BOTTOM + (len(rows_) * row_h - ROW_GAP) / 2
    mm.text(2.3, y_mid, 'Change in rank from decile 1 (percentile points)', rotation=90, ha='center', va='center', fontsize=TYPE['label'])
    handles = [Line2D([], [], color=colr, lw=LW['data'], label=f'{m}  {name}') for m, name, colr in MIRROR_TYPES]
    handles += [Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc=INK, mec=INK, mew=.7, label='decile 10 against decile 1: P < 0.05'),
                Line2D([], [], color=INK, lw=0, marker='o', ms=MS['data'], mfc='white', mec=INK, mew=.7, label='n.s.')]
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.5, 1 - .3 / H_FIG), ncol=len(handles), frameon=False,
               fontsize=TYPE['legend'], handlelength=1.8, columnspacing=1.5, handletextpad=.5)
    return fig


# --- from the tidy tables to the figures and tables ----------------------------------------------------------------

def raw_scores(profiles):
    """The raw scores of the sampled documents along the distance between checkpoint and document, with each chain
    that starts from a domain model beside the primary chain (score_profiles.parquet)."""
    global PROFILES
    PROFILES = profiles
    model_style()
    return draw_raw(lambda primary, domain_model: [primary, domain_model], True)


def year_matrix(matrix):
    """The adjusted score by document cohort and checkpoint year, one map per chain (year_matrix.parquet)."""
    global MATRIX
    MATRIX = matrix
    model_style()
    return draw_year_matrix()


def two_chains(documents, domain, first, second):
    """The documents of a domain under two chains, side by side: the year, then the improbability and the decile under the
    first and under the second chain. A document without an improbability or a decile under one of the two is left out."""
    d = documents[documents.domain.eq(domain)]
    a, b = (d[d.chain.eq(chain)].set_index('document') for chain in (first, second))
    both = pd.DataFrame({'year': a.year, 'improbability_first': a.improbability, 'improbability_second': b.improbability,
                         'decile_first': a.improbability_decile.astype(float), 'decile_second': b.improbability_decile.astype(float)})
    return both.dropna()


def chain_agreement(documents):
    """How far two chains agree on the improbability of the same documents, for the four comparisons of the SI.

    Returns two tables: one row per comparison (documents, Pearson and Spearman correlation of the two improbabilities,
    shares of documents in the same decile, within one decile, and of the top three deciles of the first chain that are
    in the top three of the second, and the range of the yearly Spearman correlation), and one row per comparison and
    year with the Spearman correlation within the year."""
    rows, years = [], []
    for domain, first, second in COMPARISONS:
        t = two_chains(documents, domain, first, second)
        yearly = {year: g.improbability_first.corr(g.improbability_second, method='spearman') for year, g in t.groupby('year')}
        top = t.decile_first >= 8
        rows.append(dict(domain=domain, first_chain=first, second_chain=second, documents=len(t),
                         pearson=t.improbability_first.corr(t.improbability_second),
                         spearman=t.improbability_first.corr(t.improbability_second, method='spearman'),
                         same_decile=(t.decile_first == t.decile_second).mean(),
                         within_one_decile=((t.decile_first - t.decile_second).abs() <= 1).mean(),
                         top3_kept=(top & (t.decile_second >= 8)).sum() / top.sum(),
                         year_spearman_min=min(yearly.values()), year_spearman_max=max(yearly.values())))
        years += [dict(domain=domain, first_chain=first, second_chain=second, year=year, spearman=rho) for year, rho in yearly.items()]
    return pd.DataFrame(rows), pd.DataFrame(years)


def encoder_scores(documents, agreement, by_year):
    """The same paired documents under two encoders: the two improbabilities document by document, where the documents of
    each decile go, and the rank correlation in each cohort year (paired_documents_by_chain.parquet and the two tables
    of `chain_agreement`). The papers are drawn under OA_BERT and OA_SciBERT, the patents under the two grant-year chains,
    Pat_BERT and Pat_PatBERT; the other two comparisons of the patents are the gray lines of the last panel."""
    global SCORES, AGREEMENT, BY_YEAR
    SCORES = {}
    for (domain, chain), d in documents.groupby(['domain', 'chain']):
        SCORES[(domain, chain)] = d.set_index('document').sort_index().assign(improbability_decile=lambda t: t.improbability_decile.astype(float))
    AGREEMENT = agreement
    BY_YEAR = {}
    for domain, first, second in COMPARISONS:
        rows = by_year[by_year.domain.eq(domain) & by_year.first_chain.eq(first) & by_year.second_chain.eq(second)]
        BY_YEAR[(domain, first, second)] = rows.set_index('year').spearman.sort_index()
    print_style(dpi=110)
    return draw_scores()


def compare_chains(contrasts, first, second):
    """Two combinations of chains against each other over the sixteen contrasts of Figure 3 C, D (deciles 8-10 against
    1-3): how many keep their sign, how many are significant under both and agree in sign, the correlation of the two
    sets of estimates and the largest difference between two estimates (percentile points)."""
    key = ['document', 'outcome', 'ordered_by']
    a = contrasts[contrasts.specification.eq(first)].set_index(key)
    b = contrasts[contrasts.specification.eq(second)].set_index(key).loc[a.index]
    same = np.sign(a.difference_points) == np.sign(b.difference_points)
    both = (a.p < ALPHA) & (b.p < ALPHA)
    return dict(first=first, second=second, contrasts=len(a), same_sign=int(same.sum()), significant_in_both=int(both.sum()),
                significant_same_sign=int((both & same).sum()), correlation=float(np.corrcoef(a.difference_points, b.difference_points)[0, 1]),
                largest_difference=float((b.difference_points - a.difference_points).abs().max()))


def encoder_lines(lines, ends):
    """The mirrored panels of Figure 3 C, D under each combination of chains, one row per combination
    (chain_lines.parquet, chain_line_ends.parquet)."""
    global LINES, ENDS, SPEC_CHAINS
    key = ['specification', 'document', 'outcome', 'ordered_by']
    LINES = lines.set_index(key + ['improbability_decile']).change_points.sort_index()
    ENDS = ends.set_index(key).sort_index()
    chains = ends.drop_duplicates('specification').set_index('specification')
    SPEC_CHAINS = {spec: (row.paper_chain, row.patent_chain) for spec, row in chains.iterrows()}
    print_style(dpi=110)
    return draw_encoder_lines()
