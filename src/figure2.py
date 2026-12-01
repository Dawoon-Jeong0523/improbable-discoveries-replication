"""Figure 2. What each community finds unfamiliar, and how improbable papers and patents are received.

Panel A shows two abstracts word by word; panels B and K compare how often a word is used improbably in papers and in
patents; panels C-J follow four outcomes across the improbability deciles. `draw` builds the whole figure from six tables of
data/figure2 (decile_profiles, decile_contrasts, words, example_abstracts, example_documents, example_headers); `panel_a`,
`panel_b`, `panels_c_to_j` and `panel_k` draw one part alone.

The heads of the four columns of panels C-J carry the short names of the outcomes: C5, the citations a document receives
within five years; F5, E5 and G5, the Foundation, Extension and Generalization shares among them. The axis "Mean
percentile" of these panels is on a 0-1 scale.

The tables reach the drawing functions through the names set to None below (PROFILES, WORDS, ...): each public function
at the end of the module fills the ones its panels read, then draws.
"""
import matplotlib
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator

from .stats import stars
from .style import (FALL, FIELDS, FULL_WIDTH, GRAY, INK, LIGHT, LW, PAPER, PATENT, RISE, TYPE, ax_at, canvas, cell, field_colors,
                    letter, mm_canvas, open_axes, print_style, section_colors, section_label, size_mm, text_width_mm)

LOW_DECILES, HIGH_DECILES = (1, 2, 3), (8, 9, 10)          # the two ends compared by the brackets
OUTLINE_Z = 2.0                                           # a word is outlined when its NLL is this many SD above its abstract's mean
GROUPS = {'paper': FIELDS, 'patent': list('ABCDEFGH')}
FIELD_COLOR, SECTION_COLOR = field_colors(), section_colors()
OUTCOME_CODE = {'citations': 'c5', 'foundation': 'f5', 'extension': 'e5', 'generalization': 'g5'}
# the four groups of words, named inside this module by where a word's rate lies ABOVE the median
QUADRANT = {'neither': 'both', 'patents only': 'papers', 'papers only': 'patents', 'both': 'neither'}
QUADS = {'both': 'Probable in neither', 'papers': 'Probable in patents only', 'patents': 'Probable in papers only',
         'neither': 'Probable in both'}

# the tables the panels read; the functions at the end of the module fill them in
PROFILES = CONTRASTS = WORDS = EXAMPLE = DOCUMENTS = FIG2A_HEAD = None
MEDIAN = QUADRANT_COUNT = LISTS = NAMED = FAR_CORNER = by_word = None


def tail(side, m, g='all'):
    """The contrast (deciles 8-10 against 1-3) of one outcome in one group."""
    return CONTRASTS[(CONTRASTS.side == side) & (CONTRASTS.measure == m) & (CONTRASTS.group == g)].iloc[0]


K2_DIRS = {'left': (-1, 0), 'right': (1, 0), 'up': (0, 1), 'down': (0, -1),
           'up-left': (-.75, .75), 'up-right': (.75, .75), 'down-left': (-.75, -.75), 'down-right': (.75, -.75)}
HALO = [pe.withStroke(linewidth=1.6, foreground='white')]


def place_labels(ax, items, avoid=(), radii=(.8, 1.7, 2.8, 4.2, 5.8, 7.8, 10.2, 12.8, 15.5), pad=.4, leader_from=1.5, **text_kw):
    """A deterministic greedy point labeller: the most crowded points first; each label takes the first box -- nearest its
    point, then in its preferred directions -- inside the axes and clear of the labels placed so far, of the boxes in
    `avoid` and of every other labelled point; a thin leader joins a label set away from its point. items: dicts with x, y
    (data), text, color, prefer (names of K2_DIRS)."""
    fig = ax.figure
    root = fig if isinstance(fig, matplotlib.figure.Figure) else fig.figure
    r = root.canvas.get_renderer()
    mm = root.dpi / 25.4
    ab = ax.get_window_extent(r)
    taken = [a.get_window_extent(r) for a in avoid]
    pts = np.array([ax.transData.transform((it['x'], it['y'])) for it in items])
    for it in items:
        t = ax.text(0, 0, it['text'], **text_kw)
        bb = t.get_window_extent(r); t.remove()
        it['w'], it['h'] = bb.width, bb.height
    near = (np.hypot(*(pts[:, None, :] - pts[None, :, :]).transpose(2, 0, 1)) < 8 * mm).sum(1)
    hits = lambda b, o: b.x0 - pad * mm < o.x1 and o.x0 - pad * mm < b.x1 and b.y0 - pad * mm < o.y1 and o.y0 - pad * mm < b.y1
    covers = lambda b, q: b.x0 - .9 * mm < q[0] < b.x1 + .9 * mm and b.y0 - .9 * mm < q[1] < b.y1 + .9 * mm
    out = []
    for i in sorted(range(len(items)), key=lambda i: (-near[i], -items[i]['w'], i)):
        it, p = items[i], pts[i]
        w, h = it['w'], it['h']
        best = None
        for k_, rad in enumerate(radii):
            for j_, dname in enumerate(it['prefer']):
                dx, dy = K2_DIRS[dname]
                g = rad * mm
                cx = p[0] + (np.sign(dx) * (abs(dx) * g + w / 2) if dx else 0)
                cy = p[1] + (np.sign(dy) * (abs(dy) * g + h / 2) if dy else 0)
                b = matplotlib.transforms.Bbox.from_bounds(cx - w / 2, cy - h / 2, w, h)
                inside = (b.x0 >= ab.x0 + .3 * mm and b.x1 <= ab.x1 - .3 * mm and b.y0 >= ab.y0 + .3 * mm and b.y1 <= ab.y1 - .3 * mm)
                bad = sum(hits(b, o) for o in taken) + sum(covers(b, q) for m_, q in enumerate(pts) if m_ != i)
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
            q = np.array((min(max(p[0], b.x0), b.x1), min(max(p[1], b.y0), b.y1)))
            v = q - p
            p1 = p + v / (np.linalg.norm(v) + 1e-9) * .8 * mm
            (x1, y1), (x2, y2) = ax.transData.inverted().transform(np.array([p1, q]))
            ax.plot([x1, x2], [y1, y2], color=GRAY, lw=.4, zorder=4, solid_capstyle='butt')
    return out


# layout (mm from the canvas's top left) and the decile panels
FIG2_A_H = 85                                           # panel A's height: the two headers with their two lines of notes, the abstracts (13 and 12 lines at 6.5 pt) and the key
FIG2_SIZE = (FULL_WIDTH, FIG2_A_H + 156)
FIG2_A, FIG2_B, FIG2_K = (0, 0, 180, FIG2_A_H), (0, FIG2_A_H + 3.5, 92, 64), (93, FIG2_A_H + 3.5, 87, 64)
FIG2_ROWS_Y, FIG2_HEAD_H, FIG2_ROW_H = FIG2_A_H + 71, 5.5, (38, 41)
FIG2_PANEL_W = (33.5, 30.5, 30.5, 30.5)
FIG2_COLUMN_HEADS = ['Citations (C5)', 'Foundation share (F5)', 'Extension share (E5)', 'Generalization share (G5)']
FIG2_Y = ['c5', 'f5', 'e5', 'g5']
SIDES2 = {'paper': ('Papers', GROUPS['paper'], FIELD_COLOR, PAPER, 'all papers'),
          'patent': ('Patents', GROUPS['patent'], SECTION_COLOR, PATENT, 'all patents')}


def profile_tables(side, m):
    """The decile profiles of one outcome: those of the fields or sections, and that of the pooled documents."""
    t = PROFILES[(PROFILES.side == side) & (PROFILES.measure == m)]
    return t[t.group != 'all'], t[t.group == 'all']


def signed_stars(r):
    """A significant line rises (teal, upward triangle) or falls (brown, downward triangle) from deciles 1-3 to 8-10."""
    if not r['stars']:
        return '', GRAY
    return ('▲' if r['diff'] > 0 else '▼') + r['stars'], (RISE if r['diff'] > 0 else FALL)


def tail_bracket(ax, label, y0, h, text_color):
    """The bracket that joins deciles 1-3 and 8-10 above a profile, with its mark."""
    tick = .45 * h
    for a, b in ((LOW_DECILES[0], LOW_DECILES[-1]), (HIGH_DECILES[0], HIGH_DECILES[-1])):
        ax.plot([a, a, b, b], [y0 - tick, y0, y0, y0 - tick], color=INK, lw=LW['err'], solid_capstyle='butt')
    xl, xh = np.mean(LOW_DECILES), np.mean(HIGH_DECILES)
    ax.plot([xl, xl, xh, xh], [y0, y0 + h, y0 + h, y0], color=INK, lw=LW['err'])
    ax.text((xl + xh) / 2, y0 + h, label or 'n.s.', ha='center', va='bottom', color=text_color, fontsize=TYPE['small'],
            fontweight='bold' if label else 'normal')


def decile_panel(c, side, m, ylabel=False, xlabel=False):
    """One of panels C-J: one outcome across the deciles, by field or section (colours) and pooled (black)."""
    W_, H_ = size_mm(c)
    L, B = 7.6 + (3.4 if ylabel else 0), 6.2 + (3.6 if xlabel else 0)
    ax = ax_at(c, L, B, W_ - L - 1.3, H_ - B - 4.6)
    _, order, colors, colr, _ = SIDES2[side]
    grp, pooled = profile_tables(side, m)
    for g in order:
        t = grp[grp.group == g].sort_values('dec')
        if len(t):
            ax.plot(t.dec, t['mean'], '-', color=colors[g], lw=LW['thin'], alpha=.9, zorder=2, solid_capstyle='round')
    pooled = pooled.sort_values('dec')
    lo_b, hi_b = pooled['mean'] - 1.96 * pooled.se, pooled['mean'] + 1.96 * pooled.se
    ax.fill_between(pooled.dec, lo_b, hi_b, color=INK, alpha=.22, lw=0, zorder=3)
    ax.plot(pooled.dec, pooled['mean'], '-', color=INK, lw=LW['bold'], zorder=4,
            path_effects=[pe.Stroke(linewidth=LW['bold'] + 1.4, foreground='white'), pe.Normal()])
    lo = min(grp['mean'].min(), lo_b.min()); hi = max(grp['mean'].max(), hi_b.max()); span = hi - lo
    ax.set_ylim(lo - .05 * span, hi + .36 * span)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    ticks = [v for v in ax.get_yticks() if lo - .05 * span - 1e-12 <= v <= hi + 1e-12]
    ax.yaxis.set_major_locator(FixedLocator(ticks)); ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.2f}'))
    lab, col = signed_stars(tail(side, m))
    tail_bracket(ax, lab, hi + .11 * span, .1 * span, col if lab else GRAY)
    ax.set_xlim(.5, 10.5); ax.set_xticks(range(1, 11)); ax.set_xticklabels(['1', '', '', '', '5', '', '', '', '', '10'])
    if ylabel:
        ax.set_ylabel('Mean percentile')
    if xlabel:
        ax.set_xlabel('Improbability decile')
    open_axes(ax, grid='y')
    return ax


def decile_legend(c, side, letters):
    """The row's legend: a line sample and name per field / Section (the pooled documents first), and each line's test in a
    column per panel (▲ rises, ▼ falls from deciles 1-3 to 8-10; n.s. not significant)."""
    W_, H_ = size_mm(c)
    mm = mm_canvas(c)
    who, order, colors, colr, pooled_label = SIDES2[side]
    name_of = str if side == 'paper' else section_label
    has = lambda m, g: ((CONTRASTS.side == side) & (CONTRASTS.measure == m) & (CONTRASTS.group == g)).any()
    tests_ = {m: {g: signed_stars(tail(side, m, g)) for g in ['all'] + order if has(m, g)} for m in FIG2_Y}
    rows = [('all', pooled_label.capitalize(), INK)] + [(g, name_of(g), colors[g]) for g in order]
    name_w = max(text_width_mm(c, n, TYPE['small'], 'bold' if g == 'all' else 'normal') for g, n, _ in rows)
    x_name, col_w = 5.0, 4.7
    x_cols = [x_name + name_w + 2.4 + col_w * (j + .5) for j in range(4)]
    top = H_ - 1.0
    mm.text(0, top, f"{who}, by {'field' if side == 'paper' else 'CPC Section'}", fontsize=TYPE['legend'], fontweight='bold',
            color=colr, va='top')
    for x_, l_ in zip(x_cols, letters):
        mm.text(x_, top, l_, ha='center', va='top', fontweight='bold', fontsize=TYPE['legend'])
    y = top - 5.0
    pitch = min(3.05, (y - 1.4 - 2.8) / (len(rows) - 1))
    for g, name, col in rows:
        mm.plot([0, 3.8], [y, y], color=col, lw=LW['bold'] if g == 'all' else 1.2, solid_capstyle='butt')
        mm.text(x_name, y, name, va='center', fontsize=TYPE['small'], fontweight='bold' if g == 'all' else 'normal')
        for x_, m in zip(x_cols, FIG2_Y):
            s, col_ = tests_[m].get(g, ('', GRAY))
            mm.text(x_, y - (.3 if s else 0), s or 'n.s.', ha='center', va='center', fontsize=TYPE['small'], color=col_)
        y -= pitch
    y_key, x_ = y + pitch - 2.9, x_name
    for txt, col_ in (('▲ rises', RISE), ('  ▼ falls', FALL), ('  (deciles 1–3 → 8–10)', GRAY)):
        mm.text(x_, y_key, txt, va='center', fontsize=TYPE['small'], color=col_)
        x_ += text_width_mm(c, txt, TYPE['small'], 'normal')


def decile_row(c, side, letters):
    """A row of four panels (papers or patents) with its legend."""
    W_, H_ = size_mm(c)
    x = 0
    for j, m in enumerate(FIG2_Y):
        pc = cell(c, x, 0, FIG2_PANEL_W[j], H_)
        decile_panel(pc, side, m, ylabel=j == 0, xlabel=side == 'patent')
        letter(pc, letters[j])
        x += FIG2_PANEL_W[j]
    decile_legend(cell(c, x + 1.0, 0, W_ - x - 1.0, H_), side, letters)


def draw_c_to_j(c):
    """Panels C-J: the column heads, the row of papers and the row of patents."""
    W_, H_ = size_mm(c)
    mm = mm_canvas(c)
    x = 0
    for j, head in enumerate(FIG2_COLUMN_HEADS):
        left = x + 7.6 + (3.4 if j == 0 else 0)
        mm.text((left + x + FIG2_PANEL_W[j] - 1.3) / 2, H_ - .4, head, ha='center', va='top', fontsize=TYPE['title'], fontweight='bold')
        x += FIG2_PANEL_W[j]
    decile_row(cell(c, 0, FIG2_HEAD_H, W_, FIG2_ROW_H[0]), 'paper', 'CDEF')
    decile_row(cell(c, 0, FIG2_HEAD_H + FIG2_ROW_H[0], W_, FIG2_ROW_H[1]), 'patent', 'GHIJ')


# panel A: the headers of the two documents over their abstracts, each word boxed and shaded by its z (papers rose, patents
# blue; no shade at z <= 0, full at z = 3.5), a spike (z >= 2) outlined and bold
FIG2A_COLS = {'paper': (5.0, 91.5), 'patent': (93.5, 179.5)}
FIG2A_RULE_X, FIG2A_PT = 92.5, TYPE['tick']
FIG2A_Z0, FIG2A_ZTOP, FIG2A_DEPTH = 0.0, 3.5, .8
FIG2A_PAD, FIG2A_GAP, FIG2A_LEAD = .3, .32, 1.15
FIG2A_CLOSING, FIG2A_INSET, FIG2A_OVER = set('.,;:)]}%?!-'), 1.0, 1.4     # words stop 1 mm short of the column; a closing mark or hyphen may run 1.4 mm on
FIG2A_TOP = 1.2
FIG2A_NOTES = True                  # under each header, two lines: the document's improbability with its decile, and its citations
# the type of the lines of the two headers, from the top: (type size, weight, mm below the line). The words of the lines are
# the bibliographic records of the two documents, read from the table of headers; the words at the left wrap within the column
FIG2A_HEAD_TYPE = {'paper': [(9.5, 'bold', 1.0), (8.0, 'bold', .9), (TYPE['small'], 'normal', 0)],
                   'patent': [(9.5, 'bold', .2), (TYPE['tick'], 'bold', 1.0), (7.5, 'bold', .9), (TYPE['small'], 'normal', 0)]}


def shade(colr, a):
    """A colour mixed with white: a = 1 keeps the colour, a = 0 gives white."""
    return tuple(np.asarray(matplotlib.colors.to_rgb(colr)) * a + (1 - a))


def fig2a_depth(z):
    """How dark a word of panel A is drawn (0 to 1), from its z."""
    return float(np.clip((z - FIG2A_Z0) / (FIG2A_ZTOP - FIG2A_Z0), 0, 1))


def fig2a_metrics(size):
    """Room above and below the baseline and the height of a line (mm) at a type size."""
    em = size / 72 * 25.4
    up, down = .74 * em + .3, .22 * em + .3
    return up, down, up + down + FIG2A_LEAD


def fig2a_width(c, text, size, outline=False, weight='normal', pad=FIG2A_PAD):
    """Width (mm) of a word of panel A with its padding."""
    return text_width_mm(c, text, size, weight) + 2 * (pad + (.15 if outline else 0))


def fig2a_box(c, mm, x, y, text, size, face=None, outline=False, weight='normal', pad=FIG2A_PAD):
    """One word of panel A at x, y, with its shaded box and, if asked, its outline."""
    up, down, _ = fig2a_metrics(size)
    w = fig2a_width(c, text, size, outline, weight, pad)
    if face is not None or outline:
        mm.add_patch(matplotlib.patches.FancyBboxPatch((x, y - down), w, up + down, boxstyle='round,pad=0,rounding_size=.35', zorder=1,
                                                       fc='white' if face is None else face, ec=INK if outline else 'none',
                                                       lw=.8 if outline else 0))
    mm.text(x + w / 2, y, text, ha='center', va='baseline', fontsize=size, fontweight=weight, color=INK, zorder=2)
    return w


def fig2a_header(c, mm, side, draw=True):
    """The header of one document from the top of the panel; returns its height (mm)."""
    W_, H_ = size_mm(c)
    x0, x1 = FIG2A_COLS[side]
    y = H_ - FIG2A_TOP
    for left, right, size, weight, room in FIG2A_HEAD[side]:
        em = size / 72 * 25.4
        lines, cur = [], ''
        for word in left.split():
            trial = f'{cur} {word}'.strip()
            if cur and text_width_mm(c, trial, size, weight) > x1 - x0:
                lines.append(cur); cur = word
            else:
                cur = trial
        for line in lines + [cur]:
            y -= 1.26 * em
            if draw:
                mm.text(x0, y + .26 * em, line, fontsize=size, fontweight=weight, va='baseline', color=INK)
        if right and draw:
            mm.text(x1, y + .26 * em, right, fontsize=TYPE['small'], va='baseline', ha='right', color=INK)
        y -= room
    return H_ - FIG2A_TOP - y


def fig2a_notes(side):
    """The two lines under a header: the document's improbability with its decile, both taken among the paired documents of its
    year and field or CPC section as in Figure 3 C and D (the line prints "decile ... of its year and field"), and its
    citations within five years and to the end of the data."""
    r = DOCUMENTS.loc[side]
    what, where = ('paper', 'field') if side == 'paper' else ('patent', 'CPC Section')
    count = lambda v: f'{int(v):,} {what}' + ('' if int(v) == 1 else 's')
    lines = [f"Improbability {'+' if r.improbability >= 0 else '−'}{abs(r.improbability):.2f} (decile {int(r.decile)} of its year and {where})",
             f'Cited by {count(r.citations_5)} in five years · {int(r.citations_all):,} to date']
    if side == 'patent':
        lines[1] += f' · Foundation share {r.foundation_share:.0%}'
    return lines


def fig2a_words(c, mm, side, top):
    """The abstract of one document, word after word, wrapped within its column."""
    W_, H_ = size_mm(c)
    x0, x1 = FIG2A_COLS[side][0], FIG2A_COLS[side][1] - FIG2A_INSET
    colr = PAPER if side == 'paper' else PATENT
    up, down, pitch = fig2a_metrics(FIG2A_PT)
    x, y = x0, H_ - top - up
    for word, z, spike in EXAMPLE.loc[EXAMPLE.side.eq(side), ['word', 'z', 'spike']].itertuples(index=False):
        weight = 'bold' if spike else 'normal'
        w = fig2a_width(c, word, FIG2A_PT, spike, weight)
        if x + w > x1 and x > x0 and not (word in FIG2A_CLOSING and x + w <= x1 + FIG2A_OVER):
            x, y = x0, y - pitch
        d = fig2a_depth(z)
        fig2a_box(c, mm, x, y, word, FIG2A_PT, face=shade(colr, FIG2A_DEPTH * d) if d > 0 else None, outline=spike, weight=weight)
        x += w + FIG2A_GAP
    return y


def fig2a_key(c, mm, x, y, draw=True):
    """The scales of the two shades and the outline from x on the baseline y; returns the x where they end."""
    size = TYPE['small']
    for who, colr in (('papers', PAPER), ('patents', PATENT)):
        if draw:
            mm.text(x, y, who, fontsize=size, va='baseline', color=colr, fontweight='bold')
        x += text_width_mm(c, who, size, 'bold') + .9
        for z in (FIG2A_Z0, 1, 2, 3):
            d = fig2a_depth(z)
            label = f'≤{z:g}' if d == 0 else f'{z:g}'
            if draw:
                fig2a_box(c, mm, x, y, label, size, face=shade(colr, FIG2A_DEPTH * d) if d > 0 else None, pad=.6)
            x += fig2a_width(c, label, size, pad=.6) + .3
        x += 2.2
    if draw:
        fig2a_box(c, mm, x, y, 'spike', size, outline=True, weight='bold')
    x += fig2a_width(c, 'spike', size, True, 'bold') + .8
    note = f'outlined: z ≥ {OUTLINE_Z:g}'
    if draw:
        mm.text(x, y, note, fontsize=size, va='baseline', color=INK)
    return x + text_width_mm(c, note, size)


def draw_a(c):
    """Panel A: the two abstracts under their headers, which are the bibliographic records of the two documents (the table of headers)."""
    W_, H_ = size_mm(c)
    mm = mm_canvas(c, zorder=1)
    head_h = max(fig2a_header(c, mm, side) for side in FIG2A_COLS)
    y_rule = H_ - FIG2A_TOP - head_h - 1.2
    for side, (x0, x1) in FIG2A_COLS.items():             # a rule in the document's colour closes its header
        mm.plot([x0, x1], [y_rule] * 2, color=PAPER if side == 'paper' else PATENT, lw=LW['data'], solid_capstyle='butt')
    note_h = 0.0
    if FIG2A_NOTES:
        em = TYPE['small'] / 72 * 25.4
        for side, (x0, x1) in FIG2A_COLS.items():
            for k, line in enumerate(fig2a_notes(side)):
                mm.text(x0, y_rule - 1.1 - 1.26 * em * (k + 1) + .26 * em, line, fontsize=TYPE['small'], va='baseline', color=INK)
        note_h = 1.1 + 2 * 1.26 * em
    last = {side: fig2a_words(c, mm, side, FIG2A_TOP + head_h + 3.0 + note_h) for side in FIG2A_COLS}
    up, down, _ = fig2a_metrics(FIG2A_PT)
    up_k, down_k, _ = fig2a_metrics(TYPE['small'])
    y_key = min(last.values()) - down - 1.6 - up_k        # the key on one line under the two abstracts
    assert y_key - down_k > .6, f'a: the key runs off the panel by {.6 - (y_key - down_k):.1f} mm'
    mm.plot([FIG2A_RULE_X] * 2, [y_key + up_k + 1.0, H_], color=INK, lw=LW['axis'], solid_capstyle='butt')
    mm.text(FIG2A_COLS['paper'][0], y_key, "Shade: the word's NLL (summed over its WordPieces) as z within its abstract",
            fontsize=TYPE['small'], va='baseline', color=INK)
    fig2a_key(c, mm, FIG2A_COLS['patent'][1] - fig2a_key(c, mm, 0, y_key, draw=False), y_key)


# panels B and K
QCOL = {'both': INK, 'papers': PATENT, 'patents': PAPER, 'neither': GRAY}     # coloured by where the words are probable
K2_PREFER = {'patents': ['left', 'up-left', 'down-left', 'up', 'down', 'up-right', 'right', 'down-right'],
             'both': ['up', 'up-right', 'right', 'up-left', 'down-right', 'left', 'down', 'down-left'],
             'papers': ['right', 'down-right', 'down', 'up-right', 'left', 'down-left', 'up', 'up-left'],
             'neither': ['left', 'down-left', 'down', 'up-left', 'right', 'down-right', 'up', 'up-right'],
             'low': ['right', 'up-right', 'down-right', 'up', 'down', 'left', 'up-left', 'down-left']}
K2_ROOM = (2.2, 3.4)
PCT = FuncFormatter(lambda v, _: f'{100 * v:g}%')


def draw_b(c):
    """The ten words probable in papers only and in patents only: each word's rate in papers (rose) and in patents
    (blue) joined by a line; dashed, the two medians; bold, the words k names."""
    W_, H_ = size_mm(c)
    mm = mm_canvas(c, zorder=0)
    WL, gap, Rm, B, T = 17.5, 6.0, 3.5, 8.5, 11.5
    aw = (W_ - 2 * WL - gap - Rm) / 2
    lists = {qq: by_word.loc[LISTS[qq]] for qq in QUADS}          # the axis spans every quadrant's list; panel B draws two
    lo = .8 * min(min(d.rate_pap.min(), d.rate_pat.min()) for d in lists.values())
    named = {w for v in NAMED.values() for w in v}
    for i, qq in enumerate(['patents', 'papers']):
        x0 = i * (WL + aw + gap)
        ax = ax_at(c, x0 + WL, B, aw, H_ - B - T)
        d = lists[qq].iloc[::-1]
        y = np.arange(len(d))
        ax.hlines(y, d.rate_pap, d.rate_pat, color=LIGHT, lw=1.3, zorder=1)
        ax.scatter(d.rate_pap, y, s=11, color=PAPER, zorder=3, lw=0)
        ax.scatter(d.rate_pat, y, s=11, color=PATENT, zorder=3, lw=0)
        ax.axvline(MEDIAN['pap'], ls=(0, (2.2, 1.6)), lw=LW['ref'], color=PAPER, zorder=0)
        ax.axvline(MEDIAN['pat'], ls=(0, (2.2, 1.6)), lw=LW['ref'], color=PATENT, zorder=0)
        ax.set_yticks(y, d.word); ax.tick_params(axis='y', length=0, labelsize=TYPE['tick'], pad=2)
        for t_, w_ in zip(ax.get_yticklabels(), d.word):
            if w_ in named:
                t_.set_fontweight('bold')
        ax.set_ylim(-.6, len(d) - .4)
        ax.set_xscale('log'); ax.set_xlim(lo, 1.05); ax.xaxis.set_major_formatter(PCT)
        open_axes(ax, grid='x'); ax.spines['left'].set_visible(False)
        mm.text(x0 + 1.0, H_ - T + 5.4, QUADS[qq], fontsize=TYPE['title'], fontweight='bold', color=QCOL[qq], va='bottom')
        mm.text(x0 + 1.0, H_ - T + 2.3, f'{QUADRANT_COUNT[qq]:,} words; ten of them', fontsize=TYPE['small'], color=GRAY, va='bottom')
    mm.text((WL + W_ - Rm) / 2, .4, 'Improbable-use rate in papers (red) and in patents (blue), log scale', ha='center', va='bottom',
            fontsize=TYPE['label'])
    handles = [Line2D([], [], ls='none', marker='o', ms=3.4, color=PAPER, label='in papers'),
               Line2D([], [], ls='none', marker='o', ms=3.4, color=PATENT, label='in patents'),
               Line2D([], [], color=GRAY, lw=LW['ref'], ls=(0, (2.2, 1.6)), label='medians')]
    c.legend(handles=handles, loc='upper right', bbox_to_anchor=(1, 1), ncol=3, handletextpad=.3, columnspacing=.9, handlelength=1.4,
             borderaxespad=0, title=None)


def draw_k(c):
    """Every single-piece shared word at its rate in papers (x) and patents (y), log axes, coloured by quadrant; the medians
    dashed and as the axes' ticks; the named words placed beside their dots; the quadrants named in their colours."""
    W_, H_ = size_mm(c)
    ax = ax_at(c, 12.5, 9.6, W_ - 12.5 - 2.0, H_ - 9.6 - 7.4)
    for qq, col in QCOL.items():
        d = WORDS[WORDS.quadrant.eq(qq)]
        ax.scatter(d.rate_pap, d.rate_pat, s=1.4, color=col, alpha=.18 if col == INK else .3, lw=0, rasterized=True, zorder=2)
    xlim = (.8 * WORDS.rate_pap.min(), 1.0); ylim = (.8 * WORDS.rate_pat.min(), 1.0)
    ax.set(xscale='log', yscale='log', xlim=(xlim[0], K2_ROOM[0]), ylim=(ylim[0], K2_ROOM[1]),
           xlabel='Improbable-use rate in papers', ylabel='Improbable-use rate in patents')
    ax.plot([MEDIAN['pap']] * 2, [ylim[0], 1.0], ls=(0, (2.5, 1.6)), lw=LW['ref'], color=PAPER, zorder=3)
    ax.plot([xlim[0], 1.0], [MEDIAN['pat']] * 2, ls=(0, (2.5, 1.6)), lw=LW['ref'], color=PATENT, zorder=3)
    for axis, lim, med, colr in ((ax.xaxis, xlim, MEDIAN['pap'], PAPER), (ax.yaxis, ylim, MEDIAN['pat'], PATENT)):
        ticks = [v for v in (.001, .01) if v >= lim[0]] + [med, 1.0]
        axis.set_major_locator(FixedLocator(ticks))
        axis.set_minor_locator(matplotlib.ticker.LogLocator(subs=np.arange(2, 10), numticks=12))
        axis.set_major_formatter(FuncFormatter(lambda v, _, med=med: f'{100 * v:.1f}%\nmedian' if v == med else f'{100 * v:g}%'))
        axis.set_minor_formatter(matplotlib.ticker.NullFormatter())
        for t_, v in zip(axis.get_ticklabels(), ticks):
            if v == med:
                t_.set_color(colr); t_.set_fontweight('bold'); t_.set_linespacing(1.0)
    open_axes(ax)
    ax.spines['left'].set_bounds(ylim[0], 1.0); ax.spines['bottom'].set_bounds(xlim[0], 1.0)
    ax.xaxis.set_minor_locator(FixedLocator([v for v in ax.xaxis.get_minorticklocs() if v <= 1.0]))
    ax.yaxis.set_minor_locator(FixedLocator([v for v in ax.yaxis.get_minorticklocs() if v <= 1.0]))
    qtext = dict(fontsize=TYPE['small'], fontweight='bold', linespacing=1.05)
    for qq, x_, ha in (('patents', 0, 'left'), ('both', 1, 'right')):
        ax.text(x_, 1.012, f'{QUADS[qq]}\n{QUADRANT_COUNT[qq]:,} words', transform=ax.transAxes, ha=ha, va='bottom', color=QCOL[qq], **qtext)
    avoid = [ax.text(.985, .015, QUADS['papers'].replace(' in ', '\nin ', 1) + f"\n{QUADRANT_COUNT['papers']:,} words", transform=ax.transAxes,
                     ha='right', va='bottom', color=QCOL['papers'], path_effects=HALO, zorder=7, **qtext),
             ax.text(.015, MEDIAN['pat'] / 1.35, QUADS['neither'].replace(' in ', '\nin ', 1) + f"\n{QUADRANT_COUNT['neither']:,} words",
                     transform=ax.get_yaxis_transform(), ha='left', va='top', color=QCOL['neither'], path_effects=HALO, zorder=7, **qtext)]
    items = []
    named = [w for qq in ('both', 'papers', 'patents', 'neither') for w in NAMED[qq]] + FAR_CORNER
    for w in named:
        r = by_word.loc[w]
        colr = QCOL[r.quadrant]
        ax.scatter([r.rate_pap], [r.rate_pat], s=7, color=colr, edgecolors='white', linewidths=.4, zorder=5)
        items.append(dict(x=r.rate_pap, y=r.rate_pat, text=w, color=colr, prefer=K2_PREFER['low' if w in FAR_CORNER else r.quadrant]))
    place_labels(ax, items, avoid=avoid, fontsize=TYPE['small'], fontweight='bold', path_effects=HALO)


def _set_profiles(profiles, contrasts):
    """The tables of panels C-J."""
    global PROFILES, CONTRASTS
    PROFILES = profiles.assign(measure=profiles.outcome.map(OUTCOME_CODE)).rename(columns={'domain': 'side', 'improbability_decile': 'dec'})
    CONTRASTS = (contrasts.assign(measure=contrasts.outcome.map(OUTCOME_CODE), stars=contrasts.p.map(stars))
                 .rename(columns={'domain': 'side', 'difference': 'diff'}))


def _set_words(words):
    """The table of panels B and K, and what is read from it once."""
    global WORDS, MEDIAN, QUADRANT_COUNT, LISTS, NAMED, FAR_CORNER, by_word
    WORDS = (words.assign(quadrant=words.probable_in.map(QUADRANT))
             .rename(columns={'improbable_use_rate_papers': 'rate_pap', 'improbable_use_rate_patents': 'rate_pat'}).set_index('word'))
    by_word = WORDS.assign(word=WORDS.index)
    MEDIAN = {'pap': WORDS.rate_pap.median(), 'pat': WORDS.rate_pat.median()}
    QUADRANT_COUNT = WORDS.quadrant.value_counts()
    ranked = WORDS[WORDS.example_rank.notna()].sort_values('example_rank')
    LISTS = {q: list(ranked.index[ranked.quadrant == q]) for q in QUADS}
    NAMED = {q: ws[:5] for q, ws in LISTS.items()}
    FAR_CORNER = list(WORDS.index[WORDS.corner_example])


def _set_example(example, documents, headers):
    """The tables of panel A: the words of the two abstracts, the two documents, and the lines of their headers (each line
    as (words at the left, words at the right, type size, weight, mm below the line))."""
    global EXAMPLE, DOCUMENTS, FIG2A_HEAD
    EXAMPLE = example.rename(columns={'document': 'side', 'outlined': 'spike'})
    DOCUMENTS = documents.set_index('document')
    FIG2A_HEAD = {}
    for side, rows in headers.sort_values('line').groupby('document'):
        assert len(rows) == len(FIG2A_HEAD_TYPE[side]), 'the table of headers does not hold the lines the panel sets'
        FIG2A_HEAD[side] = [(r.left, r.right or '', *look) for r, look in zip(rows.itertuples(), FIG2A_HEAD_TYPE[side])]


def _alone(name, panel, box):
    """One panel on a canvas of its own, at its size in the figure."""
    print_style()
    _, _, w, h = box
    fig = canvas(w, h)
    c = cell(fig, 0, 0, w, h)
    panel(c)
    if name:
        letter(c, name.upper())
    return fig


def panel_a(example, documents, headers):
    """Panel A alone: the two abstracts word by word, shaded by how unexpected each word is, under their headers."""
    _set_example(example, documents, headers)
    return _alone('a', draw_a, FIG2_A)


def panel_b(words):
    """Panel B alone: ten words probable in papers only and ten probable in patents only."""
    _set_words(words)
    return _alone('b', draw_b, FIG2_B)


def panel_k(words):
    """Panel K alone: every shared word by its improbable-use rate in papers and in patents."""
    _set_words(words)
    return _alone('k', draw_k, FIG2_K)


def panels_c_to_j(profiles, contrasts):
    """Panels C-J alone: four outcomes across the improbability deciles, papers (C-F) and patents (G-J)."""
    _set_profiles(profiles, contrasts)
    return _alone('', draw_c_to_j, (0, 0, FULL_WIDTH, FIG2_HEAD_H + sum(FIG2_ROW_H)))


def draw(profiles, contrasts, words, example, documents, headers):
    """Figure 2 from the tables of data/figure2. Returns the figure (180 x 241 mm)."""
    _set_profiles(profiles, contrasts)
    _set_words(words)
    _set_example(example, documents, headers)
    print_style()
    fig = canvas(*FIG2_SIZE)
    for name, box, panel in (('a', FIG2_A, draw_a), ('b', FIG2_B, draw_b), ('k', FIG2_K, draw_k)):
        c = cell(fig, *box)
        panel(c)
        letter(c, name.upper())
    draw_c_to_j(cell(fig, 0, FIG2_ROWS_Y, FULL_WIDTH, FIG2_HEAD_H + sum(FIG2_ROW_H)))
    return fig
