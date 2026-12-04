"""Figure 1. Scientific improbability and divergent citation histories.

Panels A and B are drawings: how improbability is measured (a language model updated year by year, each abstract scored by
the model trained through the year before it) and the three types of citation, with time running upward. Each is a list of
marks in millimetres (boxes, words, arrows, paths), which `render` draws; `panel_improbability` and `panel_types` hold the
lists, so that a box or a word is moved by changing a number. Panel C holds the citation trees of one patent-paper pair
(`citation_tree`) and the two bylines under them, and panels D to G follow the pairs along the improbability of the paper
(`pair_rows`).

The symbols of the two drawings. Panel A: p(w2 | w1, w3) is the probability the model gives to a masked token from the
tokens around it; t0, t1, ... are the years the models are trained through, up to tn for papers and tk for patents; the
broad arrows carry the pseudo-perplexity of an abstract. Panel B: t-1 to t2 order the
references, the focal document, its first citing documents and three later ones in time; cf, ce and cg are those three, one
of each type; ei and ej are the numbers of earlier citing documents and of references that a citing document cites.

`draw` builds the whole figure from the tables of data/figure1; `panel_a`, `panel_b`, `panel_c` and `panels_d_to_g` draw
the parts alone. The type sizes of the figure are those of `pair_rows` (ROW_TYPE), not those of `style.py`.
"""
import re

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle, Wedge

from .citation_tree import DESCENT, FOCAL_COLOR, TREE_COLOR, draw_tree, generations, summary, tree_of
from .pair_rows import MM, ROW_TYPE, ROW_W, axis_of, figure1_panels, grid_geometry, grid_panels, row_style
from .style import CITATION_TYPE, INK, PAPER, PATENT, text_width_mm

TYPE_NAMES = {kind: name for kind, (name, _) in CITATION_TYPE.items()}
TYPE_COLORS = {kind: colour for kind, (_, colour) in CITATION_TYPE.items()}
MAIN_NAMES = {'paper': 'Papers', 'patent': 'Paired patents'}        # the two documents as Figure 3 names them
EMPHASIS = 'Top 5%'                                                 # the cutoff that panels E and G bring forward

F1_MUTED, F1_SOFT = '#666666', '#F4F4F4'              # the second-order words; the ground of a group
F1_REF, F1_FOCAL = '#A6A6A6', '#3A3A3A'               # the concept drawing: references and earlier citers; the focal document
F1_A_SIZE, F1_B_SIZE = (124.0, 50.0), (50.0, 40.0)    # mm: panel A with its head; the drawing of panel B


def tint(color, share):
    """The colour mixed with white: `share` of the colour."""
    return matplotlib.colors.to_hex(1 - share * (1 - np.array(matplotlib.colors.to_rgb(color))))


def runs_of(parts, color=INK, bold=False):
    """Words as runs of one style each. parts: words, or a list of (words, colour, bold). In the words, *...* is italic and
    _{...} a subscript."""
    if isinstance(parts, str):
        parts = [(parts, color, bold)]
    runs = []
    for words, c, b in parts:
        for k, piece in enumerate(re.split(r'_\{(.*?)\}', words)):               # the odd pieces are subscripts
            for j, bit in enumerate(piece.split('*')):                             # the odd bits are italic
                if bit:
                    runs.append(dict(t=bit, c=c, b=bool(b), i=j % 2 == 1, sub=k % 2 == 1))
    return runs


def box(x, y, w, h, fill='#FFFFFF', edge=INK, lw=0.6, r=0.9, words=None, size=5.8, color=INK, bold=False):
    """A box with rounded corners (lower left corner, width, height), with words in its middle."""
    return dict(k='box', x=x, y=y, w=w, h=h, fill=fill, edge=edge, lw=lw, r=r, runs=runs_of(words, color, bold) if words else [], size=size)


def text(x, y, words, size=5.8, color=INK, ha='center', bold=False):
    """One line of words; y is the middle of its capitals."""
    return dict(k='text', x=x, y=y, runs=runs_of(words, color, bold), size=size, ha=ha)


def arrow(a, b, color=INK, lw=0.6, both=False, dots=False, via=None, head=1.0):
    """A line from a to b with a head at b (at both ends: both); via: the control point of a curved one."""
    return dict(k='arrow', p=[list(a)] + ([list(via)] if via is not None else []) + [list(b)], color=color, lw=lw, both=both, dots=dots, head=head)


def path(points, fill=None, edge=INK, lw=0.6, closed=False, dashes=False):
    """Straight segments through the points: a line, or a filled outline (closed)."""
    return dict(k='path', p=[list(p) for p in points], fill=fill, edge=edge, lw=lw, closed=closed, dashes=dashes)


def oval(cx, cy, w, h, fill, edge=None, lw=0.6):
    """An ellipse centred at (cx, cy), w wide and h high."""
    return dict(k='oval', x=cx - w / 2, y=cy - h / 2, w=w, h=h, fill=fill, edge=edge, lw=lw)


def cylinder(cx, y, w, h, color, words):
    """A year's corpus of abstracts: a cylinder centred at cx with its foot at y."""
    return dict(k='cyl', x=cx - w / 2, y=y, w=w, h=h, fill=tint(color, .2), top=tint(color, .42), edge=color, lw=0.6, runs=runs_of(words), size=5.6)


def page(x, y, w, h, color, seal=False, lw=0.7):
    """A document: a page with a folded corner and lines of text (a paper); with a seal and its ribbons, a patent."""
    c = 0.3 * w
    m = [path([(x, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h)], fill='#FFFFFF', edge=color, lw=lw, closed=True),
         path([(x + w - c, y + h), (x + w - c, y + h - c), (x + w, y + h - c)], edge=color, lw=lw)]
    for i, f in enumerate((0.76, 0.6, 0.44) if seal else (0.76, 0.6, 0.44, 0.28)):
        m.append(path([(x + 0.18 * w, y + f * h), (x + (0.52 if i == 0 else 0.82) * w, y + f * h)], edge=color, lw=lw))
    if seal:
        sx, sy, r = x + 0.33 * w, y + 0.2 * h, 0.17 * w
        m += [path([(sx, sy), (sx + s * 0.85 * r, sy - 2.3 * r)], edge=color, lw=2.2 * lw) for s in (-1, 1)]
        m += [oval(sx, sy, 2 * r, 2 * r, fill=color, edge='#FFFFFF', lw=0.5), path([(x + 0.62 * w, y + 0.24 * h), (x + 0.82 * w, y + 0.24 * h)], edge=color, lw=lw)]
    return m


def panel_head(letter_, title, lines=(), height=50.0, indent=5.0, sizes=(9, 7, 6.5)):
    """A panel's letter, its name and the lines under it, set from the panel's upper left corner as in the row."""
    m = [text(.4, height - 3.3, letter_, sizes[0], color='#000000', ha='left', bold=True), text(indent, height - 3.3, title, sizes[1], color='#000000', ha='left', bold=True)]
    return m + [text(indent, height - 6.6 - 3.0 * i, line, sizes[2], color='#000000', ha='left') for i, line in enumerate(lines)]


def panel_improbability():
    """Panel A: the learning task at the left; a row of yearly models for papers and one for patents, each model updated with
    the abstracts of its year; at the right the two documents of a pair, each scored by the model trained through the year
    before it. Marks in mm from the panel's lower left corner (the panel is F1_A_SIZE)."""
    m = [box(1.0, 3.0, 25.5, 39.4, fill=F1_SOFT, edge=None, r=1.4),                      # the learning task
         box(84.4, 9.2, 9.2, 30.3, fill=F1_SOFT, edge=None, r=1.4),                      # the pair
         text(13.75, 39.3, 'Masked-token', 6.0, bold=True), text(13.75, 36.7, 'prediction', 6.0, bold=True),
         text(13.75, 32.4, '*p*(*w*_{2} | *w*_{1}, *w*_{3})', 6.0), arrow((13.75, 27.8), (13.75, 30.6), lw=0.5),
         box(3.2, 19.0, 21.1, 8.4), text(13.75, 25.0, 'Bidirectional', 5.8), text(13.75, 22.7, 'encoder (BERT)', 5.8),
         arrow((6.2, 20.4), (21.3, 20.4), lw=0.5, both=True)]
    for x, word, w in ((6.4, '*w*_{1}', 4.2), (13.75, '[MASK]', 8.4), (21.1, '*w*_{3}', 4.2)):
        m += [box(x - w / 2, 11.2, w, 3.8, fill='#DADADA' if word == '[MASK]' else '#FFFFFF', edge='#9A9A9A', lw=0.5, r=0.7, words=word, size=5.6),
              arrow((x, 15.4), (x, 18.6), lw=0.5)]
    m.append(text(13.75, 7.4, 'tokens of an abstract', 5.4, color=F1_MUTED))
    rows = [dict(y=20.8, color=PAPER, name='Papers', clock='publication year (OpenAlex)', last='*n*', doc='Paper', verb='published in', seal=False, label=20.4),
            dict(y=0.0, color=PATENT, name='Patents', clock='filing year (PatentsView)', last='*k*', doc='Paired patent', verb='filed in', seal=True, label=7.6)]
    for row in rows:
        c, y, mid = row['color'], row['y'], row['y'] + 14.2
        m.append(text(29.0, y + 20.4, [(row['name'], c, True), (f"  abstracts of each {row['clock']}", F1_MUTED, False)], 6.0, ha='left'))
        for bx, sub in ((29.0, '0'), (45.0, '1'), (67.5, row['last'])):
            m += [box(bx, y + 11.4, 12.0, 5.6, edge=c, lw=0.7, words=f'BERT *t*_{{{sub}}}'), cylinder(bx + 6.0, y + 3.0, 8.4, 4.6, c, f'*t*_{{{sub}}}'),
                  arrow((bx + 6.0, y + 8.2), (bx + 6.0, y + 11.1), color=c, lw=0.5)]
        m += [arrow((a, mid), (b, mid)) for a, b in ((41.3, 44.7), (57.3, 60.3), (64.1, 67.2), (79.8, 85.6))]      # the weights carried forward; then scoring
        m += [text(62.2, mid, '···', 6.5), text(62.2, y + 5.3, '···', 6.5, color=c)]
        tip, half, wing = 108.2, 2.8, 3.9                                                                           # the score: a broad arrow, two lines high
        m.append(path([(94.4, mid - half), (tip - 3.0, mid - half), (tip - 3.0, mid - wing), (tip, mid), (tip - 3.0, mid + wing), (tip - 3.0, mid + half),
                       (94.4, mid + half)], fill=tint(c, .24), edge=None, closed=True))
        m += page(86.0, mid - 3.75, 6.0, 7.5, c, seal=row['seal'])
        m += [text(84.4, y + row['label'], [(row['doc'], c, True), (f" {row['verb']} *t*_{{{row['last']}+1}}", INK, False)], 5.8, ha='left'),
              text(100.2, mid + 1.15, 'pseudo-', 5.6), text(100.2, mid - 1.15, 'perplexity', 5.6), text(109.2, mid + 1.35, row['doc'].split()[-1].capitalize(), 6.2, color=c, ha='left', bold=True),
              text(109.2, mid - 1.35, 'improbability', 6.2, color=c, ha='left', bold=True)]
    m += [path([(89.0, 18.65), (89.0, 30.55)], lw=0.6, dashes=True), text(91.0, 26.1, 'Patent–paper pair', 5.8, ha='left', bold=True),
          text(91.0, 23.5, 'one discovery written twice', 5.6, color=F1_MUTED, ha='left')]
    return m


def panel_types():
    """Panel B, the citation types, with time running upward: the focal document (diamond), its references below it, the
    documents that cite it above it, and at the top three later citers, one of each type. A Foundation citer cites more of
    the earlier citers than of the references (three solid lines to one dotted), an Extension citer more of the references
    (three to one), a Generalization citer neither. Marks in mm from the lower left corner of F1_B_SIZE."""
    F, E, G = (TYPE_COLORS[t] for t in 'FEG')
    refs = [(13.8, 7.6), (18.2, 5.7), (22.9, 4.8), (28.2, 6.1), (32.5, 8.1)]
    early = [(14.1, 24.3), (18.2, 25.6), (22.9, 26.8), (27.6, 25.6), (31.4, 24.2)]
    focal, d, node = (22.9, 16.0), 3.0, 1.0                                                            # the diamond's half-diagonal; a node's radius
    sf, se, sg = (9.2, 32.0), (36.4, 32.0), (43.0, 32.0)

    def toward(a, b, r):                                                                               # the point r mm from a on the way to b
        n = np.hypot(b[0] - a[0], b[1] - a[1])
        return (a[0] + (b[0] - a[0]) * r / n, a[1] + (b[1] - a[1]) * r / n)

    def edge(p, gap=0.3):                                                                              # where the way from the diamond's centre to p leaves it
        ux, uy = toward((0.0, 0.0), (p[0] - focal[0], p[1] - focal[1]), 1.0)
        r = d / (abs(ux) + abs(uy)) + gap
        return (focal[0] + ux * r, focal[1] + uy * r)

    bow = lambda a, b, k: ((a[0] + b[0]) / 2 - k * (b[1] - a[1]), (a[1] + b[1]) / 2 + k * (b[0] - a[0]))      # a control point beside the chord
    m = [arrow((3.6, 2.6), (3.6, 38.6), color='#000000', lw=0.8)]                                      # time
    for y, sub in ((6.5, '−1'), (16.0, '0'), (25.3, '1'), (32.0, '2')):
        m += [path([(3.0, y), (4.2, y)], edge='#000000', lw=0.6), text(2.5, y, f'*t*_{{{sub}}}', 6.0, color='#000000', ha='right')]
    for i, r in enumerate(refs):                                                                       # the focal document's references
        via = bow(focal, r, 0.10 * (i - 2) / 2)
        m.append(arrow(edge(via), toward(r, via, node + 0.5), color=F1_REF, lw=1.3, via=via))
    for i, c in enumerate(early):                                                                      # the documents that cite it
        via = bow(c, focal, 0.10 * (i - 2) / 2)
        m.append(arrow(toward(c, via, node + 0.2), edge(via, 0.5), color=F1_REF, lw=1.3, via=via))
    m.append(arrow((8.5, 30.9), toward(refs[0], (5.2, 17.5), node + 0.5), color=F, lw=1.5, dots=True, via=(5.2, 17.5)))     # Foundation: one reference,
    for c, k in zip(early[:3], (0.10, 0.16, 0.22)):                                                    # three earlier citers
        via = bow(sf, c, k)
        m.append(arrow((sf[0] + 0.5, sf[1] - 1.0), toward(c, via, node + 0.5), color=F, lw=1.5, via=via))
    m.append(arrow((se[0] - 1.0, se[1] - 0.2), toward(early[2], (30.0, 31.2), node + 0.5), color=E, lw=1.5, dots=True, via=(30.0, 31.2)))   # Extension: one earlier
    for i, (r, via) in enumerate(zip(refs[2:], ((40.0, -1.5), (40.5, 3.5), (39.2, 19.5)))):            # citer, three references
        m.append(arrow((se[0] + 0.35 * (i - 1), se[1] - 1.0), toward(r, via, node + 0.5), color=E, lw=1.5, via=via))
    for start, via, c in (((sf[0], sf[1] - 1.0), (10.0, 19.0), F), ((sg[0], sg[1] - 1.0), (42.4, 16.4), G), ((se[0] - 0.4, se[1] - 1.0), (35.4, 20.6), E)):
        m.append(arrow(start, edge(via), color=c, lw=3.2, via=via))                                    # each later citer cites the focal document
    m += [oval(x, y, 2 * node, 2 * node, fill=F1_REF) for x, y in refs + early]
    m.append(path([(focal[0] - d, focal[1]), (focal[0], focal[1] + d), (focal[0] + d, focal[1]), (focal[0], focal[1] - d)], fill=F1_FOCAL, edge=None, closed=True))
    for (x, y), c, name, rule, dx in ((sf, F, 'f', '(*e*_{*i*} > *e*_{*j*})', 0.8), (se, E, 'e', '(*e*_{*i*} < *e*_{*j*})', -1.6), (sg, G, 'g', '(*e*_{*i*} = *e*_{*j*} = 0)', 1.2)):
        m += [path([(x - 1.0, y - 1.0), (x + 1.0, y - 1.0), (x + 1.0, y + 1.0), (x - 1.0, y + 1.0)], fill=c, edge=None, closed=True),
              text(x + 0.3, y + 3.2, f'*c*_{{*{name}*}}', 7.5, color=c, bold=True), text(x + dx, y + 5.9, rule, 5.6, color=c)]
    m += [text(22.9, 2.3, '*e*_{*j*}', 6.5, color=F1_REF), text(22.9, 30.3, '*e*_{*i*}', 6.5, color=F1_REF)]
    return m


def head_of(lw, scale=1.0):
    """The length and the half-width of an arrow's head (mm), from the width of its line (points)."""
    length = scale * (1.0 + 2.6 * lw * 25.4 / 72)
    return length, 0.32 * length


def render(cv, marks, x0=0.0, y0=0.0, z=2.0):
    """Draw marks on the sheet `cv` (an axes in mm) in their order, the panel's lower left corner at (x0, y0)."""
    fig, pt = cv.figure, 25.4 / 72
    rd = fig.canvas.get_renderer()
    font = lambda r, size: dict(fontsize=size * (0.68 if r['sub'] else 1.0), fontweight='bold' if r['b'] else 'normal', fontstyle='italic' if r['i'] else 'normal')

    def measure(words, **style):
        t = cv.text(0, 0, words, **style)
        w = t.get_window_extent(rd).width / fig.dpi * 25.4
        t.remove()
        return w

    def advance(r, size):                                # a run's width, its outer spaces counted
        style, core = font(r, size), r['t'].strip(' ')
        space = measure('n n', **style) - measure('nn', **style)
        lead, trail = len(r['t']) - len(r['t'].lstrip(' ')), len(r['t']) - len(r['t'].rstrip(' '))
        return lead * space, (measure(core, **style) if core else 0.0), (trail * space if core else 0.0)

    def words(x, y, runs, size, ha, zo):
        sized = [advance(r, size) for r in runs]
        x = x - sum(sum(s) for s in sized) * {'left': 0.0, 'center': 0.5, 'right': 1.0}[ha]
        for r, (lead, core, trail) in zip(runs, sized):
            if r['t'].strip(' '):
                cv.text(x + lead, y - (0.36 + (0.22 if r['sub'] else 0.0)) * size * pt, r['t'].strip(' '), color=r['c'], ha='left', va='baseline', zorder=zo, **font(r, size))
            x += lead + core + trail

    for i, k in enumerate(marks):
        zo, kind = z + 0.001 * i, k['k']
        if kind == 'box':
            r = k['r']
            cv.add_patch(FancyBboxPatch((x0 + k['x'] + r, y0 + k['y'] + r), k['w'] - 2 * r, k['h'] - 2 * r, boxstyle=f'round,pad={r}', fc=k['fill'] or 'none',
                                        ec=k['edge'] or 'none', lw=k['lw'], zorder=zo))
            if k['runs']:
                words(x0 + k['x'] + k['w'] / 2, y0 + k['y'] + k['h'] / 2, k['runs'], k['size'], 'center', zo + 0.0005)
        elif kind == 'text':
            words(x0 + k['x'], y0 + k['y'], k['runs'], k['size'], k['ha'], zo)
        elif kind == 'oval':
            cv.add_patch(Ellipse((x0 + k['x'] + k['w'] / 2, y0 + k['y'] + k['h'] / 2), k['w'], k['h'], fc=k['fill'] or 'none', ec=k['edge'] or 'none', lw=k['lw'], zorder=zo))
        elif kind == 'cyl':
            cx, y, w, h, e = x0 + k['x'] + k['w'] / 2, y0 + k['y'], k['w'], k['h'], 0.36 * k['h']
            cv.add_patch(Ellipse((cx, y + e / 2), w, e, fc=k['fill'], ec=k['edge'], lw=k['lw'], zorder=zo))
            cv.add_patch(Rectangle((cx - w / 2, y + e / 2), w, h - e, fc=k['fill'], ec='none', zorder=zo + 0.0001))
            for s in (-1, 1):
                cv.plot([cx + s * w / 2] * 2, [y + e / 2, y + h - e / 2], color=k['edge'], lw=k['lw'], zorder=zo + 0.0002, solid_capstyle='butt')
            cv.add_patch(Ellipse((cx, y + h - e / 2), w, e, fc=k['top'], ec=k['edge'], lw=k['lw'], zorder=zo + 0.0003))
            words(cx, y + (h - e) / 2 + 0.1, k['runs'], k['size'], 'center', zo + 0.0005)
        elif kind == 'path':
            p = np.array(k['p'], float) + (x0, y0)
            if k['closed']:
                cv.add_patch(Polygon(p, closed=True, fc=k['fill'] or 'none', ec=k['edge'] or 'none', lw=k['lw'], joinstyle='round', zorder=zo))
            else:
                cv.plot(p[:, 0], p[:, 1], color=k['edge'], lw=k['lw'], ls=(0, (2.2, 1.6)) if k['dashes'] else '-', solid_capstyle='round', solid_joinstyle='round',
                        zorder=zo)
        elif kind == 'arrow':
            p = np.array(k['p'], float) + (x0, y0)
            if len(p) == 3:                              # a curve: its points
                t = np.linspace(0, 1, 60)[:, None]
                p = (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * p[1] + t ** 2 * p[2]
            length, half = head_of(k['lw'], k['head'])
            for end in ([-1, 0] if k['both'] else [-1]):  # a head at the end (and at the start); the line stops at its base
                q = p[::-1] if end == 0 else p
                far = np.hypot(*(q - q[-1]).T)
                keep = far > length
                keep[-1] = False
                at = q[keep][-1] if keep.any() else q[0]
                u = (q[-1] - at) / np.hypot(*(q[-1] - at))
                base, n = q[-1] - u * length, np.array([-u[1], u[0]])
                cv.add_patch(Polygon([q[-1], base + n * half, base - n * half], closed=True, fc=k['color'], ec='none', zorder=zo + 0.0005))
                q = np.vstack([q[keep], base])
                p = q[::-1] if end == 0 else q
            style = dict(ls=(0, (0.01, 2.0)), dash_capstyle='round') if k['dots'] else dict(solid_capstyle='butt')
            cv.plot(p[:, 0], p[:, 1], color=k['color'], lw=k['lw'], zorder=zo, **style)


F1_TOP, F1_GAP = 50.0, 1.0                            # mm: the band of panels A and B; the space under it
F1_B_X = 126.5                                        # mm: where panel B starts (panel A takes the width before it)
F1_TREES = {'paper': (1.5, 30.0, 0.6), 'patent': (34.0, 55.0, 1.1)}     # each tree's axes: left edge, width (mm), half-width (leaf lengths)
F1_PEOPLE_H = 15.0                                    # mm: the band under the trees that holds the two bylines
F1_ICON_H = 2.3                                       # mm: the height of a person on the bylines
HEAD_SIZES = (ROW_TYPE['letter'], ROW_TYPE['title'], ROW_TYPE['annot'])
LOWER = grid_geometry([(None, None, None, kind, None) for kind in ('change', 'ratio', 'change', 'ratio')])     # the four panels D to G: their cells (mm)
CITING = {'paper': ('Paper', 'citing papers'), 'patent': ('Paired patent', 'citing patents')}
F1_DESCENT_LABEL = 2003.5                             # the year beside which the patent's longest line of descent is labelled (a clear place of this tree)


def tree_key(cv, x, y, step=2.95):
    """The key of the citation trees, its first line at (x, y)."""
    dot = lambda t: dict(color=TREE_COLOR[t], lw=0, marker='o', ms=2.6, markevery=[1], mew=0)       # in the key a citer is a dot (its leaf in the tree)
    rows = [(dot('F'), 'Foundation citer'), (dot('E'), 'Extension citer'), (dot('G'), 'Generalization citer'),
            (dict(color=TREE_COLOR['F'], lw=0.6, alpha=0.7), 'cites an earlier citer'), (dict(color=TREE_COLOR['E'], lw=0.6, alpha=0.85), 'cites a reference'),
            (dict(color=DESCENT, lw=1.5, marker='o', ms=2.6, mew=0), 'longest line of descent')]
    for i, (style, word) in enumerate(rows):
        cv.plot([x, x + 4.2], [y - step * i] * 2, solid_capstyle='round', zorder=4, **style)
        cv.text(x + 5.5, y - step * i, word, fontsize=ROW_TYPE['legend'], color=INK, ha='left', va='center')


def person_icon(cv, x, y, color, z=6):
    """A person, head and shoulders, centred on x with its middle at y (F1_ICON_H mm tall)."""
    s = F1_ICON_H / 2.1
    cv.add_patch(Circle((x, y + 0.52 * s), 0.46 * s, fc=color, ec='white', lw=0.25, zorder=z))
    cv.add_patch(Wedge((x, y - 1.02 * s), 0.92 * s, 0, 180, fc=color, ec='white', lw=0.25, zorder=z))


def scientist_icon(cv, x, y, color=PAPER, z=7):
    """A scientist: a person with a flask at the shoulder."""
    person_icon(cv, x, y, color)
    s, bx, by = F1_ICON_H / 2.1, x + 0.78, y - 1.02
    body = [(-0.15, 1.05), (0.15, 1.05), (0.15, 0.6), (0.5, 0.0), (-0.5, 0.0), (-0.15, 0.6)]
    cv.add_patch(Polygon([(bx + a * s, by + b * s) for a, b in body], closed=True, fc='white', ec=color, lw=0.45, zorder=z, joinstyle='round'))
    fill = [(-0.36, 0.08), (0.36, 0.08), (0.24, 0.3), (-0.24, 0.3)]
    cv.add_patch(Polygon([(bx + a * s, by + b * s) for a, b in fill], closed=True, fc=color, ec='none', zorder=z + 0.1))


def inventor_icon(cv, x, y, color=PATENT, z=7):
    """An inventor: a person with a light bulb beside the head."""
    person_icon(cv, x - 0.25, y, color)
    s, bx, by = F1_ICON_H / 2.1, x + 0.75, y + 0.05
    cv.add_patch(Circle((bx, by + 0.62 * s), 0.36 * s, fc='white', ec=color, lw=0.45, zorder=z))
    cv.add_patch(Rectangle((bx - 0.16 * s, by), 0.32 * s, 0.27 * s, fc=color, ec='none', zorder=z))
    c = np.array([bx, by + 0.62 * s])
    for a in (40, 90, 140):
        u = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
        cv.plot(*zip(c + u * 0.52 * s, c + u * 0.78 * s), color=color, lw=0.45, solid_capstyle='round', zorder=z)


def draw_bylines(fig, cv, bylines, top=F1_PEOPLE_H - 1.3, step=2.75, x_paper=28.0, x_patent=43.5):
    """Under the trees: the paper's authors (each name before a scientist at x_paper mm) and the patent's inventors (each name
    after an inventor at x_patent mm). The people found on both bylines (`same_person`; `link` says how) come first, each pair
    on one row joined by a dotted line, all of them inside one dashed outline; the other people follow in the order of their
    source."""
    size = ROW_TYPE['legend']
    cv.text(x_paper + 1.1, top, "Paper's authors", fontsize=size, color=PAPER, fontweight='bold', ha='right', va='center')
    cv.text(x_patent - 1.1, top, "Patent's inventors", fontsize=size, color=PATENT, fontweight='bold', ha='left', va='center')
    paper = bylines[bylines.document == 'paper'].sort_values('position')
    linked = paper[paper.same_person.notna()]
    paper = pd.concat([linked, paper[paper.same_person.isna()]])
    patent = bylines[bylines.document == 'patent'].sort_values('position')
    rank = {p: i for i, p in enumerate(linked.same_person)}
    patent = patent.assign(_r=patent.person.map(rank).fillna(len(rank) + patent.position)).sort_values('_r')
    at = {}
    for side, rows, x in (('paper', paper, x_paper), ('patent', patent, x_patent)):
        for i, r in enumerate(rows.itertuples()):
            y = top - step * (i + 1) - 0.35
            if side == 'paper':
                scientist_icon(cv, x, y)
                cv.text(x - 1.7, y, r.name, fontsize=size, color=INK, ha='right', va='center')
            else:
                inventor_icon(cv, x, y)
                cv.text(x + 1.9, y, r.name, fontsize=size, color=INK, ha='left', va='center')
            at[r.person] = y
    for r in linked.itertuples():
        cv.plot([x_paper + 1.9, x_patent - 1.9], [at[r.person], at[r.same_person]], color=F1_MUTED, lw=0.6, ls=(0, (1, 1.2)), solid_capstyle='round', zorder=5)
    if len(linked):
        ys = [at[p] for p in linked.person]
        left = x_paper - 1.7 - max(text_width_mm(fig, n, size) for n in linked.name) - 1.2
        right = x_patent + 1.9 + max(text_width_mm(fig, n, size) for n in patent[patent.person.isin(linked.same_person)].name) + 1.2
        lo, hi = min(ys) - 1.55, max(ys) + 1.45
        cv.add_patch(FancyBboxPatch((left, lo), right - left, hi - lo, boxstyle='round,pad=0,rounding_size=1.4', fc='none', ec=F1_MUTED,
                                    lw=0.6, ls=(0, (2.2, 1.4)), zorder=4))
        cv.text(right + 1.2, hi - 1.2, 'the same people:', fontsize=size, color=F1_MUTED, ha='left', va='center')
        cv.text(right + 1.2, hi - 1.2 - step, 'scientist–inventors', fontsize=size, color=F1_MUTED, ha='left', va='center')


def trees_span(trees, maxd, height, guess):
    """The years the two trees span together when they are drawn `height` mm tall on common limits: a leaf rises above its
    year by its length, which is set in mm, so the span is read from the trees drawn once on a scratch figure."""
    scratch, spans = plt.figure(), []
    for side, (_, width, half) in F1_TREES.items():
        got = {}
        draw_tree(scratch.add_subplot(), trees[side], side, height, width, maxd, xlim=(-half, half), ylim=guess, out=got)
        spans.append((got['bottom'], got['top']))
    plt.close(scratch)
    return min(lo for lo, _ in spans) - 0.6, max(hi for _, hi in spans) + 0.3


def sheet(width, height):
    """An empty figure of width x height mm and an axes over it in mm from its lower left corner, for the marks."""
    row_style()
    fig = plt.figure(figsize=(width * MM, height * MM))
    cv = fig.add_axes([0, 0, 1, 1])
    cv.set_xlim(0, width)
    cv.set_ylim(0, height)
    cv.axis('off')
    return fig, cv


def draw_a(cv, x, y):
    """Panel A, its lower left corner at (x, y) mm."""
    render(cv, panel_head('A', 'Improbability', height=F1_TOP, sizes=HEAD_SIZES) + panel_improbability(), x, y)


def draw_b(cv, x, y, right):
    """Panel B: its head from (x, y) mm, its drawing set against the edge at `right` mm."""
    names = [(TYPE_NAMES[t] + ('   ' if t != 'G' else ''), TYPE_COLORS[t], True) for t in 'FEG']
    render(cv, panel_head('B', 'Citation types', height=F1_TOP, sizes=HEAD_SIZES) + [text(5.0, F1_TOP - 6.6, names, ROW_TYPE['annot'], ha='left')], x, y)
    render(cv, panel_types(), right - 1.0 - F1_B_SIZE[0], y + F1_TOP - 9.0 - F1_B_SIZE[1])


def draw_trees(fig, cv, nodes, links, documents, low, size, bylines=None):
    """Panel C in the lower left of a figure of `size` mm whose lower band is `low` mm high: the citation trees of the paper
    and of the paired patent on common scales under one letter, each under its head (the document, its improbability decile,
    its citing documents in all and by type), the two focal documents joined by a dotted line, and under the trees the two
    bylines (when `bylines` is given)."""
    W, H = size
    documents = documents.set_index('document')
    trees = {side: tree_of(nodes[nodes.document == side], links[links.document == side]) for side in F1_TREES}
    maxd = max(max(generations(cit, cc)[0].values(), default=0) for cit, _, cc, _, _ in trees.values()) or 1
    ay, ah = 2.0 + F1_PEOPLE_H, low - 2.0 - F1_PEOPLE_H - 16.5          # the trees' axes: foot and height (mm), under the heads, over the bylines
    years = trees_span(trees, maxd, ah, trees_span(trees, maxd, ah, (1970.0, 2030.0)))
    drawn = {}
    for side, (x, width, half) in F1_TREES.items():
        ax = fig.add_axes([x / W, ay / H, width / W, ah / H])
        drawn[side] = {}
        drawn[side]['counts'] = draw_tree(ax, trees[side], side, ah, width, maxd, xlim=(-half, half), ylim=years, out=drawn[side])
    per_year, per_leaf = ah / (years[1] - years[0]), F1_TREES['patent'][1] / (2 * F1_TREES['patent'][2])
    for letter_, side, x in (('C', 'paper', 0.0), ('', 'patent', F1_TREES['patent'][0] - 0.8)):     # one letter for the two trees
        k, (title, citers) = drawn[side]['counts'], CITING[side]
        lines = (documents.name[side], f'improbability decile {int(documents.improbability_decile[side])}', f"{k['citers']:,} {citers}")
        n = summary(trees[side])                                        # the citing documents by type (one tied between two counts half for each)
        by_type = {'F': n['foundation'], 'E': n['extension'], 'G': n['generalization']}
        tx, ty = (10.0, low - 15.6) if side == 'paper' else (38.4, low - 6.6)   # under the paper's lines; beside the patent's
        counts = [text(tx, ty - 3.0 * i, f'{by_type[t]:,g} {TYPE_NAMES[t]}', 6.2, color=TYPE_COLORS[t], ha='left') for i, t in enumerate('FEG')]
        render(cv, panel_head(letter_, title, lines, height=low, indent=10.0, sizes=HEAD_SIZES) + counts
               + page(4.8, low - 8.6, 4.2, 5.4, FOCAL_COLOR[side], seal=side == 'patent', lw=0.6), x, 0.0)
    tree_key(cv, 2.6, low - 32.0)
    if bylines is not None:
        draw_bylines(fig, cv, bylines)
    # the depth of each lineage, said beside its longest line of descent; the roots named once
    to_mm = lambda side, p: (F1_TREES[side][0] + (p[0] + F1_TREES[side][2]) * per_leaf, ay + (p[1] - years[0]) * per_year)
    # the patent-paper pair: the two focal documents joined by a dotted line, as panel A joins the paper and the patent
    (px, py), (qx, qy) = to_mm('paper', drawn['paper']['focal']), to_mm('patent', drawn['patent']['focal'])
    cv.plot([px + 1.3, qx - 1.3], [py, qy], color=INK, lw=0.7, ls=(0, (1, 1.3)), solid_capstyle='round', dash_capstyle='round', zorder=3)
    cv.text(37.0, py + 1.4, 'patent–paper pair', fontsize=ROW_TYPE['legend'], color=INK, ha='center', va='bottom', zorder=3)
    said = lambda side: f"generation {drawn[side]['counts']['deepest_generation']}"
    if len(drawn['paper']['chain']):
        ex, ey = to_mm('paper', drawn['paper']['chain'][-1])
        cv.text(ex + 1.3, ey, said('paper'), fontsize=ROW_TYPE['legend'], color=DESCENT, ha='left', va='center', zorder=12)
    chain = drawn['patent']['chain']
    ex, ey = to_mm('patent', chain[np.abs(chain[:, 1] - F1_DESCENT_LABEL).argmin()])
    cv.annotate(said('patent'), xy=(ex + 0.5, ey), xytext=(ex + 8.0, ey - 5.5), fontsize=ROW_TYPE['legend'], color=DESCENT, ha='left', va='center',
                arrowprops=dict(arrowstyle='-', color=DESCENT, lw=0.5, shrinkA=1, shrinkB=1), zorder=12)
    rx, ry = to_mm('patent', (drawn['patent']['roots'][:, 0].max(), drawn['patent']['roots'][:, 1].min()))
    cv.text(rx + 1.5, ry + 1.0, 'references', fontsize=ROW_TYPE['legend'], color=F1_MUTED, ha='left', va='center')


def panel_a():
    """Panel A alone."""
    fig, cv = sheet(*F1_A_SIZE)
    draw_a(cv, 0.0, 0.0)
    return fig


def panel_b():
    """Panel B alone."""
    width = ROW_W - F1_B_X
    fig, cv = sheet(width, F1_TOP)
    draw_b(cv, 0.0, 0.0, width)
    return fig


def panel_c(nodes, links, documents, bylines=None):
    """Panel C alone, at its size in the figure (the lower band is as high as the four panels beside it)."""
    width, height = ROW_W - LOWER['width'], LOWER['height']
    fig, cv = sheet(width, height)
    draw_trees(fig, cv, nodes, links, documents, height, (width, height), bylines)
    return fig


def panels_d_to_g(lines, tops, smooth=True):
    """Panels D to G alone: the pairs along the paper's improbability; smooth: the lines as smoothing splines, as in the
    figure (the dots are the estimates)."""
    fig, _ = sheet(LOWER['width'], LOWER['height'])
    grid_panels(fig, figure1_panels(tops), smooth, axis_of(lines, names=MAIN_NAMES), emphasis=EMPHASIS)
    return fig


def tree_table(nodes, links):
    """The two trees of panel C in numbers, one row a document."""
    rows = [dict(document=side, **summary(tree_of(nodes[nodes.document == side], links[links.document == side]))) for side in ('paper', 'patent')]
    return pd.DataFrame(rows).set_index('document')


def draw(lines, tops, nodes, links, documents, bylines=None):
    """Figure 1 from the tables of data/figure1: A (improbability) and B (the citation types) above; C (the citation trees
    of the example pair, the two bylines under them) beside D to G (the pairs along the paper's improbability) below.
    Returns the figure (180 x 165 mm)."""
    W, H = float(ROW_W), F1_TOP + F1_GAP + LOWER['height']
    fig, cv = sheet(W, H)
    draw_a(cv, 0.0, H - F1_TOP)
    draw_b(cv, F1_B_X, H - F1_TOP, W)
    draw_trees(fig, cv, nodes, links, documents, LOWER['height'], (W, H), bylines)
    grid_panels(fig, figure1_panels(tops), True, axis_of(lines, names=MAIN_NAMES), origin=(W - LOWER['width'], 0.0), size=(W, H), emphasis=EMPHASIS)
    return fig
