"""Supplementary sections S5.7 to S5.9: which words and terms are unfamiliar.

S5.7 asks what kinds of words lie in each quadrant of Figure 2k and why the word panels draw single-piece words; S5.8
shows five patent-paper pairs word by word, and the documents that cite them as citation trees; S5.9 follows scientific and
technical terms through the years.

Each public function takes the tables of `data/si/s05_words_and_terms` and returns a figure:

    word_kinds(kinds)                          word_pieces(by_pieces, quadrants)     word_kind_frequent(frequent, rules)
    pair_words(pair, pairs, words, shared)     words_of_the_pairs(rates, summary)    example_trees(nodes, links, documents)
    terms_through_time(yearly, corpus_years)   term_levels(top_terms, standing)      term_changes(changes)

`example_tree_table(nodes, links)` counts the citation trees of the pairs, and `crossing_table(crossings)` builds the table of
the years in which a term became probable.
"""
import math

import matplotlib
import matplotlib.colors
import matplotlib.patches
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MaxNLocator, NullLocator

from . import style
from .citation_tree import DESCENT, FOCAL_COLOR, TREE_COLOR, draw_tree, generations, summary, tree_of
from .stats import stars

# the tables the drawing code reads (set by the functions at the end of the module)
KINDS_SUM_SCORE = KINDS_MAX_SCORE = BY_PIECES = QUADRANTS = FREQUENT_WORDS = KIND_RULES = None
PAIRS = WORDS = SHARED_WORDS = None
YEARLY = SERIES_YEARS = STANDING = TOP_TERMS = CHANGES = PERIODS = None

# S5.7: two large panels
SIZE = dict(label=18, legend=12, tick=12, note=12, inset=11)        # type sizes of the large panels (points)
PANEL_GRID = '#eeeeee'
QUADRANT_CODE = {'probable in papers only': 'patents', 'probable in neither': 'both', 'probable in both': 'neither',
                 'probable in patents only': 'papers'}           # the drawing code names a quadrant by where the word is improbable
QUADRANT_LABEL = {'patents': 'Probable in papers only', 'both': 'Probable in neither', 'papers': 'Probable in patents only',
                  'neither': 'Probable in both'}                 # the quadrants' names in the figure of the pairs' words

# S5.8: the pair figures are composed in millimetres at the printed size
TYPE = dict(letter=9, title=7.5, label=7, tick=6.5, legend=6.5, annot=6.5, small=6)
LW = dict(data=1.1, thin=0.7, bold=1.6, axis=0.5, ref=0.6, grid=0.35, err=0.7, stem=0.55)
OUTLINE_Z = 2.0                                                      # a word is outlined when its surprisal is 2 SD above its abstract's mean
# S5.8: the citation trees of the pairs
ROOT_SPAN = 12                                                       # a tree's references older than this many years before its document are drawn at that depth
RASTER_OVER = 4000                                                   # a tree's thin lines are drawn as a picture when there are more of them

# S5.9
MUTED = '#52514e'


def _plain_style(size):
    """The plain settings of the figures of S5.8 and S5.9: Helvetica (Nimbus Sans TT), no top and right spines."""
    style.register_fonts()
    matplotlib.rcdefaults()
    matplotlib.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'],
        'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
        'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
        'font.size': size, 'axes.titlesize': size + 1, 'axes.labelsize': size, 'axes.edgecolor': style.INK,
        'axes.labelcolor': style.INK, 'axes.spines.top': False, 'axes.spines.right': False, 'xtick.color': style.INK,
        'ytick.color': style.INK, 'legend.frameon': False, 'figure.dpi': 110, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
        'pdf.fonttype': 42, 'ps.fonttype': 42})


def large_panel_style():
    """Settings of the two large panels of S5.7: 18-point labels, 12-point ticks and legends, figures saved trimmed."""
    style.register_fonts()
    matplotlib.rcdefaults()
    matplotlib.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': ['Nimbus Sans TT', 'DejaVu Sans'], 'axes.labelsize': SIZE['label'],
        'mathtext.fontset': 'custom', 'mathtext.rm': 'Nimbus Sans TT', 'mathtext.it': 'Nimbus Sans TT:italic',
        'mathtext.bf': 'Nimbus Sans TT:bold', 'mathtext.cal': 'Nimbus Sans TT',
        'legend.fontsize': SIZE['legend'], 'xtick.labelsize': SIZE['tick'], 'ytick.labelsize': SIZE['tick'],
        'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'ps.fonttype': 42,
        'figure.facecolor': 'white', 'savefig.facecolor': 'white', 'savefig.bbox': 'tight', 'savefig.dpi': 300})


def pair_style():
    """Settings of the pair figures of S5.8: the type and line scale of Figure 2, saved at the printed size."""
    _plain_style(11)
    matplotlib.rcParams.update({
        'font.size': TYPE['tick'], 'axes.labelsize': TYPE['label'], 'axes.titlesize': TYPE['title'], 'xtick.labelsize': TYPE['tick'],
        'ytick.labelsize': TYPE['tick'], 'legend.fontsize': TYPE['legend'], 'axes.linewidth': LW['axis'], 'text.color': style.INK,
        'xtick.major.width': LW['axis'], 'ytick.major.width': LW['axis'], 'xtick.major.size': 2.2, 'ytick.major.size': 2.2,
        'xtick.major.pad': 1.5, 'ytick.major.pad': 1.5, 'axes.labelpad': 2.0, 'lines.linewidth': LW['data'],
        'legend.handlelength': 1.4, 'legend.handletextpad': .5, 'legend.labelspacing': .35, 'legend.borderaxespad': .3,
        'grid.color': style.GRID, 'grid.linewidth': LW['grid'], 'mathtext.default': 'regular', 'axes.unicode_minus': True,
        'savefig.bbox': 'standard', 'figure.dpi': 110, 'figure.facecolor': 'white'})


def tree_style():
    """Settings of the figure of the citation trees: 7-point type, saved at the printed size; the dense lines of a tree are
    drawn as pictures inside the figure, at 350 dots per inch."""
    _plain_style(7)
    matplotlib.rcParams.update({'savefig.bbox': 'standard', 'savefig.dpi': 350})


def term_style():
    """Settings of the term figures of S5.9: 7- to 8-point type at the printed width, figures saved trimmed."""
    _plain_style(8)
    matplotlib.rcParams.update({'axes.titlesize': 8, 'axes.labelsize': 7.5, 'xtick.labelsize': 7, 'ytick.labelsize': 7, 'legend.fontsize': 7,
                                'axes.linewidth': .6, 'xtick.major.width': .6, 'ytick.major.width': .6, 'xtick.major.size': 2.5,
                                'ytick.major.size': 2.5})


# --- S5.7: the kinds of words and the pieces ----------------------------------------------------------------------------


KIND_ROWS = [('concept / knowledge', 'Concept / knowledge'), ('technical function word', 'Technical function words'), ('action verb', 'Action verbs'),
             ('device / structure', 'Device / structure'), ('other', 'Other words'), ('every single-piece word', 'Every word')]
QUADRANT_COLUMNS = [('patents', 'Probable in\npapers only'), ('both', 'Probable\nin neither'), ('neither', 'Probable\nin both'),
             ('papers', 'Probable in\npatents only')]


def quiet_axes(ax):
    """No top and right spines."""
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)


def kinds_heatmap(ax, S, title):
    S = S.set_index('category')
    share = np.array([[100 * S.loc[c, f'share_{q}'] for q, _ in QUADRANT_COLUMNS] for c, _ in KIND_ROWS])
    diff = share - share[-1]
    lim = max(5., np.ceil(np.abs(diff).max() / 5) * 5)
    im = ax.imshow(diff, cmap='BrBG', vmin=-lim, vmax=lim, aspect='auto')
    for i, (c, _) in enumerate(KIND_ROWS):
        for j in range(len(QUADRANT_COLUMNS)):
            ax.text(j, i, f'{share[i, j]:.1f}%', ha='center', va='center', fontsize=SIZE['legend'], fontweight='bold' if abs(diff[i, j]) >= 5 else 'normal', color=style.INK)
        lr, p_ = S.loc[c, 'median_log2_rate_ratio'], S.loc[c].get('mannwhitney_p_vs_other_words', np.nan)
        st_ = '' if p_ != p_ else (stars(p_) or ' n.s.')
        ax.text(len(QUADRANT_COLUMNS) - .35, i, f'{lr:+.2f}{st_}'.replace('-', '−'), ha='left', va='center', fontsize=SIZE['legend'], color=style.INK)
    ax.text(len(QUADRANT_COLUMNS) - .35, -.75, 'median log2\n(paper / patent rate)', ha='left', va='bottom', fontsize=SIZE['legend'] - 2, color=style.GRAY)
    ax.set_xticks(range(len(QUADRANT_COLUMNS)), [l for _, l in QUADRANT_COLUMNS], fontsize=SIZE['legend'] - 1); ax.xaxis.tick_top()
    ax.set_yticks(range(len(KIND_ROWS)), [f"{l} ({int(S.loc[c, 'words']):,})" for c, l in KIND_ROWS], fontsize=SIZE['legend'])
    ax.axhline(len(KIND_ROWS) - 1.5, color='white', lw=3); ax.tick_params(length=0)
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_title(title, loc='left', fontsize=SIZE['label'] - 2, fontweight='bold', pad=48)
    return im


def draw_word_kinds(fig):
    a, b = fig.subplots(1, 2, gridspec_kw={'wspace': .95})
    kinds_heatmap(a, KINDS_SUM_SCORE, 'SUM of the WordPiece NLLs (main)')
    im = kinds_heatmap(b, KINDS_MAX_SCORE, 'MAX over the pieces')
    cb = fig.colorbar(im, ax=[a, b], orientation='horizontal', fraction=.05, pad=.06, aspect=60)
    cb.set_label("difference from every word's share (percentage points)", fontsize=SIZE['legend'] - 1)


def draw_word_pieces(fig):
    a, b = fig.subplots(1, 2, gridspec_kw={'wspace': .45, 'width_ratios': [1.2, 1]})
    P = BY_PIECES
    x = np.arange(len(P))
    a.bar(x - .2, 100 * P.median_rate_pap, .38, color=style.PAPER, label='papers')
    a.bar(x + .2, 100 * P.median_rate_pat, .38, color=style.PATENT, label='patents')
    for xi, r in zip(x, P.itertuples()):
        a.text(xi, 100 * max(r.median_rate_pap, r.median_rate_pat) * 1.25, f'ρ {r.rho_sum:.2f}\n{r.words:,} words', ha='center', va='bottom',
               fontsize=SIZE['note'] - 2, color=style.INK)
    a.set_yscale('log'); a.set_ylim(.08, 100)
    a.set_xticks(x, P.pieces.astype(str)); a.set_xlabel('WordPiece pieces per word')
    a.set_ylabel('Median improbable-use rate (%)'); a.legend(frameon=False, loc='upper right')
    a.grid(axis='y', color=PANEL_GRID); quiet_axes(a)
    order = ['patents', 'both', 'neither', 'papers']
    Q = QUADRANTS.reindex(index=order, columns=order).fillna(0)
    b.imshow(Q.to_numpy(), cmap='Greys', vmin=0, vmax=Q.to_numpy().max() * 1.4)
    for i in range(4):
        for j in range(4):
            b.text(j, i, f'{int(Q.iat[i, j]):,}', ha='center', va='center', fontsize=SIZE['legend'], color=style.INK)
    conv_ = {'patents': 'papers\nonly', 'both': 'neither', 'neither': 'both', 'papers': 'patents\nonly'}
    b.set_xticks(range(4), [conv_[q] for q in order]); b.set_yticks(range(4), [conv_[q] for q in order])
    b.set_xlabel('probable in ... under MAX'); b.set_ylabel('probable in ... under SUM (main)')
    b.set_title(f'{100 * np.trace(Q.to_numpy()) / Q.to_numpy().sum():.1f}% of the single-piece words keep their quadrant', loc='left',
                fontsize=SIZE['legend'] + 1)
    for sp in b.spines.values():
        sp.set_visible(False)


KIND_PANELS = [('concept / knowledge', 'Concept / knowledge'), ('technical function word', 'Technical function words'),
               ('action verb', 'Action verbs'), ('device / structure', 'Device / structure')]


def draw_word_kind_frequent(fig):
    """Each named kind's 15 most frequent single-piece words (the mean of the two corpora's uses per million words), their
    uses per million words in papers (rose) and patents (blue), log scale; the panels in the order of SI_Figure2_word_kinds."""
    axes = fig.subplots(2, 2, gridspec_kw={'wspace': .55, 'hspace': .32})
    lo, hi = 1.0, 10 ** np.ceil(np.log10(FREQUENT_WORDS[['per_million_pap', 'per_million_pat']].to_numpy().max()))
    for ax, (k, name), let in zip(axes.flat, KIND_PANELS, 'ABCD'):
        d = FREQUENT_WORDS[FREQUENT_WORDS.kind.eq(k)].sort_values('rank')
        y = np.arange(len(d))[::-1]
        ax.barh(y + .2, d.per_million_pap.clip(lower=lo) - lo, left=lo, height=.38, color=style.PAPER, lw=0, label='papers')
        ax.barh(y - .2, d.per_million_pat.clip(lower=lo) - lo, left=lo, height=.38, color=style.PATENT, lw=0, label='patents')
        ax.set_xscale('log'); ax.set_xlim(lo, hi)
        ax.set_yticks(y, d.word, fontsize=SIZE['tick']); ax.set_ylim(-.7, len(d) - .3)
        ax.tick_params(axis='y', length=0)
        ax.set_xlabel('Uses per million words (log scale)', fontsize=SIZE['label'] - 4)
        ax.grid(axis='x', color=PANEL_GRID); ax.set_axisbelow(True); quiet_axes(ax)
        words = int(KIND_RULES.set_index('kind').words[k])
        ax.set_title(f'$\\bf{{{let}}}$  {name} ({words:,} words)', loc='left', fontsize=SIZE['label'] - 2)
        if let == 'A':
            ax.legend(frameon=False, loc='lower right', fontsize=SIZE['legend'])


# --- S5.8: a pair, word by word -----------------------------------------------------------------------------------------


# geometry (mm)
COLS = {'paper': (5.0, 88.0), 'patent': (94.0, 177.5)}      # the two columns
RULE_X = 91.0                                               # the rule between them
WORD_PT, H_MAX = (7.0, 6.5, 6.0), 192.0
Z0, ZTOP, DEPTH = 0.0, 3.5, .8                              # the shade: none at z <= 0, full at z = 3.5
BOX_PAD, BOX_GAP = .3, .32
TAG_PITCH, HEAD_PITCH, META_PITCH = 3.9, 3.5, 3.05
STEM_H, STEM_FOOT, STEM_LEFT, STEM_RIGHT = 28.0, 8.6, 6.5, 7.0   # b: the axes, the room under it, left of it and right of it (the 'z = 2' label)
SHARED_GAP, SHARED_H, SHARED_ANGLE = 7.0, 18.0, 35             # c: the room above the axes, the axes, the angle of the words under it
CLOSING = set('.,;:)]}%?!-')                                   # a closing mark or a hyphen stays on the line of the word before it
K_DIRS = {'left': (-1, 0), 'right': (1, 0), 'up': (0, 1), 'down': (0, -1),
          'up-left': (-.75, .75), 'up-right': (.75, .75), 'down-left': (-.75, -.75), 'down-right': (.75, -.75)}
SECTION_NAME = {'A': 'Human necessities', 'B': 'Operations; transport', 'C': 'Chemistry; metallurgy', 'D': 'Textiles; paper',
                'E': 'Fixed constructions', 'F': 'Mechanical engineering', 'G': 'Physics', 'H': 'Electricity', 'Y': 'Cross-sectional'}


def shade(colr, a):
    """The colour mixed with white: a = 0 white, a = 1 the colour."""
    return tuple(np.asarray(matplotlib.colors.to_rgb(colr)) * a + (1 - a))


def signed(v, digits=2):
    """A signed number with a typographic minus."""
    return f'{v:+.{digits}f}'.replace('-', '−')


def depth(z):
    return float(np.clip((z - Z0) / (ZTOP - Z0), 0, 1))


def box_metrics(size):
    """Ascent, descent and line pitch (mm) of the word boxes at a type size."""
    em = size / 72 * 25.4
    up, down = .74 * em + .3, .22 * em + .3
    return up, down, up + down + 1.45


def box_width(c, text, size, outline=False, weight='normal', pad=BOX_PAD):
    return style.text_width_mm(c, text, size, weight) + 2 * (pad + (.15 if outline else 0))


def draw_box(c, mm, x, y, text, size, face=None, outline=False, weight='normal', pad=BOX_PAD, width=None):
    """A word in its box (baseline y): shaded by `face`, outlined when `outline`."""
    up, down, _ = box_metrics(size)
    w = box_width(c, text, size, outline, weight, pad) if width is None else width
    if face is not None or outline:
        mm.add_patch(matplotlib.patches.FancyBboxPatch((x, y - down), w, up + down, boxstyle='round,pad=0,rounding_size=.35', zorder=1,
                                                       fc='white' if face is None else face, ec=style.INK if outline else 'none',
                                                       lw=.8 if outline else 0))
    mm.text(x + w / 2, y, text, ha='center', va='baseline', fontsize=size, fontweight=weight, color=style.INK, zorder=2)
    return w


def set_words(c, W, x0, x1, size):
    """The words of one abstract set in lines between x0 and x1 at `size` pt: (word, z, outlined, weight, line, x, width)."""
    out, x, line = [], x0, 0
    for word, z, spike in W[['word', 'z', 'outlined']].itertuples(index=False):
        weight = 'bold' if spike else 'normal'
        w = box_width(c, word, size, spike, weight)
        if x + w > x1 and x > x0 and not (word in CLOSING and x + w <= x1 + 2.0):
            x, line = x0, line + 1
        out.append((word, z, spike, weight, line, x, w))
        x += w + BOX_GAP
    return out, line + 1


def wrap_text(c, text, size, weight, width, max_lines):
    """A text broken into at most max_lines lines no wider than `width` mm (an ellipsis where it is cut)."""
    lines, cur = [], ''
    for word in str(text).split():
        trial = (cur + ' ' + word).strip()
        if style.text_width_mm(c, trial, size, weight) <= width or not cur:
            cur = trial
        else:
            lines.append(cur); cur = word
    lines.append(cur)
    if len(lines) > max_lines:
        last = ' '.join(lines[max_lines - 1:])
        while last and style.text_width_mm(c, last + '…', size, weight) > width:
            last = last[:-1].rstrip()
        lines = lines[:max_lines - 1] + [last + '…']
    return lines


def header_lines(c, r, side):
    """The header of one column: the title (bold, at most two lines) and two lines on the document and its scores."""
    width = COLS[side][1] - COLS[side][0]
    pct = lambda v: '>99.9' if v > .9995 else f'{100 * v:.1f}'
    has = lambda s_: isinstance(s_, str) and bool(s_.strip())
    if side == 'paper':
        where = f'{r.journal} ({r.pub_year})' if has(r.journal) else f'published {r.pub_year}'
        title = r.paper_title if has(r.paper_title) else where
        meta = [' · '.join([s_ for s_ in (where, r.field, r.paper_id) if has(s_)]),
                f'Improbability {signed(r.paper_da)} (decile {r.paper_dec}) · five-year citation percentile {pct(r.paper_c5)}']
    else:
        number = f'US {int(r.patent_id):,}'
        title = r.patent_title if has(r.patent_title) else number
        section = f'CPC {r.cpc_section} ({SECTION_NAME[r.cpc_section]})' if r.cpc_section in SECTION_NAME else None
        meta = [' · '.join([s_ for s_ in (number, r.assignee, f'filed {r.filing_year}', section) if has(s_)]),
                f'Improbability {signed(r.patent_da)} (decile {r.patent_dec}) · five-year citation percentile {pct(r.patent_c5)}']
    lines = [(t, TYPE['title'], 'bold', HEAD_PITCH) for t in wrap_text(c, title, TYPE['title'], 'bold', width, 2)]
    for m in meta:
        lines += [(t, TYPE['annot'], 'normal', META_PITCH) for t in wrap_text(c, m, TYPE['annot'], 'normal', width, 2)]
    return lines


def place_labels(ax, items, avoid=(), radii=(.8, 1.7, 2.8, 4.2, 5.8, 7.8, 10.2, 12.8, 15.5), pad=.4, leader_from=1.5, **text_kw):
    """A deterministic greedy point labeller: the most crowded points first; each label takes the first box --
    nearest its point, then in its preferred directions -- inside the axes and clear of the labels placed so far, of the
    boxes in `avoid` and of every other labelled point; a thin leader joins a label set away from its point. items: dicts
    with x, y (data), text, color, prefer (names of K_DIRS)."""
    fig = ax.figure
    r = fig.canvas.get_renderer()
    mm = fig.dpi / 25.4
    ab = ax.get_window_extent(r)
    taken = [a if isinstance(a, matplotlib.transforms.Bbox) else a.get_window_extent(r) for a in avoid]
    pts = np.array([ax.transData.transform((it['x'], it['y'])) for it in items])
    for it in items:
        t = ax.text(0, 0, it['text'], **text_kw)
        bb = t.get_window_extent(r); t.remove()
        it['w'], it['h'] = bb.width, bb.height
    near = (np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1)) < 8 * mm).sum(1)
    hits = lambda b, o: b.x0 - pad * mm < o.x1 and o.x0 - pad * mm < b.x1 and b.y0 - pad * mm < o.y1 and o.y0 - pad * mm < b.y1
    covers = lambda b, p_: b.x0 - .9 * mm < p_[0] < b.x1 + .9 * mm and b.y0 - .9 * mm < p_[1] < b.y1 + .9 * mm
    out = []
    for i in sorted(range(len(items)), key=lambda i: (-near[i], -items[i]['w'], i)):
        it, p = items[i], pts[i]
        w, h = it['w'], it['h']
        best = None
        for k_, rad in enumerate(radii):
            for j_, dname in enumerate(it['prefer']):
                dx, dy = K_DIRS[dname]
                g = rad * mm
                cx = p[0] + (np.sign(dx) * (abs(dx) * g + w / 2) if dx else 0)
                cy = p[1] + (np.sign(dy) * (abs(dy) * g + h / 2) if dy else 0)
                b = matplotlib.transforms.Bbox.from_bounds(cx - w / 2, cy - h / 2, w, h)
                inside = (b.x0 >= ab.x0 + .3 * mm and b.x1 <= ab.x1 - .3 * mm and b.y0 >= ab.y0 + .3 * mm and b.y1 <= ab.y1 - .3 * mm)
                bad = sum(hits(b, o) for o in taken) + sum(covers(b, p_) for m_, p_ in enumerate(pts) if m_ != i)
                key = (not inside, bad, k_, j_)
                if best is None or key < best[0]:
                    best = (key, b, rad)
                if inside and not bad:
                    break
            if best[0][:2] == (False, 0):
                break
        _, b, rad = best
        taken.append(b)
        xd, yd = ax.transData.inverted().transform((b.x0 + w / 2, b.y0 + h / 2))
        out.append(ax.text(xd, yd, it['text'], ha='center', va='center', color=it['color'], zorder=6, **text_kw))
        if rad >= leader_from:
            e = np.array((min(max(p[0], b.x0), b.x1), min(max(p[1], b.y0), b.y1)))
            v = e - p
            p1 = p + v / (np.linalg.norm(v) + 1e-9) * .8 * mm
            (x1, y1), (x2, y2) = ax.transData.inverted().transform(np.array([p1, e]))
            ax.plot([x1, x2], [y1, y2], color=style.GRAY, lw=.4, zorder=4, solid_capstyle='butt')
    return out


def pair_layout(pair):
    """The sizes of a pair's figure: the headers, the words set at the largest size for which the figure is no taller than
    H_MAX, and the heights of its parts (mm)."""
    r = PAIRS.loc[pair]
    c = style.canvas(style.FULL_WIDTH, 40)
    try:
        heads = {side: header_lines(c, r, side) for side in COLS}
        head_h = TAG_PITCH + max(sum(p for _, _, _, p in h) for h in heads.values()) + 1.6
        shared = SHARED_WORDS.word[SHARED_WORDS.pair == pair]
        n_shared = len(shared)
        shared_foot = 3.6 + np.sin(np.radians(SHARED_ANGLE)) * max([style.text_width_mm(c, w_, TYPE['tick']) for w_ in shared], default=0) + 1.6
        tail = 5.5 + STEM_H + STEM_FOOT + ((SHARED_GAP + SHARED_H + shared_foot) if n_shared else 0) + .5
        for size in WORD_PT:
            words = {side: set_words(c, WORDS[(WORDS.pair == pair) & (WORDS.side == side)], *COLS[side], size) for side in COLS}
            up, down, pitch = box_metrics(size)
            lines = {side: n for side, (_, n) in words.items()}
            short = min(lines, key=lines.get)                       # the key goes under the shorter abstract
            key_h = 2 * pitch + 1.2
            text_h = max(max(lines.values()) * pitch, lines[short] * pitch + key_h)
            H = head_h + text_h + tail
            if H <= H_MAX:
                break
    finally:
        plt.close(c)
    return dict(heads=heads, head_h=head_h, size=size, words={s: w for s, (w, _) in words.items()}, lines=lines, short=short,
                text_h=text_h, H=H, n_shared=n_shared)


def draw_key(c, mm, x0, y, size):
    """The key of the shades, two lines with baselines y + pitch and y."""
    up, down, pitch = box_metrics(size)
    small = TYPE['small']
    mm.text(x0, y + pitch, "Shade: the word's surprisal (its WordPieces' NLLs summed) as z within its abstract", fontsize=small, va='baseline', color=style.INK)
    x = x0
    for who, colr in (('paper', style.PAPER), ('patent', style.PATENT)):
        mm.text(x, y, who, fontsize=small, va='baseline', color=colr, fontweight='bold')
        x += style.text_width_mm(c, who, small, 'bold') + .9
        for z in (Z0, 1, 2, 3):
            d = depth(z)
            x += draw_box(c, mm, x, y, f'≤{z:g}' if d == 0 else f'{z:g}', small, face=shade(colr, DEPTH * d) if d > 0 else None, pad=.6) + .3
        x += 2.0
    x += draw_box(c, mm, x, y, 'word', small, outline=True, weight='bold') + .8
    mm.text(x, y, f'outlined: z ≥ {OUTLINE_Z:g}', fontsize=small, va='baseline', color=style.INK)


def draw_stems(c, W, side, x0, y0, w, h, ylabel):
    """b: the word surprisal of one abstract in reading order; the outlined words named."""
    colr = style.PAPER if side == 'paper' else style.PATENT
    ax = style.ax_at(c, x0, y0, w, h)
    x, z = W.position.to_numpy() + 1, W.z.to_numpy()
    spike = W.outlined.to_numpy()
    ax.vlines(x[~spike], 0, z[~spike], color=shade(colr, .55), lw=LW['stem'], zorder=2)
    ax.vlines(x[spike], 0, z[spike], color=colr, lw=LW['stem'] + .35, zorder=3)
    ax.plot(x[~spike], z[~spike], 'o', ms=1.3, mfc=shade(colr, .55), mec='none', zorder=2)
    ax.plot(x[spike], z[spike], 'o', ms=2.6, mfc=colr, mec='white', mew=.4, zorder=4)
    ax.axhline(0, color=style.INK, lw=LW['axis'], zorder=1)
    ax.axhline(OUTLINE_Z, color=style.GRAY, lw=LW['ref'], ls=(0, (3, 2)), zorder=1)
    n = len(x)
    ax.set_xlim(0, n + 1); ax.set_ylim(min(-1.2, z.min() - .25), max(5.0, z.max() + 2.6))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    step = next(s_ for s_ in (5, 10, 20, 25, 50, 100, 250, 500) if n / s_ <= 6.5)
    ax.set_xticks([1] + list(range(step, n + 1, step)))
    ax.set_xlabel('Word position in the abstract')
    if ylabel:
        ax.set_ylabel('Word surprisal (z)')
    style.open_axes(ax)
    ax.spines['bottom'].set_visible(False); ax.tick_params(axis='x', length=0)
    ax.text(1.012, OUTLINE_Z, 'z = 2', transform=ax.get_yaxis_transform(), fontsize=TYPE['small'], color=style.GRAY, ha='left', va='center')
    c.canvas.draw()
    # the outlined words are named; a name keeps clear of the other names and of the stems of the outlined words
    half = .3 * c.dpi / 25.4
    stems = []
    for a, b in zip(x[spike], z[spike]):
        (px, py0), (_, py1) = ax.transData.transform((a, 0)), ax.transData.transform((a, b))
        stems.append(matplotlib.transforms.Bbox.from_extents(px - half, py0, px + half, py1))
    items = [dict(x=float(a), y=float(b), text=t, color=style.INK, prefer=('up', 'up-right', 'up-left', 'right', 'left'))
             for a, b, t in zip(x[spike], z[spike], W.word[spike])]
    if items:
        place_labels(ax, items, avoid=stems, fontsize=TYPE['small'], path_effects=[pe.withStroke(linewidth=1.4, foreground='white')])
    return ax


def draw_shared(c, pair, x0, y0, w_full, h):
    """c: the words both abstracts hold, their z in the paper and in the patent."""
    S = SHARED_WORDS[SHARED_WORDS.pair == pair].sort_values(['difference', 'word'], ascending=[False, True]).reset_index(drop=True)
    n = len(S)
    w = min(w_full, 16.0 + 9.2 * n)
    ax = style.ax_at(c, x0, y0, w, h)
    k = np.arange(n)
    ax.vlines(k, S[['z_paper', 'z_patent']].min(axis=1), S[['z_paper', 'z_patent']].max(axis=1), color='#b9b9b9', lw=1.1, zorder=2)
    shift = lambda pt: ax.transData + matplotlib.transforms.ScaledTranslation(pt / 72, 0, c.dpi_scale_trans)
    ax.plot(k, S.z_paper, 'o', ms=3.4, mfc=style.PAPER, mec='white', mew=.5, zorder=4, transform=shift(-1.2))    # 1.2 pt apart, so that equal values show
    ax.plot(k, S.z_patent, 'o', ms=3.4, mfc=style.PATENT, mec='white', mew=.5, zorder=3, transform=shift(1.2))
    ax.axhline(0, color=style.INK, lw=LW['axis'], zorder=1)
    ax.axhline(OUTLINE_Z, color=style.GRAY, lw=LW['ref'], ls=(0, (3, 2)), zorder=1)
    lo, hi = float(min(S.z_paper.min(), S.z_patent.min())), float(max(S.z_paper.max(), S.z_patent.max()))
    ax.set_xlim(-.7, n - .3); ax.set_ylim(min(-1.2, lo - .3), max(2.6, hi + .5))
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
    ax.set_xticks(k); ax.set_xticklabels(S.word, rotation=SHARED_ANGLE, ha='right', rotation_mode='anchor')
    ax.tick_params(axis='x', length=0, pad=2.5)
    ax.set_ylabel('Word surprisal (z)')
    style.open_axes(ax)
    ax.spines['bottom'].set_visible(False)
    return ax, n


def shared_header(c, mm, x, y, n):
    """The line over c: what the panel holds and the key of its two marks."""
    title = f"Words in both abstracts ({n})"
    mm.text(x, y, title, fontsize=TYPE['label'], fontweight='bold', va='baseline', color=style.INK)
    x += style.text_width_mm(c, title, TYPE['label'], 'bold') + 5.0
    for label, colr in (('in the paper', style.PAPER), ('in the patent', style.PATENT)):
        mm.plot([x], [y + .85], 'o', ms=3.4, mfc=colr, mec='white', mew=.5)
        mm.text(x + 1.6, y, label, fontsize=TYPE['legend'], va='baseline', color=style.INK)
        x += 1.6 + style.text_width_mm(c, label, TYPE['legend']) + 4.0
    mm.text(x + 1.0, y, 'ordered by the difference, paper − patent', fontsize=TYPE['legend'], va='baseline', color=style.GRAY)


def draw_pair(pair):
    """The figure of one pair: a the two abstracts, b the stem plots, c the shared words."""
    L = pair_layout(pair)
    W_, H_ = style.FULL_WIDTH, L['H']
    c = style.canvas(W_, H_)
    mm = style.mm_canvas(c, zorder=1)
    size = L['size']
    up, down, pitch = box_metrics(size)
    # a: the headers
    c.text(0, 1, 'A', fontsize=TYPE['letter'], fontweight='bold', ha='left', va='top')
    for side, (x0, x1) in COLS.items():
        colr = style.PAPER if side == 'paper' else style.PATENT
        y = H_ - 2.9
        mm.plot([x0 + 1.0], [y + .95], 'o', ms=4.2, mfc=colr, mec='none')
        mm.text(x0 + 3.0, y, 'Paper' if side == 'paper' else 'Patent', fontsize=TYPE['title'], fontweight='bold', va='baseline', color=style.INK)
        y -= TAG_PITCH
        for text_, pt, weight, step in L['heads'][side]:
            mm.text(x0, y, text_, fontsize=pt, fontweight=weight, va='baseline', color=style.INK)
            y -= step
    # a: the abstracts
    text_top = H_ - L['head_h']
    for side in COLS:
        colr = style.PAPER if side == 'paper' else style.PATENT
        for word, z, spike, weight, line, x, w in L['words'][side]:
            d = depth(z)
            draw_box(c, mm, x, text_top - up - line * pitch, word, size, face=shade(colr, DEPTH * d) if d > 0 else None, outline=spike,
                     weight=weight, width=w)
    text_bottom = text_top - L['text_h']
    mm.plot([RULE_X] * 2, [text_bottom + .6, H_ - 1.0], color=style.INK, lw=LW['axis'], solid_capstyle='butt')
    draw_key(c, mm, COLS[L['short']][0], text_bottom + down + .4, size)
    # b: the stems
    stem_y = text_bottom - 5.5 - STEM_H
    c.text(0, (text_bottom - 1.6) / H_, 'B', fontsize=TYPE['letter'], fontweight='bold', ha='left', va='top')
    for side, (x0, x1) in COLS.items():
        draw_stems(c, WORDS[(WORDS.pair == pair) & (WORDS.side == side)], side, x0 + STEM_LEFT, stem_y, x1 - x0 - STEM_LEFT - STEM_RIGHT, STEM_H,
                   ylabel=side == 'paper')
    # c: the shared words
    if L['n_shared']:
        shared_top = stem_y - STEM_FOOT - SHARED_GAP
        c.text(0, (shared_top + 4.6) / H_, 'C', fontsize=TYPE['letter'], fontweight='bold', ha='left', va='top')
        _, n = draw_shared(c, pair, COLS['paper'][0] + STEM_LEFT, shared_top - SHARED_H, COLS['patent'][1] - COLS['paper'][0] - STEM_LEFT, SHARED_H)
        shared_header(c, mm, COLS['paper'][0] + STEM_LEFT, shared_top + 2.2, n)
    return c, L


# --- S5.9: terms through time -------------------------------------------------------------------------------------------


def draw_terms(terms):
    '''One panel per term: the smoothed standing by year in papers (rose) and patents (blue) with its 95% interval; under it the
    term's uses per million words (logarithmic). The line at 0 is the median term of the same piece count in that corpus and year.
    A line joins consecutive years only; open markers are the paper points that are not reliable.'''
    ncol = 4
    nrow = math.ceil(len(terms) / ncol)
    height = 12 + 37 * nrow
    fig = plt.figure(figsize=(180 * style.MM, height * style.MM))
    outer = fig.add_gridspec(nrow, ncol, left=.07, right=.99, top=1 - 9 / height, bottom=7 / height, hspace=.36, wspace=.27)
    S = YEARLY[YEARLY.term.isin(terms)]
    lim = min(2.5, float(np.ceil(np.nanmax(np.abs(S.standing.to_numpy())) * 2) / 2) + .5)
    for i, term in enumerate(terms):
        inner = outer[i // ncol, i % ncol].subgridspec(2, 1, height_ratios=[3.2, 1], hspace=.12)
        ax, fx = fig.add_subplot(inner[0]), fig.add_subplot(inner[1])
        for corpus, colr in (('paper', style.PAPER), ('patent', style.PATENT)):
            every = S[S.term.eq(term) & S.corpus.eq(corpus)].sort_values('year')
            g, weak = every[every.reliable], every[~every.reliable]
            ax.plot(weak.year, weak.standing, ls='', marker='o', ms=2.4, mfc='white', mec=colr, mew=.6, zorder=3)
            fx.plot(weak.year, weak.per_million, ls='', marker='o', ms=2.0, mfc='white', mec=colr, mew=.5)
            if not len(g):
                continue
            ys = SERIES_YEARS[corpus]
            pos = np.array([ys.index(int(y)) for y in g.year])
            cut = np.flatnonzero((np.diff(pos) != 1) | (np.diff(g.year.to_numpy()) > 2)) + 1     # a missing year breaks the line
            for idx in np.split(np.arange(len(g)), cut):
                rr = g.iloc[idx]
                mk = 'o' if (len(rr) == 1 or corpus == 'paper') else None
                ax.fill_between(rr.year, rr.standing_lo, rr.standing_hi, color=colr, alpha=.16, lw=0, zorder=2)
                ax.plot(rr.year, rr.standing, color=colr, lw=1.3, zorder=3, marker=mk, ms=2.2)
                fx.plot(rr.year, rr.per_million, color=colr, lw=1.0, marker=mk, ms=1.8)
        ax.axhline(0, color=style.INK, lw=.7, zorder=1)
        ax.set_ylim(-lim, lim); ax.set_xlim(1979, 2021)
        ax.set_xticks([1980, 1990, 2000, 2010, 2020]); ax.set_xticklabels([])
        ax.grid(axis='y', color=style.GRID, lw=.5, zorder=0); ax.set_axisbelow(True)
        ax.set_title(term, loc='left', fontweight='bold', fontsize=7.5, pad=2)
        fx.set_yscale('log'); fx.set_xlim(1979, 2021); fx.set_xticks([1980, 1990, 2000, 2010, 2020])
        pm = S[S.term.eq(term)].per_million
        e0, e1 = math.floor(math.log10(pm.min())), math.ceil(math.log10(pm.max()))
        e1 = max(e1, e0 + 1)
        fx.set_ylim(10 ** e0, 10 ** e1)                    # whole decades, labelled at the two ends (and at the middle of an even span)
        fx.set_yticks([10 ** e for e in sorted({e0, e1} | ({(e0 + e1) // 2} if (e1 - e0) % 2 == 0 else set()))])
        fx.yaxis.set_minor_locator(NullLocator()); fx.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:g}'))
        fx.set_xticklabels(['1980', '', '2000', '', '2020'])
        fx.tick_params(axis='y', labelsize=6); fx.grid(axis='y', color=style.GRID, lw=.5); fx.set_axisbelow(True)
        if i % ncol == 0:
            ax.set_ylabel('Standing (z)', fontsize=7); ax.yaxis.set_label_coords(-.25, .5)
            fx.set_ylabel('Per million', fontsize=6.5); fx.yaxis.set_label_coords(-.25, .5)
    handles = [Line2D([], [], color=style.PAPER, lw=1.3, marker='o', ms=2.2, label='papers (publication year)'),
               Line2D([], [], ls='', marker='o', ms=2.4, mfc='white', mec=style.PAPER, mew=.6, label='papers, not reliable'),
               Line2D([], [], color=style.PATENT, lw=1.3, label='patents (filing year)'),
               Line2D([], [], color=style.INK, lw=.7, label='the median term: above it improbable, at or below it probable')]
    fig.legend(handles=handles, loc='upper center', ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(.5, 1.0), columnspacing=1.2, handletextpad=.5)
    return fig


def draw_levels():
    '''Per corpus: the most improbable and the most probable technical words and collocations of 2010-2020, each
    with the 95% interval of its standing; the open marker is the same term's standing in the other corpus, where it passes the floor.'''
    fig, axes = plt.subplots(2, 2, figsize=(180 * style.MM, 178 * style.MM), gridspec_kw=dict(left=.185, right=.985, top=.94, bottom=.06, wspace=.62, hspace=.12))
    other = STANDING.set_index(['kind', 'corpus', 'term']).standing
    for j, corpus in enumerate(('paper', 'patent')):
        colr, oth = (style.PAPER, style.PATENT) if corpus == 'paper' else (style.PATENT, style.PAPER)
        for i, kind in enumerate(('word', 'collocation')):
            ax = axes[i, j]
            t = TOP_TERMS[TOP_TERMS.corpus.eq(corpus) & TOP_TERMS.kind.eq(kind)]
            g = pd.concat([t[t.list.eq('most probable')].sort_values('standing'), t[t.list.eq('most improbable')].sort_values('standing')])
            y = np.arange(len(g)) + np.where(g.list.eq('most improbable'), 1.0, 0.0)
            ax.hlines(y, g.standing_lo, g.standing_hi, color=colr, lw=1.0, alpha=.6, zorder=2)
            ax.plot(g.standing, y, ls='', marker='o', ms=3.6, color=colr, zorder=4)
            o = np.array([other.get((kind, 'patent' if corpus == 'paper' else 'paper', term), np.nan) for term in g.term], float)
            ax.plot(o, y, ls='', marker='o', ms=3.6, mfc='white', mec=oth, mew=.9, zorder=3)
            ax.axvline(0, color=style.INK, lw=.7, zorder=1)
            ax.set_yticks(y); ax.set_yticklabels(g.term, fontsize=6.3)
            lim = float(np.ceil(np.nanmax(np.abs(np.r_[g.standing_lo, g.standing_hi, o])) * 2) / 2)
            ax.set_xlim(-lim, lim); ax.set_ylim(-.8, y.max() + .8)
            ax.grid(axis='x', color=style.GRID, lw=.5, zorder=0); ax.set_axisbelow(True)
            ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
            if i == 0:
                ax.set_title('Papers' if corpus == 'paper' else 'Patents', fontsize=8, fontweight='bold')
            if i == 1:
                ax.set_xlabel('Standing (z) against the median term')
    fig.text(.012, .73, 'Words', rotation=90, va='center', ha='center', fontsize=8, fontweight='bold')
    fig.text(.012, .28, 'Collocations', rotation=90, va='center', ha='center', fontsize=8, fontweight='bold')
    handles = [Line2D([], [], ls='', marker='o', ms=3.6, color=MUTED, label='in this corpus (bar: 95% interval)'),
               Line2D([], [], ls='', marker='o', ms=3.6, mfc='white', mec=MUTED, mew=.9, label='the same term in the other corpus')]
    fig.legend(handles=handles, loc='upper center', ncol=2, frameon=False, fontsize=7, bbox_to_anchor=(.55, 1.0))
    return fig


def draw_movers():
    '''Per corpus (columns) and kind (rows): the terms whose standing changed most, from the early
    period (open) to the late one (filled); above the gap those that became more improbable, below it those that became more probable.'''
    long_run = ' against '.join((PERIODS[0][0], PERIODS[0][2]))
    panels = [('paper', long_run), ('patent', long_run)]
    fig, axes = plt.subplots(2, 2, figsize=(180 * style.MM, 172 * style.MM), gridspec_kw=dict(left=.2, right=.985, top=.925, bottom=.065, wspace=.75, hspace=.11))
    for i, kind in enumerate(('word', 'collocation')):
        K = CHANGES[CHANGES.kind.eq(kind) & CHANGES.comparison.eq(long_run)]
        lim = float(np.ceil(np.abs(K[['standing_early', 'standing_late']].to_numpy()).max() * 2) / 2)
        for j, (corpus, comparison) in enumerate(panels):
            ax, colr = axes[i, j], (style.PAPER if corpus == 'paper' else style.PATENT)
            t = K[K.corpus.eq(corpus) & K.comparison.eq(comparison)]
            g = pd.concat([t[t.direction.eq('towards probable')].sort_values('change'), t[t.direction.eq('towards improbable')].sort_values('change')])
            y = np.arange(len(g)) + np.where(g.direction.eq('towards improbable'), 1.0, 0.0)
            ax.hlines(y, g.standing_early, g.standing_late, color=colr, lw=1.1, alpha=.55, zorder=2)
            ax.plot(g.standing_early, y, ls='', marker='o', ms=3.8, mfc='white', mec=colr, mew=1.0, zorder=3)
            ax.plot(g.standing_late, y, ls='', marker='o', ms=3.8, color=colr, zorder=4)
            ax.axvline(0, color=style.INK, lw=.7, zorder=1)
            ax.set_yticks(y); ax.set_yticklabels(g.term, fontsize=6.3)
            ax.set_xlim(-lim, lim); ax.set_ylim(-.8, (y.max() if len(y) else 0) + .8)
            ax.grid(axis='x', color=style.GRID, lw=.5, zorder=0); ax.set_axisbelow(True)
            ax.tick_params(axis='y', length=0); ax.spines['left'].set_visible(False)
            if i == 0:
                e, l = comparison.split(' against ')
                ax.set_title(f"{'Papers' if corpus == 'paper' else 'Patents'}: {e} to {l}".replace('-', '–'), fontsize=7.5, fontweight='bold', loc='center')
            if i == 1:
                ax.set_xlabel('Standing (z) in the period')
    fig.text(.012, .715, 'Words', rotation=90, va='center', ha='center', fontsize=8, fontweight='bold')
    fig.text(.012, .28, 'Collocations', rotation=90, va='center', ha='center', fontsize=8, fontweight='bold')
    handles = [Line2D([], [], ls='', marker='o', ms=3.8, mfc='white', mec=MUTED, mew=1.0, label='early period'),
               Line2D([], [], ls='', marker='o', ms=3.8, color=MUTED, label='late period'),
               Line2D([], [], color=style.INK, lw=.7, label='the median term of the period')]
    fig.legend(handles=handles, loc='upper center', ncol=3, frameon=False, fontsize=7, bbox_to_anchor=(.55, 1.0))
    return fig


def draw_words_of_the_pairs(rates, summary):
    """Figure 2k's design on the words of the pairs: every word at its improbable-use rate in the pairs' papers (horizontal) and
    patents (vertical), log axes, in the colour of its quadrant; each corpus's median dashed; the named words beside their
    dots, each at the first of twelve places where its name covers no name or dot placed before."""
    one = rates.assign(quadrant=rates.quadrant.map(QUADRANT_CODE)).set_index('word')
    one = one.rename(columns={'improbable_use_rate_papers': 'rate_pap', 'improbable_use_rate_patents': 'rate_pat'})
    med = {'pap': float(summary.median_rate_papers.iloc[0]), 'pat': float(summary.median_rate_patents.iloc[0])}
    rho = float(summary.rank_correlation.iloc[0])
    qcol = {'both': style.INK, 'papers': style.PATENT, 'patents': style.PAPER, 'neither': style.GRAY}       # Figure 2k's colours
    qn = one.quadrant.value_counts().reindex(list(QUADRANT_LABEL)).fillna(0).astype(int)
    named = {q: one[one.quadrant.eq(q) & one.name_rank.gt(0)].sort_values('name_rank').index.tolist() for q in QUADRANT_LABEL}
    low = {s: .8 * float(one.loc[one[f'rate_{s}'] > 0, f'rate_{s}'].min()) for s in ('pap', 'pat')}   # the axis floor
    x = np.maximum(one.rate_pap, low['pap'])
    y = np.maximum(one.rate_pat, low['pat'])
    fig = style.canvas(112, 100)
    ax = style.ax_at(fig, 14.0, 11.0, 112 - 14.0 - 3.0, 100 - 11.0 - 10.0)
    for q, col in qcol.items():
        m = one.quadrant.eq(q).to_numpy()
        ax.scatter(x[m], y[m], s=2.4, color=col, alpha=.25 if col == style.INK else .4, lw=0, rasterized=True, zorder=2)
    ax.set(xscale='log', yscale='log', xlim=(low['pap'] / 1.06, 1.0), ylim=(low['pat'] / 1.06, 1.0),
           xlabel='Improbable-use rate in the pairs\' papers', ylabel='Improbable-use rate in the pairs\' patents')
    ax.axvline(med['pap'], ls=(0, (2.5, 1.6)), lw=LW['ref'], color=style.PAPER, zorder=3)
    ax.axhline(med['pat'], ls=(0, (2.5, 1.6)), lw=LW['ref'], color=style.PATENT, zorder=3)
    for axis, lo, m_, colr in ((ax.xaxis, low['pap'], med['pap'], style.PAPER), (ax.yaxis, low['pat'], med['pat'], style.PATENT)):
        ticks = [v for v in (.001, .01, .1) if v >= lo and abs(np.log10(v / m_)) > .3] + [m_, 1.0]     # no decade next to the median
        axis.set_major_locator(matplotlib.ticker.FixedLocator(sorted(ticks)))
        axis.set_minor_locator(matplotlib.ticker.NullLocator())
        axis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _, m_=m_: f'{100 * v:.1f}%\nmedian' if v == m_ else f'{100 * v:g}%'))
        for t, v in zip(axis.get_ticklabels(), sorted(ticks)):
            if v == m_:
                t.set_color(colr); t.set_fontweight('bold'); t.set_linespacing(1.0)
    style.open_axes(ax)
    halo = [pe.withStroke(linewidth=1.6, foreground='white')]
    qtext = dict(fontsize=TYPE['small'], fontweight='bold', linespacing=1.05, path_effects=halo, zorder=7)
    ax.text(.012, .985, f"{QUADRANT_LABEL['patents']}\n{qn['patents']:,} words", transform=ax.transAxes, ha='left', va='top', color=qcol['patents'], **qtext)
    ax.text(.988, .985, f"{QUADRANT_LABEL['both']}\n{qn['both']:,} words", transform=ax.transAxes, ha='right', va='top', color=qcol['both'], **qtext)
    ax.text(.988, .015, f"{QUADRANT_LABEL['papers']}\n{qn['papers']:,} words", transform=ax.transAxes, ha='right', va='bottom', color=qcol['papers'], **qtext)
    ax.text(.012, .015, f"{QUADRANT_LABEL['neither']}\n{qn['neither']:,} words", transform=ax.transAxes, ha='left', va='bottom', color=qcol['neither'], **qtext)
    ax.text(1.0, 1.015, f'ρ = {rho:.2f}'.replace('-', '−') + f' over {len(one):,} words', transform=ax.transAxes, ha='right', va='bottom',
            fontsize=TYPE['small'], color=style.INK)
    # the named words: each beside its dot, at the first of twelve places where it overlaps no name placed before
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    boxes = [t.get_window_extent(rend) for t in ax.texts]
    offsets = [(5, 0, 'left', 'center'), (-5, 0, 'right', 'center'), (0, 5, 'center', 'bottom'), (0, -5, 'center', 'top'),
               (4, 4, 'left', 'bottom'), (-4, 4, 'right', 'bottom'), (4, -4, 'left', 'top'), (-4, -4, 'right', 'top'),
               (12, 0, 'left', 'center'), (-12, 0, 'right', 'center'), (0, 11, 'center', 'bottom'), (0, -11, 'center', 'top')]
    axbox = ax.get_window_extent(rend)
    spots = {}                                      # the named words' dots, in display units: a name may not cover one
    for q in ('patents', 'papers', 'both', 'neither'):
        for w in named[q]:
            xv, yv = max(one.rate_pap[w], low['pap']), max(one.rate_pat[w], low['pat'])
            ax.scatter([xv], [yv], s=9, color=qcol[q], edgecolors='white', linewidths=.4, zorder=5)
            px, py = ax.transData.transform((xv, yv))
            spots[w] = (xv, yv, matplotlib.transforms.Bbox([[px - 3, py - 3], [px + 3, py + 3]]))
    boxes += [b for *_, b in spots.values()]
    for q in ('patents', 'papers', 'both', 'neither'):
        for w in named[q]:
            xv, yv, own = spots[w]
            placed = None
            for dx, dy, ha, va in offsets:
                t = ax.annotate(w, (xv, yv), xytext=(dx, dy), textcoords='offset points', ha=ha, va=va, fontsize=TYPE['small'],
                                fontweight='bold', color=qcol[q], path_effects=halo, zorder=6)
                t.update_positions(rend)
                bb = t.get_window_extent(rend).expanded(1.04, 1.1)
                inside = axbox.x0 <= bb.x0 and bb.x1 <= axbox.x1 and axbox.y0 <= bb.y0 and bb.y1 <= axbox.y1
                if inside and not any(bb.overlaps(o) for o in boxes if o is not own):
                    placed = t
                    break
                t.remove()
            if placed is None:                      # no free place: the first one
                dx, dy, ha, va = offsets[0]
                placed = ax.annotate(w, (xv, yv), xytext=(dx, dy), textcoords='offset points', ha=ha, va=va, fontsize=TYPE['small'],
                                     fontweight='bold', color=qcol[q], path_effects=halo, zorder=6)
            boxes.append(placed.get_window_extent(rend))
    return fig


def draw_pair_trees(fig, panel, title, trees, heads, x0, y0, width, height, size, last_year):
    """The two citation trees of a pair in a cell of the figure (x0, y0: the cell's lower left corner; all in mm; size: the
    figure's): the paper's and the paired patent's on common scales, each under its head (the document, its improbability
    decile, its citing documents in all and by type, the generations of its longest line of descent). trees: the trees of the
    paper and of the patent, as citation_tree.tree_of gives them; heads: their rows of the table of documents; last_year:
    the last year of a citing document in the trees of the figure (where the search for the common scale starts)."""
    W, H = size
    depth = {side: generations(t[0], t[2])[0] for side, t in trees.items()}
    maxd = max(max(d.values(), default=0) for d in depth.values()) or 1
    reach = {side: 0.24 + 0.86 * max(depth[side].values(), default=0) / maxd for side in trees}          # a tree's half-width in leaf lengths
    reach = {side: max(r, 0.95 if len(trees[side][1]) > 6 else 0.62) for side, r in reach.items()}       # (room for the roots)
    gap, head, foot = 2.0, 22.0, 1.5
    per_leaf = (width - gap - 2.0) / (2 * sum(reach.values()))
    ah = height - head - foot
    widths = {side: 2 * reach[side] * per_leaf for side in trees}
    lefts = {'paper': x0 + 1.0, 'patent': x0 + 1.0 + widths['paper'] + gap}
    years = (min(t[4] for t in trees.values()) - ROOT_SPAN - 2.0, last_year + 4.0)
    for _ in range(3):                                                    # the years the two trees span (a leaf rises above its year)
        scratch, spans = plt.figure(), []
        for side, t in trees.items():
            got = {}
            draw_tree(scratch.add_subplot(), t, side, ah, widths[side], maxd, xlim=(-reach[side], reach[side]), ylim=years, out=got,
                      root_span=ROOT_SPAN, raster_over=RASTER_OVER)
            spans.append((got['bottom'], got['top']))
        plt.close(scratch)
        years = (min(lo for lo, _ in spans) - 0.6, max(hi for _, hi in spans) + 0.3)
    for side, t in trees.items():
        ax = fig.add_axes([lefts[side] / W, (y0 + foot) / H, widths[side] / W, ah / H])
        k = draw_tree(ax, t, side, ah, widths[side], maxd, xlim=(-reach[side], reach[side]), ylim=years, root_span=ROOT_SPAN, raster_over=RASTER_OVER)
        deep = k['deepest_generation']
        hx = x0 + (4.6 if side == 'paper' else 0.5 * width + 3.0)             # the two heads side by side under the pair's name
        lines = [heads.name[side], f'improbability decile {int(heads.improbability_decile[side])}',
                 f"{k['citers']:,} citing {'papers' if side == 'paper' else 'patents'}", f"longest line of descent: {deep} generation{'' if deep == 1 else 's'}"]
        fig.text(hx / W, (y0 + height - 6.4) / H, 'Paper' if side == 'paper' else 'Paired patent', fontsize=6.4, fontweight='bold', color=FOCAL_COLOR[side],
                 va='center', ha='left')
        for i, line in enumerate(lines):
            fig.text(hx / W, (y0 + height - 9.0 - 2.5 * i) / H, line, fontsize=5.8, color=style.INK, va='center', ha='left')
        n = summary(t)                                                    # the citing documents by type (one tied between two counts half for each)
        for i, (kind, count) in enumerate((('F', n['foundation']), ('E', n['extension']), ('G', n['generalization']))):
            fig.text((hx + 13.0 * i) / W, (y0 + height - 19.0) / H, f'{kind} {count:,g}', fontsize=5.8, color=TREE_COLOR[kind], fontweight='bold',
                     va='center', ha='left')
    fig.text((x0 + 0.2) / W, (y0 + height - 2.6) / H, panel, fontsize=9, fontweight='bold', va='center', ha='left')
    fig.text((x0 + 4.6) / W, (y0 + height - 2.6) / H, title, fontsize=7, fontweight='bold', va='center', ha='left')


# --- the tables under the names the drawing code reads ---------------------------------------------------------------

def _set_kinds(kinds):
    global KINDS_SUM_SCORE, KINDS_MAX_SCORE
    wide = kinds.rename(columns={'word_kind': 'category', 'p_against_other_words': 'mannwhitney_p_vs_other_words',
                                 **{f'share_{name.replace(" ", "_")}': f'share_{code}' for name, code in QUADRANT_CODE.items()}})
    KINDS_SUM_SCORE = wide[wide.piece_score == 'sum'].drop(columns='piece_score').reset_index(drop=True)
    KINDS_MAX_SCORE = wide[wide.piece_score == 'maximum'].drop(columns='piece_score').reset_index(drop=True)


def _set_pieces(by_pieces, quadrants):
    global BY_PIECES, QUADRANTS
    BY_PIECES = by_pieces.rename(columns={'median_rate_paper': 'median_rate_pap', 'median_rate_patent': 'median_rate_pat',
                                          'rank_correlation_sum_score': 'rho_sum', 'rank_correlation_max_score': 'rho_max'})
    coded = quadrants.assign(under_sum=quadrants.quadrant_sum_score.map(QUADRANT_CODE), under_max=quadrants.quadrant_max_score.map(QUADRANT_CODE))
    QUADRANTS = coded.pivot(index='under_sum', columns='under_max', values='words')


def _set_frequent(frequent, rules):
    global FREQUENT_WORDS, KIND_RULES
    FREQUENT_WORDS = frequent.rename(columns={'uses_per_million_papers': 'per_million_pap', 'uses_per_million_patents': 'per_million_pat'})
    KIND_RULES = rules


def _set_pairs(pairs):
    global PAIRS
    PAIRS = pairs.rename(columns={'publication_year': 'pub_year', 'paper_improbability': 'paper_da', 'paper_improbability_decile': 'paper_dec',
                                  'paper_citation_percentile': 'paper_c5', 'patent_improbability': 'patent_da',
                                  'patent_improbability_decile': 'patent_dec', 'patent_citation_percentile': 'patent_c5'}).set_index('pair')


def _set_words(pair, words, shared):
    global WORDS, SHARED_WORDS
    WORDS = words.rename(columns={'document': 'side', 'surprisal': 'surprise'}).assign(pair=pair)
    SHARED_WORDS = shared.rename(columns={'uses_in_paper': 'n_paper', 'uses_in_patent': 'n_patent'})


def _back(table):
    return table.rename(columns={'term_kind': 'kind', 'domain': 'corpus', 'uses': 'n', 'uses_per_million': 'per_million',
                                 'standing_low': 'standing_lo', 'standing_high': 'standing_hi'})


# --- the figures ------------------------------------------------------------------------------------------------------

def word_kinds(kinds):
    """What kind of word lies in each quadrant of Figure 2k, under the summed word score (left) and the largest piece (right)."""
    large_panel_style()
    _set_kinds(kinds)
    fig = plt.figure(figsize=(22, 6.8))
    draw_word_kinds(fig)
    return fig


def word_pieces(by_pieces, quadrants):
    """The improbable-use rate by the number of WordPieces of a word, and the quadrants under the two word scores."""
    large_panel_style()
    _set_pieces(by_pieces, quadrants)
    fig = plt.figure(figsize=(17, 6.5))
    draw_word_pieces(fig)
    return fig


def pair_words(pair, pairs, words, shared):
    """One pair word by word: the two abstracts shaded by surprisal, the surprisal of every word in reading order, and the
    words both abstracts use. `words` is the word table of this pair."""
    pair_style()
    _set_pairs(pairs)
    _set_words(pair, words, shared)
    fig, layout = draw_pair(pair)
    return fig


def word_kind_frequent(frequent, rules):
    """The fifteen most frequent words of each named kind of word, with their uses per million words in papers and in
    patents (log scale); the panels in the order of `word_kinds`."""
    large_panel_style()
    _set_frequent(frequent, rules)
    fig = plt.figure(figsize=(15, 14))
    draw_word_kind_frequent(fig)
    return fig


def words_of_the_pairs(rates, summary):
    """Figure 2k on the pairs alone: every single-piece word used at least 50 times in the abstracts of the main pairs' papers
    and of their patents, at its improbable-use rate in each."""
    pair_style()
    return draw_words_of_the_pairs(rates, summary)


def example_tree_table(nodes, links):
    """The ten citation trees in numbers, one row per pair and document: the citing documents in all and by type (one tied
    between Foundation and Extension counts half for each), the Foundation share, the references, the citations among the
    citing documents and to the references, and the generations of the longest line of descent."""
    rows = []
    for (pair, document), tree_nodes in nodes.groupby(['pair', 'document'], sort=True):
        tree_links = links[(links.pair == pair) & (links.document == document)]
        rows.append(dict(pair=pair, document=document, **summary(tree_of(tree_nodes, tree_links))))
    return pd.DataFrame(rows).set_index(['pair', 'document'])


def example_trees(nodes, links, documents):
    """The citation trees of the five pairs, a pair a panel (A to E): every document that cites the paper or the patent to the
    end of the data is a leaf at its year, in the colour of its type (one tied between Foundation and Extension in
    Foundation's colour) and the longer the deeper its generation in the lineage (citation_tree.generations states the
    rule). The two trees of a pair share their scales, which differ from pair to pair."""
    tree_style()
    W, H, cw, ch = 180.0, 222.0, 90.0, 74.0
    fig = plt.figure(figsize=(W * style.MM, H * style.MM))
    last_year = int(nodes.year[nodes.role == 'citing document'].max())
    for i, (pair, heads) in enumerate(documents.groupby('pair', sort=True)):
        heads = heads.set_index('document')
        trees = {side: tree_of(nodes[(nodes.pair == pair) & (nodes.document == side)], links[(links.pair == pair) & (links.document == side)])
                 for side in ('paper', 'patent')}
        draw_pair_trees(fig, heads.panel.iloc[0], heads.pair_name.iloc[0], trees, heads, (i % 2) * cw, H - (i // 2 + 1) * ch, cw - 1.5, ch - 1.0, (W, H),
                        last_year)
    key = [Line2D([], [], color=TREE_COLOR[t], lw=0, marker='o', ms=2.6, markevery=[1], mew=0, label=f'{style.CITATION_TYPE[t][0]} citer') for t in 'FEG'] + [     # a citer is a dot (its leaf in the tree)
        Line2D([], [], color=TREE_COLOR['F'], lw=0.6, alpha=0.7, label='cites an earlier citer'),
        Line2D([], [], color=TREE_COLOR['E'], lw=0.6, alpha=0.85, label='cites a reference'),
        Line2D([], [], color=DESCENT, lw=1.5, marker='o', ms=2.6, mew=0, label='longest line of descent')]
    fig.legend(handles=key, loc='center left', bbox_to_anchor=((cw + 8.0) / W, (ch * 0.55) / H), ncol=1, fontsize=6.4, frameon=False, handlelength=2.0,
               labelspacing=0.75)
    note = ('F, E, G under a document: its citing documents by type.\nThe two trees of a pair share their scales\n'
            '(years; the length of a leaf by its generation).\nThe scales differ from pair to pair.')
    fig.text((cw + 8.0) / W, (ch * 0.55 - 19.0) / H, note, fontsize=5.8, color='#666666', va='top', ha='left', linespacing=1.35)
    return fig


def terms_through_time(yearly, corpus_years):
    """The terms of the figure (figure_panel 1 to 20), each with its standing by year and its uses per million words."""
    global YEARLY, SERIES_YEARS
    term_style()
    YEARLY = _back(yearly)
    SERIES_YEARS = {d: sorted(int(y) for y in corpus_years.year[corpus_years.domain == d]) for d in ('paper', 'patent')}
    drawn = yearly[yearly.figure_panel > 0].drop_duplicates('term').sort_values('figure_panel').term.tolist()
    return draw_terms(drawn)


def term_levels(top_terms, standing):
    """The most improbable and the most probable words and collocations of each domain over 2010-2020."""
    global TOP_TERMS, STANDING
    term_style()
    TOP_TERMS, STANDING = _back(top_terms), _back(standing)
    return draw_levels()


def term_changes(changes):
    """The words and collocations whose standing moved furthest between the early and the late period."""
    global CHANGES, PERIODS
    term_style()
    CHANGES = _back(changes).assign(comparison=changes.early_period + ' against ' + changes.late_period)
    PERIODS = [(changes.early_period.iloc[0], None, changes.late_period.iloc[0], None)]
    return draw_movers()


def crossing_table(crossings):
    """The table of S5.9: for the terms fixed in advance that became probable in at least one domain, the year from
    which the standing stays at or below zero in papers and in patents (a range where years are missing), with the highest
    standing before that year and the standing in the last year. The two terms of the text first, then by year."""
    def cell(r):
        if r.status == 'too few uses':
            return '—'
        if r.status == 'probable throughout':
            return f'probable ({int(r.first_year)}–)'
        if r.status == 'improbable throughout':
            return f'improbable ({int(r.first_year)}–{int(r.last_year)})'
        year = f'{int(r.crossing_year)}' if r.crossing_year - r.previous_year <= 1 else f'{int(r.previous_year) + 1}–{int(r.crossing_year)}'
        if r.status == 'became probable':
            return f'{year} ({signed(r.standing_peak)} to {signed(r.standing_last)})'
        if r.status == 'became improbable':
            return f'improbable from {year}'
        return 'back and forth'

    by_term = crossings.set_index(['term', 'domain'])
    rows = []
    for term in crossings.term.drop_duplicates():
        paper, patent = by_term.loc[(term, 'paper')], by_term.loc[(term, 'patent')]
        crossed = [r for r in (paper, patent) if r.status == 'became probable']
        if crossed:
            rows.append(dict(first=term not in ('neural network', 'deep learning'), year=min(r.crossing_year for r in crossed), term=term,
                             papers=cell(paper), papers_clear=paper.status == 'became probable' and bool(paper.clear_crossing),
                             patents=cell(patent), patents_clear=patent.status == 'became probable' and bool(patent.clear_crossing)))
    table = pd.DataFrame(rows).sort_values(['first', 'year'], kind='stable')
    return table[['term', 'papers', 'papers_clear', 'patents', 'patents_clear']].reset_index(drop=True)
