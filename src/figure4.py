"""Figure 4. Who writes improbable papers and patents, and who cites them.

Panels A-F: the mean improbability of documents by the career age and the size of their team and by the number of
scientist-inventors on it. Panels G and H: the career stage of the teams that cite documents of each improbability
decile. Panel I: the citations patent examiners add, by decile and group of patents. `draw` builds the whole figure
from the tables of data/figure4; `panels_a_to_f`, `panel_g`, `panel_h` and `panel_i` draw one part alone.

The tables reach the drawing functions through the names set to None below: each public function at the end of the
module fills the ones its panels read, then draws. Each of panels A-F has its own y scale. The two colours of a rise and
a fall (UP, DOWN; for `bracket`, which the printed figure does not use) are set in this module; the other colours and the
type sizes come from `style.py`.
"""
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.ticker import FuncFormatter, MaxNLocator

from .stats import signed, stars, stars_ns
from .style import (CITATION_TYPE, CITING_PAPERS, DASH, EARLY_CAREER, FULL_WIDTH, GRAY, INK, LW, MS, PAPER, PATENT, SENIOR_CAREER, TYPE,
                    ax_at, canvas, cell, letter, mm_canvas, mm_to_data, open_axes, print_style, size_mm, text_width_mm)

EARLY, SENIOR = 5, 20                       # a team is early-career up to 5 years of median career age, senior from 20
AGE_STEP, AGE_TOP = 3, 30                   # career-age bins of three years, the last one 30 and more
SCI_TOP = 4                                 # four or more scientist-inventors are one bin (teams with at least one)
SIZE_TOP = {'paper': 10, 'patent': 6}       # the largest team-size bin (and more)
N_DEC = 10
LOWER_ROW_H = 72                            # height of panels G-I drawn alone (mm)
PRINTED_ROW_H = LOWER_ROW_H + 12            # height of panels G-I in the printed figure (mm)
POPULATION_CODE = {'all documents': 'all', 'PPP documents': 'ppp'}
CONTRAST_CODE = {'early career minus mid career': 'early', 'senior minus mid career': 'senior',
                 'two largest sizes minus sizes 1 and 2': 'size_ends', 'three or more minus one or two': 'sci_ends'}
STAGE_OUTCOME = {'early': 'early-career share', 'mid': 'mid-career share', 'senior': 'senior share'}
TYPE_CODE = {'foundation': 'F', 'extension': 'E', 'generalization': 'G'}

# the tables the panels read; the functions at the end of the module fill them in
TEAMS = TEAM_CONTRASTS = STAGE_SHARES = AGE_SHIFT = STAGE_TESTS = None
EXAMINER = EXAMINER_BY_TYPE = EXAMINER_SHARE = EXAMINER_SLOPES = None


def spread(ys, gap):
    """Label heights as near ys as possible and at least gap apart (data units), the order kept."""
    ys = np.asarray(ys, float)
    order = np.argsort(ys)
    y = ys[order].copy()
    for _ in range(2):
        for i in range(1, len(y)):
            y[i] = max(y[i], y[i - 1] + gap)
        y += (ys[order] - y).mean()
    for i in range(1, len(y)):
        y[i] = max(y[i], y[i - 1] + gap)
    out = np.empty_like(y)
    out[order] = y
    return out


STAGES4 = [('early', 'Early career', f'≤ {EARLY} y', EARLY_CAREER), ('mid', 'Mid career', f'{EARLY}–{SENIOR} y', GRAY),
           ('senior', 'Senior', f'≥ {SENIOR} y', SENIOR_CAREER)]


def draw_stage_panel(c, D, strip, S, xlabel, side):
    """Panels G and H. Above: each career stage's share of the citing teams as a change from decile 1 (points), named at
    its end with its stars and its share at decile 1. Below: the shift of the citing teams' career age, deciles 8-10
    minus 1-3 (points), coloured by stage.

    D: shares by decile (rows) and stage (columns); strip: the shift by career age, 0 to 40 years (the label of the
    senior teams sums the ages from 20 to 40); S: the test of each stage; side: 'paper' or 'patent', the documents cited,
    which the title names in their colour."""
    W, Hh = size_mm(c)
    Lm, Rm = 11.5, 19.0
    ax = ax_at(c, Lm, 38.0, W - Lm - Rm, Hh - 38.0 - 6.5)
    # the title and the x-axis label in the colour of the cited documents (side: 'paper' or 'patent'): papers red, patents blue
    noun, side_c = ('papers', PAPER) if side == 'paper' else ('patents', PATENT)
    mm_canvas(c).text(Lm, Hh - 1.6, 'Career stage of the teams citing ' + noun, fontsize=TYPE['small'], color=side_c, fontweight='bold',
                      va='top')
    ch = {k: D[k] - D[k].iloc[0] for k, *_ in STAGES4}
    for k, _, _, col in STAGES4:
        ax.plot(D.index, ch[k], '-o', color=col, lw=LW['data'], ms=MS['small'], mec='white', mew=.3, zorder=3)
    ax.axhline(0, color=GRAY, lw=LW['ref'], zorder=1)
    lo, hi = min(v.min() for v in ch.values()), max(v.max() for v in ch.values())
    ax.set_ylim(lo - .12 * (hi - lo), hi + .12 * (hi - lo))
    ax.set_xlim(.6, 10.4); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:+.0f}'.replace('-', '−').replace('+0', '0')))
    ax.set_xlabel(xlabel, labelpad=1.5, color=side_c); ax.set_ylabel('Citing-team share minus\nits decile-1 share (pp)')
    open_axes(ax, grid='y')
    ends = np.array([ch[k].iloc[-1] for k, *_ in STAGES4])
    ys = spread(ends, mm_to_data(ax, dy_mm=5.4))
    for (k, name, rng, col), y in zip(STAGES4, ys):
        ax.text(10.75, y + mm_to_data(ax, dy_mm=1.0), f'{name}{stars_ns(S[k].p)}', color=col, fontsize=TYPE['small'],
                fontweight='bold', va='center', ha='left', clip_on=False)
        ax.text(10.75, y - mm_to_data(ax, dy_mm=1.4), f'{D[k].iloc[0]:.1f}% at decile 1', color=col, fontsize=TYPE['small'],
                va='center', ha='left', clip_on=False)
    st = ax_at(c, Lm, 8.6, W - Lm - 2.0, 15.5)
    diff = strip
    st.bar(diff.index, diff.to_numpy(), width=.82, lw=0, zorder=2,
           color=[EARLY_CAREER if a <= EARLY else GRAY if a < SENIOR else SENIOR_CAREER for a in diff.index])
    st.axhline(0, color=INK, lw=.5, zorder=3)
    lo_, hi_ = diff.min(), diff.max()
    st.set_ylim(lo_ - .12 * (hi_ - lo_), hi_ + .42 * (hi_ - lo_))
    st.set_xlim(-.7, 40.7); st.set_xticks([0, 5, 10, 20, 30, 40])
    st.yaxis.set_major_locator(MaxNLocator(nbins=3)); st.tick_params(labelsize=TYPE['small'])
    st.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'.replace('-', '−')))
    st.set_xlabel("Citing team's median career age (years)", fontsize=TYPE['small'], labelpad=1.2)
    st.set_ylabel('Δ pp', fontsize=TYPE['small'], labelpad=1.5)
    open_axes(st)
    halo = [pe.withStroke(linewidth=1.6, foreground='white')]
    for name, a0, a1, colr, x_ in (('early', 0, EARLY, EARLY_CAREER, 1.0), ('mid', EARLY + 1, SENIOR - 1, GRAY, 15.5), ('senior', SENIOR, 40, SENIOR_CAREER, 31.0)):
        st.text(x_, .985, f'{name} {signed(diff.loc[a0:a1].sum())}', transform=st.get_xaxis_transform(), ha='left' if name == 'early' else 'center',
                va='top', fontsize=TYPE['small'], color=colr, fontweight='bold', path_effects=halo)
    mm = mm_canvas(c)
    mm.text(1.5, 8.6 + 15.5 + 1.0, 'Focal deciles 8–10 minus 1–3 (pp)', fontsize=TYPE['small'], color=INK, va='bottom')


EXAMINER_KEY = {'PPP patents': 'PPP patents', 'non-PPP patents citing papers': 'Non-PPP patents\nciting papers', 'other patents': 'Other patents'}
EXAMINER_SERIES = [('PPP patents', 'PPP patents', PATENT, 'o', 'PPP'), ('non-PPP patents citing papers', 'Non-PPP patents citing papers', CITING_PAPERS, 'D', 'Citing papers'),
             ('other patents', 'Other patents', GRAY, 's', 'Other')]
INSET_W, INSET_H = 14.0, 8.0                 # panel I's inset (mm), in the lower right under the lines


def draw_i(c):
    """Panel I. Examiner-added citations per patent over five years by decile of the patent's own improbability and by
    group (every patent, cited or not; bands 95%), each line named at its end with its slope per SD. Inset: the
    examiner-added share of the citations of recorded source. Below: the same citations by their type for the cited
    patent, one axis each."""
    W, H = size_mm(c)
    Lm, Rm, y0 = 11.5, 18.5, 38.0                               # the margins of panels G and H, and the height their strip takes: here the three small axes
    w_ax, h_ax = W - Lm - Rm, H - y0 - 6.5                      # room above for the title, as G and H keep
    ax = ax_at(c, Lm, y0, w_ax, h_ax)
    D5 = EXAMINER
    for g_, lab, colr, mk, _ in EXAMINER_SERIES:
        d = D5[D5.group == g_].sort_values('decile')
        ax.fill_between(d.decile, d['mean'] - 1.96 * d.se, d['mean'] + 1.96 * d.se, color=colr, alpha=.12, lw=0)
        ax.plot(d.decile, d['mean'], '-', marker=mk, ms=MS['small'], lw=LW['data'], color=colr, mew=.6)
    up, dn = D5['mean'] + 1.96 * D5.se, D5['mean'] - 1.96 * D5.se
    lo, hi = float(dn.min()), float(up.max())
    ix, iy = Lm + w_ax - INSET_W - .3, y0 + 3.0                  # the inset, in the lower right under the lines
    x_in = .6 + (ix - 1.0 - Lm) / w_ax * 9.8                     # the decile at the inset's left edge
    lo_in = float(dn[D5.decile >= np.floor(x_in)].min())         # the lowest band over the inset
    k_in = iy - y0 + INSET_H + 1.6                               # mm from the axis' foot to the lowest band over the inset
    per_mm = max((hi - lo) / (h_ax - 2.4), (hi - lo_in) / (h_ax - k_in - 1.2))
    y_foot = min(lo - 1.2 * per_mm, lo_in - k_in * per_mm)
    ax.set_ylim(y_foot, y_foot + h_ax * per_mm)
    ax.set_xlim(.6, 10.4); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    ax.set_yticks([v for v in MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]).tick_values(lo, hi) if y_foot <= v <= hi + .5 * per_mm])
    ax.set_xlabel("Focal patent improbability decile", labelpad=1.5, color=PATENT)       # the patents' blue, as the title
    mm_canvas(c).text(Lm, H - 1.6, 'Examiner-added citations to patents', fontsize=TYPE['small'], color=PATENT, fontweight='bold', va='top')
    ax.set_ylabel('Examiner-added citations\nper patent (5 y)')
    open_axes(ax, grid='y')
    mm = mm_canvas(c)
    # each line named at its end, with its slope
    sl = EXAMINER_SLOPES.set_index('term')
    y_a, y_b = ax.get_ylim()
    ends = [y0 + (float(D5[(D5.group == g_) & (D5.decile == N_DEC)]['mean'].iloc[0]) - y_a) / (y_b - y_a) * h_ax for g_, *_ in EXAMINER_SERIES]
    lh = 2.3                                                     # a line of the labels (mm)
    for (g_, _, colr, _, _), y_ in zip(EXAMINER_SERIES, spread(ends, 3 * lh)):
        r, n_ = sl.loc[g_], EXAMINER_KEY[g_].count('\n') + 1
        y_split = y_ + (1 - n_) / 2 * lh                         # the name above, the slope below
        mm.text(W - Rm + .7, y_split, EXAMINER_KEY[g_], fontsize=TYPE['small'], color=colr, fontweight='bold', va='bottom', linespacing=.95)
        mm.text(W - Rm + .7, y_split - .3, f"{signed(r['b'], 2)}{stars(r['p'])} per SD", fontsize=TYPE['small'], color=colr, va='top')
    # the inset: the examiner-added share of the citations of recorded source
    ins = ax_at(c, ix, iy, INSET_W, INSET_H)
    S5 = EXAMINER_SHARE
    for g_, _, colr, mk, _ in EXAMINER_SERIES:
        d = S5[S5.group == g_].sort_values('decile')
        ins.fill_between(d.decile, d.share_cw - 1.96 * d.se_cw, d.share_cw + 1.96 * d.se_cw, color=colr, alpha=.12, lw=0)
        ins.plot(d.decile, d.share_cw, '-', marker=mk, ms=MS['small'] * .7, lw=LW['thin'], color=colr, mew=.4)
    lo_i, hi_i = float((S5.share_cw - 1.96 * S5.se_cw).min()), float((S5.share_cw + 1.96 * S5.se_cw).max())
    ins.set_ylim(lo_i - .06 * (hi_i - lo_i), hi_i + .06 * (hi_i - lo_i))
    ins.set_xlim(.6, 10.4); ins.set_xticks([1, 5, 10])
    ins.yaxis.set_major_locator(MaxNLocator(nbins=3, integer=True))
    ins.yaxis.tick_right()
    ins.tick_params(labelsize=TYPE['small'], length=1.6, pad=1.0)
    ins.patch.set_alpha(0)
    open_axes(ins)
    ins.spines['left'].set_visible(False); ins.spines['right'].set_visible(True)
    mm.text(ix + INSET_W + 4.4, iy + INSET_H / 2, 'Examiner-\nadded share\nof citations (%)', fontsize=TYPE['small'], color=INK, va='center',
            ha='left', linespacing=.95)
    # under the lines: the examiner-added citations of each type per patent
    ys, hs, gap = 8.6, 11.4, 5.8
    ws = (W - Lm - 2.0 - 2 * gap) / 3
    for j, T in enumerate('FEG'):
        a_ = ax_at(c, Lm + j * (ws + gap), ys, ws, hs)
        d_ = EXAMINER_BY_TYPE[EXAMINER_BY_TYPE.type == T]
        for g_, _, colr, mk, _ in EXAMINER_SERIES:
            d = d_[d_.group == g_].sort_values('decile')
            a_.fill_between(d.decile, d['mean'] - 1.96 * d.se, d['mean'] + 1.96 * d.se, color=colr, alpha=.12, lw=0)
            a_.plot(d.decile, d['mean'], '-', marker=mk, ms=MS['small'] * .6, lw=LW['thin'], color=colr, mew=.3)
        lo_t, hi_t = float((d_['mean'] - 1.96 * d_.se).min()), float((d_['mean'] + 1.96 * d_.se).max())
        a_.set_ylim(lo_t - .08 * (hi_t - lo_t), hi_t + .08 * (hi_t - lo_t))
        a_.set_xlim(.6, 10.4); a_.set_xticks([1, 5, 10])
        a_.yaxis.set_major_locator(MaxNLocator(nbins=3))
        a_.tick_params(labelsize=TYPE['small'], length=1.6, pad=1.0)
        open_axes(a_)
        right = j == 2                                           # the longest name ends at its axis's right edge
        mm.text(Lm + j * (ws + gap) + (ws if right else 0), ys + hs + .7, CITATION_TYPE[T][0], fontsize=TYPE['small'], color=CITATION_TYPE[T][1], fontweight='bold',
                va='bottom', ha='right' if right else 'left')
        if j == 1:
            a_.set_xlabel("Focal patent improbability decile", fontsize=TYPE['small'], labelpad=1.2, color=PATENT)
    mm.text(1.5, 8.6 + 15.5 + 1.0, 'By citation type: examiner-added, per patent (5 y)', fontsize=TYPE['small'], color=INK, va='bottom')


# panels A to F: who writes improbable papers and patents (the team's size held fixed in A, C, D and F); panels G to I below: who cites them
WR_ROW_H, WR_GAP, WR_TOP = 40, 4, 5               # mm: one row of a-f; the gap above g-i; the band of the key
WR_X, WR_W = (0, 67, 123.5), (67, 56.5, 56.5)     # mm: the columns of a-f (the first holds the axis' label)
WR_COLS = ['career age', 'team size', 'scientist-inventors']
WR_TITLE = {'career age': 'Career age', 'team size': 'Team size', 'scientist-inventors': 'Scientist-inventors'}
WR_XLABEL = {'career age': "Team's median career age (years)", 'scientist-inventors': 'Scientist-inventors on the team'}
UP, DOWN = '#00695C', '#8C510A'                   # a rise and a fall in the brackets (this module's own green; style.RISE is '#01665E')


def x_of(attr, side, x):
    """The position of a bin on its axis: the career-age bins at their centres (30 and more just right of 30)."""
    return x + AGE_STEP / 2 if attr == 'career age' else x


def bracket(ax, spans, y, marks):
    """A bracket over two groups of bins, as in Figure 2: a bar over each group, joined above, with the direction and the
    stars of each population (all documents in the domain's colour, PPP in black) above the join."""
    h = mm_to_data(ax, dy_mm=1.1)
    for a_, b_ in spans:
        ax.plot([a_, a_, b_, b_], [y - h, y, y, y - h], color=INK, lw=.5, clip_on=False, zorder=4)
    m0, m1 = [(a_ + b_) / 2 for a_, b_ in spans]
    ax.plot([m0, m0, m1, m1], [y, y + h, y + h, y], color=INK, lw=.5, clip_on=False, zorder=4)
    xm, dx = (m0 + m1) / 2, mm_to_data(ax, dx_mm=2.2)
    for k, (b_, p_, colr) in enumerate(marks):
        xk = xm + (k - (len(marks) - 1) / 2) * 2 * dx
        ax.plot([xk - .35 * dx], [y + 2.1 * h], marker='^' if b_ > 0 else 'v', ms=2.6, color=UP if b_ > 0 else DOWN, lw=0,
                clip_on=False, zorder=5, mec=colr, mew=.5)
        ax.text(xk + .05 * dx, y + 2.1 * h, stars_ns(p_) if p_ >= .05 else stars(p_), ha='left', va='center', fontsize=TYPE['small'] - .5,
                color=colr, clip_on=False)


def contrast(side, pop, attr, term):
    """The estimate and the P value of one bracket."""
    r = TEAM_CONTRASTS.set_index(['side', 'population', 'attribute', 'term']).loc[(side, pop, attr, term)]
    return float(r.b), float(r.p)


def draw_team_panel(c, side, attr, first):
    """One of panels A-F: mean improbability along one attribute of the team, all documents (line in the domain's colour)
    and PPP documents (dashed, black), on the panel's own y scale."""
    W, H = size_mm(c)
    L, R, B, T = (14.5 if first else 9.5), 2.0, 9.0, 4.5
    ax = ax_at(c, L, B, W - L - R, H - B - T)
    colr, who = (PAPER, 'Papers') if side == 'paper' else (PATENT, 'Patents')
    d = TEAMS[TEAMS.side == side]
    dp = d[d.attribute == attr]                                                                 # each panel on its own scale
    lo, hi = float((dp['mean'] - 1.96 * dp.se).min()), float((dp['mean'] + 1.96 * dp.se).max())
    ax.set_ylim(lo - .08 * (hi - lo), hi + .08 * (hi - lo))
    top = SIZE_TOP[side]
    if attr == 'career age':
        ax.axvspan(-1.5, EARLY + .5, color=EARLY_CAREER, alpha=.08, lw=0)
        ax.axvspan(SENIOR - .5, AGE_TOP + AGE_STEP + 1.5, color=SENIOR_CAREER, alpha=.08, lw=0)
    for pop, ls, lw, pc, face in (('all', '-', LW['data'], colr, colr), ('ppp', DASH, LW['thin'], INK, 'white')):
        g = d[(d.attribute == attr) & (d.population == pop)].sort_values('x')
        ax.errorbar([x_of(attr, side, v) for v in g.x], g['mean'], yerr=1.96 * g.se, color=pc, lw=lw, ls=ls, marker='o', ms=MS['small'],
                    mfc=face, mec=pc, mew=.5, elinewidth=LW['err'], ecolor=pc, capsize=1.0, capthick=LW['err'], zorder=3 if pop == 'all' else 2)
    if attr == 'career age':
        ax.set_xlim(-1.5, AGE_TOP + AGE_STEP + 1.5)
        ax.set_xticks([0, 10, 20, 30], ['0', '10', '20', '30+'])
    elif attr == 'team size':
        ax.set_xlim(.4, top + .6)
        ticks = list(range(1, top + 1)) if top <= 6 else [1, 2, 4, 6, 8, 10]
        ax.set_xticks(ticks, [str(v) if v < top else f'{v}+' for v in ticks])
    else:
        ax.set_xlim(.55, SCI_TOP + .45)                  # the teams with one or more scientist-inventors
        ax.set_xticks(range(1, SCI_TOP + 1), [str(k) for k in range(1, SCI_TOP)] + [f'{SCI_TOP}+'])
    ax.yaxis.set_major_locator(MaxNLocator(4))
    ax.tick_params(axis='y', pad=1.5)
    ax.set_xlabel(WR_XLABEL.get(attr, 'Authors on the paper' if side == 'paper' else 'Inventors on the patent'), labelpad=1.5)
    if first:
        ax.set_ylabel(f'{who}: mean improbability\n(SD, centred within the cell)', color=colr, linespacing=1.1)
    if side == 'paper':
        ax.set_title(WR_TITLE[attr], fontsize=TYPE['title'], fontweight='bold', loc='left', pad=2)
    open_axes(ax, grid='y')


def draw_key(c, brackets=True):
    """The key above panels A-F."""
    mm = mm_canvas(c)
    W, H = size_mm(c)
    for k, (colr, ls, face, lab) in enumerate(((PAPER, '-', PAPER, 'papers'), (PATENT, '-', PATENT, 'patents'), (INK, DASH, 'white', 'PPP documents'))):
        x0 = 14.5 + k * 24
        mm.plot([x0, x0 + 6], [H / 2, H / 2], color=colr, lw=LW['data'], ls=ls)
        mm.plot([x0 + 3], [H / 2], marker='o', ms=MS['small'], mfc=face, mec=colr, mew=.5, lw=0)
        mm.text(x0 + 7.2, H / 2, lab, ha='left', va='center', fontsize=TYPE['small'])
    note = "A, C, D, F: the team's size held fixed" + ('; brackets: ' if brackets else '')
    mm.text(87, H / 2, note, ha='left', va='center', fontsize=TYPE['small'], color=GRAY)
    if not brackets:                                # the SI's finer bins carry no brackets
        return
    x1 = 87 + text_width_mm(c, note, TYPE['small']) + .6
    for k, (mk, colr, lab) in enumerate((('^', UP, 'higher'), ('v', DOWN, 'lower'))):
        mm.plot([x1 + 1.2], [H / 2], marker=mk, ms=2.6, color=colr, lw=0)
        mm.text(x1 + 2.6, H / 2, lab, ha='left', va='center', fontsize=TYPE['small'], color=GRAY)
        x1 += 2.6 + text_width_mm(c, lab, TYPE['small']) + 2.4


def _set_teams(teams, team_contrasts):
    """The tables of panels A-F."""
    global TEAMS, TEAM_CONTRASTS
    TEAMS = teams.assign(population=teams.population.map(POPULATION_CODE)).rename(columns={'domain': 'side', 'bin': 'x'})
    TEAM_CONTRASTS = (team_contrasts.assign(population=team_contrasts.population.map(POPULATION_CODE), term=team_contrasts.contrast.map(CONTRAST_CODE))
                      .rename(columns={'domain': 'side', 'estimate': 'b'}))


def _set_stages(stage_shares, age_shift, stage_tests):
    """The tables of panels G and H, by domain."""
    global STAGE_SHARES, AGE_SHIFT, STAGE_TESTS
    STAGE_SHARES = {d: g.pivot(index='improbability_decile', columns='career_stage', values='share_percent') for d, g in stage_shares.groupby('domain')}
    AGE_SHIFT = {d: g.set_index('career_age').difference_points.sort_index() for d, g in age_shift.groupby('domain')}
    STAGE_TESTS = {d: {k: g.set_index('outcome').loc[name] for k, name in STAGE_OUTCOME.items()} for d, g in stage_tests.groupby('domain')}


def _set_examiner(examiner, examiner_share, examiner_slopes):
    """The tables of panel I."""
    global EXAMINER, EXAMINER_BY_TYPE, EXAMINER_SHARE, EXAMINER_SLOPES
    by_decile = examiner.rename(columns={'improbability_decile': 'decile'})
    EXAMINER = by_decile[by_decile.citation_type.eq('all types')]
    typed = by_decile[by_decile.citation_type.ne('all types')]
    EXAMINER_BY_TYPE = typed.assign(type=typed.citation_type.map(TYPE_CODE))
    EXAMINER_SHARE = examiner_share.rename(columns={'improbability_decile': 'decile', 'share_percent': 'share_cw', 'se': 'se_cw'})
    figure_rows = examiner_slopes[examiner_slopes.filing_years.eq('2001-2020') & examiner_slopes.citation_type.eq('all types')]
    EXAMINER_SLOPES = figure_rows.rename(columns={'estimate': 'b'})


def _draw_a_to_f(fig, top=0.0):
    """The key and panels A-F, `top` mm from the top of the figure."""
    draw_key(cell(fig, 0, top, FULL_WIDTH, WR_TOP), brackets=False)
    letters = iter('ABCDEF')
    for i, side in enumerate(('paper', 'patent')):
        for j, attr in enumerate(WR_COLS):
            c = cell(fig, WR_X[j], top + WR_TOP + WR_ROW_H * i, WR_W[j], WR_ROW_H)
            draw_team_panel(c, side, attr, j == 0)
            letter(c, next(letters))


def _draw_stage(fig, side, name, x=0.0, y=0.0, height=LOWER_ROW_H):
    """Panel G (papers) or H (patents), `height` mm high."""
    c = cell(fig, x, y, 60, height)
    draw_stage_panel(c, STAGE_SHARES[side], AGE_SHIFT[side], STAGE_TESTS[side], f'Focal {side} improbability decile', side)
    letter(c, name.upper())


def _draw_examiner(fig, x=0.0, y=0.0, height=LOWER_ROW_H):
    """Panel I, `height` mm high."""
    c = cell(fig, x, y, 60, height)
    draw_i(c)
    letter(c, 'I')


def panels_a_to_f(teams, team_contrasts):
    """Panels A-F alone: mean improbability by career age, team size and scientist-inventors (papers above, patents below)."""
    _set_teams(teams, team_contrasts)
    print_style()
    fig = canvas(FULL_WIDTH, WR_TOP + 2 * WR_ROW_H)
    _draw_a_to_f(fig)
    return fig


def panel_g(stage_shares, age_shift, stage_tests):
    """Panel G alone: the career stage of the teams citing papers, by the cited paper's improbability decile."""
    _set_stages(stage_shares, age_shift, stage_tests)
    print_style()
    fig = canvas(60, LOWER_ROW_H)
    _draw_stage(fig, 'paper', 'g')
    return fig


def panel_h(stage_shares, age_shift, stage_tests):
    """Panel H alone: the same for the teams citing patents."""
    _set_stages(stage_shares, age_shift, stage_tests)
    print_style()
    fig = canvas(60, LOWER_ROW_H)
    _draw_stage(fig, 'patent', 'h')
    return fig


def panel_i(examiner, examiner_share, examiner_slopes):
    """Panel I alone: examiner-added citations per patent by improbability decile and group of patents."""
    _set_examiner(examiner, examiner_share, examiner_slopes)
    print_style()
    fig = canvas(60, LOWER_ROW_H)
    _draw_examiner(fig)
    return fig


def draw(teams, team_contrasts, stage_shares, age_shift, stage_tests, examiner, examiner_share, examiner_slopes):
    """Figure 4 from the tables of data/figure4. Returns the figure (180 x 173 mm)."""
    _set_teams(teams, team_contrasts)
    _set_stages(stage_shares, age_shift, stage_tests)
    _set_examiner(examiner, examiner_share, examiner_slopes)
    print_style()
    fig = canvas(FULL_WIDTH, WR_TOP + 2 * WR_ROW_H + WR_GAP + PRINTED_ROW_H)
    _draw_a_to_f(fig)
    y = WR_TOP + 2 * WR_ROW_H + WR_GAP
    _draw_stage(fig, 'paper', 'g', 0, y, PRINTED_ROW_H)
    _draw_stage(fig, 'patent', 'h', 60, y, PRINTED_ROW_H)
    _draw_examiner(fig, 120, y, PRINTED_ROW_H)
    return fig
