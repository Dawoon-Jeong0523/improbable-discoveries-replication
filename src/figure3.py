"""Figure 3. Paired papers and patents: two records of one discovery in two communities.

Panel A shows how the pairs are distributed over the raw scores of their two documents (the log pseudo-perplexity of the
paper and of the patent), with the improbability of paired documents in two insets; panel B compares paired documents with
all other documents; panels C and D follow four outcomes of the paper and of the patent along one improbability, mirrored
around decile 1. `draw` builds the whole figure from the tables of data/figure3; `panel_a`, `panel_b` and `panels_c_d`
draw one part alone.

Two citation percentiles are drawn. That of panel B is the mid-rank percentile of a document among the paired and unpaired
documents of its year and field or CPC section (0-100). Panels C and D use the citation percentile of Figure 2, which ranks
among all works of the field or the patents of the technology sector and year (0-1 in the tables).

The tables reach the drawing functions through the names set to None below: each public function at the end of the module
fills the ones its panels read, then draws. Inside the module the outcomes carry short names (OUTCOME_CODE): pctl_c5 for
the citation percentile, and F_5_pctl, E_5_pctl and G_5_pctl for the ranks of the three shares.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch
from matplotlib.ticker import MaxNLocator
from mpl_toolkits.mplot3d import proj3d
from scipy.interpolate import make_smoothing_spline

from .stats import signed
from .style import (CITATION_TYPE, GRAY, GRID, INK, LW, MS, PAPER, PATENT, TYPE, ax_at, canvas, cell, letter, mm_canvas, mm_to_data,
                    open_axes, print_style, size_mm, text_width_mm)

N_DEC = 10                                                                   # deciles

OUTCOME_CODE = {'citations': 'pctl_c5', 'foundation': 'F_5_pctl', 'extension': 'E_5_pctl', 'generalization': 'G_5_pctl'}
TYPE_CODE = {'foundation': 'F', 'extension': 'E', 'generalization': 'G'}
C5_COLOR3 = '#6b6b6b'
FIG3_SIZE = (180, 137)                                                       # mm
FIG3_A, FIG3_B, FIG3_CF = (0, 0, 70, 70), (71, 0, 109, 70), (0, 72, 180, 65)   # x, y, w, h in mm; FIG3_CF holds panels C and D
VIEW = (28, -52)                                                             # the 3-D view of panel A

# the tables the panels read; the functions at the end of the module fill them in
SX = SY = Z = xs = ys = HISTOGRAMS = SUMMARY = PERCENTILES = SHARES = SHARE_TESTS = PROFILES = END_CONTRASTS = None


def star(p):
    """Significance stars of a two-sided P value (n.s. at P >= 0.05)."""
    return '***' if p < .001 else '**' if p < .01 else '*' if p < .05 else 'n.s.'


# panel A: the surface, the arrows naming its two axes, the two insets
def direction_arrows(ax, xr, yr, z0, xlab, ylab, out=.1, lw=1.0, head=7, fontsize=TYPE['annot']):
    """Arrows along the two floor edges nearer the viewer, outside the box, pointing to the larger values, each named on its
    far side from the box."""
    e, a = np.deg2rad(ax.elev), np.deg2rad(ax.azim)
    vx, vy = np.cos(e) * np.cos(a), np.cos(e) * np.sin(a)
    (x0, x1), (y0, y1) = xr, yr
    y_edge = y0 - out * (y1 - y0) if vy < 0 else y1 + out * (y1 - y0)
    x_edge = x1 + out * (x1 - x0) if vx > 0 else x0 - out * (x1 - x0)
    M = ax.get_proj()
    at = lambda x, y: np.array(proj3d.proj_transform(x, y, z0, M)[:2])
    ax.figure.canvas.draw()
    centre = ax.transData.transform(at((x0 + x1) / 2, (y0 + y1) / 2))
    for start, end, lab in ((at(x0, y_edge), at(x1, y_edge), xlab), (at(x_edge, y0), at(x_edge, y1), ylab)):
        ax.annotate('', xy=end, xytext=start, xycoords='data', annotation_clip=False,
                    arrowprops=dict(arrowstyle='-|>', color=INK, lw=lw, mutation_scale=head, shrinkA=0, shrinkB=0))
        s_, e_ = ax.transData.transform(start), ax.transData.transform(end)
        d = (e_ - s_) / np.linalg.norm(e_ - s_)
        n = np.array([-d[1], d[0]])
        n = n if n @ (centre - (s_ + e_) / 2) > 0 else -n
        n = -n
        angle = np.degrees(np.arctan2(d[1], d[0]))
        angle = angle - 180 if angle > 90 else angle + 180 if angle < -90 else angle
        ax.annotate(lab, xy=(start + end) / 2, xycoords='data', xytext=tuple(.95 * fontsize * n), textcoords='offset points',
                    rotation=angle, rotation_mode='anchor', ha='center', va='center', fontsize=fontsize, color=INK,
                    annotation_clip=False, fontweight='bold')


def improbability_inset(c, side, x, y, w, h):
    """The improbability of the paired documents of one domain (bars, in the domain's colour) against every document of the
    domain (line), as densities; the two means at the right. The axis runs from -3 to 5 SD: the two end bins of the table,
    which collect the values beyond -4 and 6, lie outside it."""
    ins = ax_at(c, x, y, w, h)
    colr = PAPER if side == 'paper' else PATENT
    hh = HISTOGRAMS[(HISTOGRAMS.side == side) & (HISTOGRAMS.population == 'pairs')]
    aa = HISTOGRAMS[(HISTOGRAMS.side == side) & (HISTOGRAMS.population == 'all documents')]
    ins.bar(hh.bin_lo, hh.density, width=hh.bin_hi - hh.bin_lo, align='edge', color=colr, alpha=.6, lw=0)
    ins.plot((aa.bin_lo + aa.bin_hi) / 2, aa.density, color=INK, lw=.8)
    ins.axvline(0, color=GRAY, lw=.5, ls=':')
    sp_, sa_ = SUMMARY.loc[(side, 'pairs')], SUMMARY.loc[(side, 'all documents')]
    ins.set_xlim(-3, 5); ins.set_ylim(0, 1.15 * max(hh.density.max(), aa.density.max())); ins.set_yticks([])
    ins.set_xticks([-2, 0, 2, 4]); ins.tick_params(labelsize=TYPE['small'], length=1.6, pad=1)
    ins.set_xlabel(f"{'Paper' if side == 'paper' else 'Patent'} improbability (SD)", fontsize=TYPE['small'], labelpad=1, color=colr, fontweight='bold')
    for k_ in ('top', 'right', 'left'):
        ins.spines[k_].set_visible(False)
    ins.text(1.04, .95, f"mean:\npairs {signed(sp_['mean'], 2)}\nall {signed(sa_['mean'], 2)}", transform=ins.transAxes,
             ha='left', va='top', fontsize=TYPE['small'], color=INK, linespacing=1.05)
    ins.patch.set_alpha(0)
    return ins


def draw_a(c):
    """Panel A: the pairs over the two raw language-model scores (log pseudo-perplexity), and the two improbability insets. The two
    arrows along the floor, which are labelled with the two improbabilities, point to the higher raw scores."""
    W, H = size_mm(c)
    with plt.rc_context({'grid.color': GRID, 'grid.linewidth': .35, 'axes.linewidth': .4}):
        ax = ax_at(c, -2.0, -1.5, W + 1.0, H - 14.5, projection='3d')
    ax.plot_surface(SX, SY, Z, cmap=plt.cm.coolwarm, vmin=0, vmax=Z.max(), linewidth=0, antialiased=True,
                    rcount=SX.shape[0], ccount=SX.shape[1], rasterized=True)
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 0)); axis.line.set_linewidth(.4)
    ax.set_zlabel('Pairs per bin', labelpad=-2, fontsize=TYPE['label'])
    ax.tick_params(axis='both', labelsize=TYPE['small'], pad=-2.5)
    ax.tick_params(axis='z', labelsize=TYPE['small'], pad=-1)
    ax.xaxis.set_major_locator(MaxNLocator(4)); ax.yaxis.set_major_locator(MaxNLocator(4)); ax.zaxis.set_major_locator(MaxNLocator(4))
    ax.set_xticklabels([]); ax.set_yticklabels([])
    for a_ in (ax.xaxis, ax.yaxis):
        a_._axinfo['tick']['inward_factor'] = a_._axinfo['tick']['outward_factor'] = 0
    ax.set_zlim(0, Z.max()); ax.view_init(*VIEW); ax.set_box_aspect(None, zoom=.93)
    direction_arrows(ax, (xs[0], xs[-1]), (ys[0], ys[-1]), 0, 'Paper improbability', 'Patent improbability', out=.06)
    improbability_inset(c, 'paper', 6.5, H - 11.2, 16, 8.0)
    improbability_inset(c, 'patent', 38.5, H - 11.2, 16, 8.0)
    return ax


# panel B: PPP against non-PPP
PPP3_SIDES = {'paper': 'Papers', 'patent': 'Patents'}
PPP3_SIDE_COLORS = {'paper': PAPER, 'patent': PATENT}
FEG3_NAMES = [('F', 'Foundation'), ('E', 'Extension'), ('G', 'Generalization')]
PPP3_HATCH, BAR3_W, BAR3_VALUE_GAP = '++++', .4, 1.0
X3 = lambda k, j: 3.75 * k + 1.0 * j


def bar3(ax, x, v, lo, hi, colr, ppp, value_h):
    """One bar: plain (non-PPP) or gridded (PPP), its interval, its value written vertically 1 mm above the interval."""
    ax.bar(x, v, width=BAR3_W, color=colr, edgecolor='white' if ppp else colr, hatch=PPP3_HATCH if ppp else None, linewidth=0, zorder=2)
    if hi > lo:
        ax.errorbar(x, v, yerr=[[v - lo], [hi - v]], fmt='none', ecolor=INK, elinewidth=LW['err'], capsize=1.4, capthick=LW['err'], zorder=3)
    s, y0 = f'{v:.1f}', max(v, hi) + BAR3_VALUE_GAP * value_h
    ax.text(x, y0, s, ha='center', va='bottom', rotation=90, fontsize=TYPE['small'], fontweight='bold', zorder=4)
    return y0 + text_width_mm(ax.figure, s, TYPE['small'], 'bold') * value_h


def draw_b(c):
    """Panel B: mean five-year citation percentiles and mean Foundation, Extension and Generalization shares of PPP and
    non-PPP documents, with the tests of their differences."""
    W, H = size_mm(c)
    B, T = 11.0, 11.5
    ax_c = ax_at(c, 12.5, B, 21, H - B - T)
    ax_s = ax_at(c, 46.5, B, W - 46.5 - 1.5, H - B - T)
    ax_c.set_ylim(0, 108); ax_s.set_ylim(0, np.ceil((100 * SHARES.ci_high.max() + 16) / 10) * 10)
    ax_c.set_xlim(-.55, 1.55); ax_s.set_xlim(-.6, X3(1, 2) + .6)
    vh_c, vh_s = mm_to_data(ax_c, dy_mm=1.0), mm_to_data(ax_s, dy_mm=1.0)
    for k, side in enumerate(PPP3_SIDES):
        tops = {}
        for status, dx in (('PPP', -BAR3_W / 2), ('non-PPP', BAR3_W / 2)):
            ppp = status == 'PPP'
            r = PERCENTILES[PERCENTILES.side.eq(side) & PERCENTILES.group.eq(status)].iloc[0]
            tops['C5'] = max(tops.get('C5', -np.inf), bar3(ax_c, k + dx, r['mean_percentile'], r.mean_ci_low, r.mean_ci_high,
                                                           C5_COLOR3, ppp, vh_c))
            for j, (cc, _) in enumerate(FEG3_NAMES):
                r = SHARES[SHARES.side.eq(side) & SHARES.group.eq(status) & SHARES.component.eq(cc)].iloc[0]
                t_ = bar3(ax_s, X3(k, j) + dx, 100 * r['mean'], 100 * r.ci_low, 100 * r.ci_high, CITATION_TYPE[cc][1], ppp, vh_s)
                tops[cc] = max(tops.get(cc, -np.inf), t_)
        s_ = star(PERCENTILES[PERCENTILES.side.eq(side) & PERCENTILES.group.eq('PPP')].mean_difference_p.iloc[0])
        ax_c.text(k, tops['C5'] + .8 * vh_c, s_, ha='center', va='bottom', fontsize=TYPE['annot'],
                  fontweight='bold' if s_ != 'n.s.' else 'normal', color=INK if s_ != 'n.s.' else GRAY)
        for j, (cc, _) in enumerate(FEG3_NAMES):
            s_ = star(SHARE_TESTS.loc[(side, cc), 'p'])
            ax_s.text(X3(k, j), tops[cc] + .8 * vh_s, s_, ha='center', va='bottom', fontsize=TYPE['annot'],
                      fontweight='bold' if s_ != 'n.s.' else 'normal', color=INK if s_ != 'n.s.' else GRAY)
        ax_s.text(X3(k, 1), 1.0, PPP3_SIDES[side], transform=ax_s.get_xaxis_transform(), ha='center', va='bottom',
                  fontsize=TYPE['title'], fontweight='bold', color=PPP3_SIDE_COLORS[side])
    ax_c.set_xticks([0, 1], list(PPP3_SIDES.values()))
    for t_, side in zip(ax_c.get_xticklabels(), PPP3_SIDES):
        t_.set_color(PPP3_SIDE_COLORS[side]); t_.set_fontweight('bold')
    ax_c.set_yticks(range(0, 101, 25)); ax_c.axhline(50, color=GRAY, lw=LW['ref'], ls=':', zorder=1)
    ax_c.set_ylabel('Mean five-year\ncitation percentile (C5)')
    ax_s.set_xticks([X3(k, j) for k in range(2) for j in range(3)], [cc for _ in range(2) for cc, _ in FEG3_NAMES])
    for t_, (cc, _) in zip(ax_s.get_xticklabels(), FEG3_NAMES * 2):
        t_.set_color(CITATION_TYPE[cc][1]); t_.set_fontweight('bold')
    ax_s.set_ylabel('Mean share of the\nfive-year citers (%)')
    for ax in (ax_c, ax_s):
        open_axes(ax, grid='y'); ax.tick_params(axis='x', length=0, pad=2)
    mm = mm_canvas(c)
    mm.text(46.5 + (W - 46.5 - 1.5) / 2, .5, 'F Foundation   E Extension   G Generalization', ha='center', va='bottom',
            fontsize=TYPE['small'], color=GRAY)
    c.legend(handles=[Patch(facecolor=GRAY, edgecolor='white', hatch=PPP3_HATCH, lw=0, label='PPP documents'),
                      Patch(facecolor=GRAY, lw=0, label='non-PPP documents')],
             loc='upper right', bbox_to_anchor=(1, 1), ncol=2, borderaxespad=0, handlelength=1.6, columnspacing=1.2)
    return ax_c, ax_s


MIRROR_TYPES = [('pctl_c5', 'Citations', INK), ('F_5_pctl', *CITATION_TYPE['F']), ('E_5_pctl', *CITATION_TYPE['E']), ('G_5_pctl', *CITATION_TYPE['G'])]
# the two documents of a pair, named from the improbability on the x axis: the document whose improbability varies, and its pair
SIDE_NAME = {'paper': {'paper': 'Papers', 'patent': 'Paired patents'},      # along paper improbability
             'patent': {'paper': 'Paired papers', 'patent': 'Patents'}}     # along patent improbability
MIRROR_TITLE = {'paper': 'Pairs ordered by paper improbability', 'patent': 'Pairs ordered by patent improbability'}
MIRROR_ARROW = {'paper': 'Higher paper improbability', 'patent': 'Higher patent improbability'}
MIRROR_YLIM = 7                    # percentile points on either side of zero
MIRROR_LABEL_MM = 17.5             # room for the end labels beyond decile 10, each side
MIRROR_SPLIT = 94                  # panel C's cell is wider by its y-axis label, so that the two axes are equally wide
SMOOTH_LAM = 0.5                   # the smoothing spline's roughness penalty, deciles as the unit


def smooth_curve(vals, lam=SMOOTH_LAM, n=181):
    """A cubic smoothing spline through the ten deciles, held at 0 at decile 1 (the reference, 0 by construction): (deciles,
    values) on a fine grid."""
    dec = np.arange(1, N_DEC + 1, dtype=float)
    grid = np.linspace(1, N_DEC, n)
    return grid, make_smoothing_spline(dec, np.asarray(vals, float), w=np.r_[1e6, np.ones(N_DEC - 1)], lam=lam)(grid)


def stack_labels(ys, gap):
    """Heights for labels of the end values ys, pushed apart by at least `gap` and kept centred on the values."""
    order = np.argsort(ys)
    pos = np.asarray(ys, float)[order].copy()
    for _ in range(100):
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


def mirror_lines(axis):
    """The lines of panel C or D along one improbability, for both documents: (name, colour, change from decile 1 at deciles 1..10 in
    percentile points, P of decile 10 against decile 1)."""
    out = {}
    for side in ('paper', 'patent'):
        out[side] = []
        for col, name, colr in MIRROR_TYPES:
            y = PROFILES[(col, side)][axis]
            out[side].append((name, colr, 100 * (y - y[0]), float(END_CONTRASTS.loc[(col, side, axis), 'p'])))
    return out


def draw_mirror(c, axis, panel, ylabel=True, left=8.5):
    """One mirrored panel in cell c: the lines along one improbability as smoothed curves from a shared origin (decile 1) in the
    middle, the document whose improbability varies and its pair on either side (SIDE_NAME), the estimates as dots, and at
    the outer ends each line's change at decile 10 with the stars of its test (filled end marker: P < 0.05)."""
    W, H = size_mm(c)
    R, B, T = 1.5, 12.5, 12.0
    aw, ah = W - left - R, H - B - T
    span = N_DEC - 1
    unit = (aw - 2 * MIRROR_LABEL_MM) / (2 * span)                 # mm per decile
    xlim = span + MIRROR_LABEL_MM / unit
    ax = ax_at(c, left, B, aw, ah)
    ax.set_xlim(-xlim, xlim); ax.set_ylim(-MIRROR_YLIM, MIRROR_YLIM)
    for v in range(-MIRROR_YLIM + 1, MIRROR_YLIM):
        if v and v % 2 == 0:
            ax.plot([-span - .5, span + .5], [v, v], color=GRID, lw=LW['grid'], zorder=0)
    ax.plot([-span - .5, span + .5], [0, 0], color=GRAY, lw=LW['ref'], zorder=1)
    gap = mm_to_data(ax, dy_mm=4.9)                                # two text lines of an end label
    dec = np.arange(1, N_DEC + 1)
    lines = mirror_lines(axis)
    for side, sign in (('paper', -1), ('patent', 1)):
        ends = [vals[-1] for _, _, vals, _ in lines[side]]
        for (name, colr, vals, p), y in zip(lines[side], stack_labels(ends, gap)):
            gx, gy = smooth_curve(vals)
            ax.plot(sign * (gx - 1), gy, color=colr, lw=LW['data'], zorder=3)
            ax.plot(sign * (dec[1:-1] - 1), vals[1:-1], 'o', ms=1.7, mfc=colr, mec='white', mew=.3, alpha=.6, zorder=4)
            sig = p < .05
            ax.plot([sign * span], [vals[-1]], 'o', ms=MS['data'], mfc=colr if sig else 'white', mec='white' if sig else colr,
                    mew=.7, zorder=5)
            ax.plot([sign * (span + .25), sign * (span + .8)], [vals[-1], y], color=colr, lw=.5, zorder=2)
            ax.text(sign * (span + .95), y, f"{name}\n{'' if name == 'Citations' else 'share '}{signed(vals[-1])}{star(p) if sig else ' n.s.'}", color=colr,
                    fontsize=TYPE['annot'], va='center', ha='right' if sign < 0 else 'left', linespacing=1.0)
    # the y axis at the shared origin: ticks across it, their labels on its left (not at 0, where every line starts)
    tick = mm_to_data(ax, dx_mm=.7)
    ax.plot([0, 0], [-MIRROR_YLIM, MIRROR_YLIM], color=INK, lw=LW['axis'], zorder=2, solid_capstyle='butt')
    for v in range(-MIRROR_YLIM + 1, MIRROR_YLIM):
        if v % 2 == 0:
            ax.plot([-tick, tick], [v, v], color=INK, lw=LW['axis'], zorder=2)
            if v:
                ax.text(-1.7 * tick, v, signed(v, 0), ha='right', va='center', fontsize=TYPE['small'], zorder=7,
                        bbox=dict(facecolor='white', edgecolor='none', pad=.3))
    ax.plot([0], [0], 'o', ms=MS['data'], mfc=GRAY, mec='white', mew=.5, zorder=6)
    ticks = list(range(-span, span + 1))
    ax.set_xticks(ticks, [str(abs(t) + 1) if abs(t) + 1 in (1, 5, 10) else '' for t in ticks])
    ax.tick_params(axis='x', length=1.6, pad=1.5)
    ax.set_yticks([])
    for s_ in ('top', 'right', 'left'):
        ax.spines[s_].set_visible(False)
    ax.spines['bottom'].set_bounds(-span - .5, span + .5)
    ax.patch.set_alpha(0)
    # the names of the two sides, the arrows of rising improbability, the y-axis label, the panel letter and title (mm)
    mm = mm_canvas(c)
    x0 = left + aw / 2
    axis_colr = PAPER if axis == 'paper' else PATENT       # the arrows and their labels in the colour of the ordering document
    for side, sign, colr in (('paper', -1, PAPER), ('patent', 1, PATENT)):
        mm.text(x0 + sign * (span / 2 + .5) * unit, B + ah + 1.0, SIDE_NAME[axis][side], ha='center', va='bottom',
                fontsize=TYPE['title'], fontweight='bold', color=colr)
        mm.annotate('', xy=(x0 + sign * span * unit, B - 6.3), xytext=(x0 + sign * 1.5 * unit, B - 6.3),
                    arrowprops=dict(arrowstyle='->', color=axis_colr, lw=LW['arrow']))
        mm.text(x0 + sign * (span + 1.5) / 2 * unit, B - 7.3, MIRROR_ARROW[axis], ha='center', va='top', fontsize=TYPE['small'],
                color=axis_colr)
    mm.text(x0, B - 3.6, 'decile', ha='center', va='center', fontsize=TYPE['small'], color=GRAY)
    if ylabel:
        mm.text(2.6, B + ah / 2, 'Change in rank from decile 1\n(percentile points)', rotation=90, ha='center', va='center',
                fontsize=TYPE['label'], linespacing=1.1)
    mm.text(.2, H - 3.2, panel, fontsize=TYPE['letter'], fontweight='bold', va='center')
    mm.text(4.4, H - 3.2, MIRROR_TITLE[axis], fontsize=TYPE['title'], fontweight='bold', va='center', ha='left')
    return ax


def _set_distributions(density, histograms, summary):
    """The tables of panel A."""
    global SX, SY, Z, xs, ys, HISTOGRAMS, SUMMARY
    grid = density.pivot(index='paper_log_pseudo_perplexity', columns='patent_log_pseudo_perplexity', values='pairs_per_bin')
    xs, ys, Z = grid.index.to_numpy(), grid.columns.to_numpy(), grid.to_numpy()
    SX, SY = np.meshgrid(xs, ys, indexing='ij')
    HISTOGRAMS = histograms.rename(columns={'domain': 'side', 'bin_low': 'bin_lo', 'bin_high': 'bin_hi'})
    SUMMARY = summary.set_index(['domain', 'population'])


def _set_ppp(percentiles, shares, share_tests):
    """The tables of panel B."""
    global PERCENTILES, SHARES, SHARE_TESTS
    PERCENTILES = percentiles.rename(columns={'domain': 'side'})
    SHARES = shares.assign(component=shares.citation_type.map(TYPE_CODE)).rename(columns={'domain': 'side'})
    SHARE_TESTS = share_tests.assign(component=share_tests.citation_type.map(TYPE_CODE)).set_index(['domain', 'component'])


def _set_mirror(profiles, contrasts):
    """The lines of panels C and D, and the test of each line at its end."""
    global PROFILES, END_CONTRASTS
    PROFILES = {}
    for (outcome, document, by), g in profiles.groupby(['outcome', 'document', 'ordered_by']):
        PROFILES.setdefault((OUTCOME_CODE[outcome], document), {})[by] = g.sort_values('improbability_decile').mean_rank.to_numpy()
    ends = contrasts[contrasts.contrast.eq('decile 10 minus decile 1')]
    END_CONTRASTS = ends.assign(measure=ends.outcome.map(OUTCOME_CODE)).set_index(['measure', 'document', 'ordered_by'])


def _draw_c_d(fig, x=0.0, y=0.0):
    """Panels C and D side by side, x, y mm from the top left of the figure."""
    _, _, w, h = FIG3_CF
    draw_mirror(cell(fig, x, y, MIRROR_SPLIT, h), 'paper', 'C')
    draw_mirror(cell(fig, x + MIRROR_SPLIT, y, w - MIRROR_SPLIT, h), 'patent', 'D', ylabel=False, left=.5)


def _alone(name, panel, box):
    """One panel on a canvas of its own, at its size in the figure."""
    print_style()
    _, _, w, h = box
    fig = canvas(w, h)
    c = cell(fig, 0, 0, w, h)
    panel(c)
    letter(c, name.upper())
    return fig


def panel_a(density, histograms, summary):
    """Panel A alone: how the pairs are distributed over the two scores, and the improbability of paired documents."""
    _set_distributions(density, histograms, summary)
    return _alone('a', draw_a, FIG3_A)


def panel_b(percentiles, shares, share_tests):
    """Panel B alone: citation percentiles and citation-type shares of PPP and non-PPP documents."""
    _set_ppp(percentiles, shares, share_tests)
    return _alone('b', draw_b, FIG3_B)


def panels_c_d(profiles, contrasts):
    """Panels C and D alone: the outcomes of the paper and of the patent along paper (C) and patent (D) improbability."""
    _set_mirror(profiles, contrasts)
    print_style()
    fig = canvas(FIG3_CF[2], FIG3_CF[3])
    _draw_c_d(fig)
    return fig


def draw(density, histograms, summary, percentiles, shares, share_tests, profiles, contrasts):
    """Figure 3 from the tables of data/figure3. Returns the figure (180 x 137 mm)."""
    _set_distributions(density, histograms, summary)
    _set_ppp(percentiles, shares, share_tests)
    _set_mirror(profiles, contrasts)
    print_style()
    fig = canvas(*FIG3_SIZE)
    for name, box, panel in (('a', FIG3_A, draw_a), ('b', FIG3_B, draw_b)):
        c = cell(fig, *box)
        panel(c)
        letter(c, name.upper())
    _draw_c_d(fig, FIG3_CF[0], FIG3_CF[1])
    return fig
