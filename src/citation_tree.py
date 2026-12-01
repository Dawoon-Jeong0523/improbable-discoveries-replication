"""The citation tree of a document.

The trunk is time and carries the focal document (a diamond). Its references hang below it as roots, at their years. Every
document that cites it is a leaf at its year (the publication year of a paper, the filing year of a patent), in the colour
of its citation type. A citing document tied between Foundation and Extension, which counts half for each, is drawn in
Foundation's colour.

The length of a leaf is the generation of its citing document in the lineage: 0 when it cites no earlier citing document,
otherwise one more than the highest generation among the earlier citing documents it cites. Earlier means of an earlier
year, or of the same year with a smaller identifier; the identifiers are compared as text, so that '10000000' comes before
'4830006'. A citation of a citing document that is not earlier adds no generation (the patent's tree of Figure 1 holds such
citations).

Thin lines join a citing document to every citing document it cites, earlier or not (in its own colour), and to the
references of the focal document it cites; the heavy line is the longest line of descent.

`tree_of` takes one tree from the tables of its nodes and links, `generations` gives every citing document its generation,
`draw_tree` draws the tree on an axes and `summary` counts it. Figure 1 C and D and the figure of the five pairs in
Supplementary section S5 are drawn with them.
"""
import numpy as np
from matplotlib.collections import LineCollection

from .style import CITATION_TYPE, PAPER, PATENT

CODE = {'foundation': 'F', 'extension': 'E', 'generalization': 'G', 'foundation and extension': 'T'}
# a citing document tied between Foundation and Extension (T) is drawn as Foundation; R: a reference
TREE_COLOR = {'F': CITATION_TYPE['F'][1], 'E': CITATION_TYPE['E'][1], 'G': CITATION_TYPE['G'][1], 'T': CITATION_TYPE['F'][1], 'R': '#8A8A8A'}
FOCAL_COLOR = {'paper': PAPER, 'patent': PATENT}
DESCENT = '#063D10'                                   # the deepest line of descent
# a tree with more than 100 citers: its lines are faint, so that the citing documents (the dots at the leaves' tips) show
FAINT = dict(leaf=0.5, to_reference=0.07, to_citer=0.03, to_citer_many=0.012)


def bezier(a, c, b, n=24):
    """Points of the quadratic curve from a to b with the control point c."""
    t = np.linspace(0, 1, n)[:, None]
    return (1 - t) ** 2 * np.asarray(a) + 2 * (1 - t) * t * np.asarray(c) + t ** 2 * np.asarray(b)


def tree_of(nodes, links):
    """One tree from the tables of its nodes and links: the citing documents (their type as a letter: F, E, G, or T for one
    tied between Foundation and Extension), the references (one without a year would be left out; the tables of this folder
    hold none), the citations from a citing document to another citing document and to a reference, and the year of the focal
    document."""
    nodes = nodes.assign(type=nodes.citation_type.map(CODE))
    citing = nodes[nodes.role == 'citing document']
    references = nodes[(nodes.role == 'reference') & nodes.year.notna()]
    to = lambda role: links.loc[links.cited_role == role, ['citing', 'cited']]
    return citing, references, to('citing document'), to('reference'), int(nodes.year[nodes.role == 'focal document'].iloc[0])


def generations(cit, cc):
    """Each citing document's generation in the lineage, and the longest line of descent. cit: the citing documents (node,
    year); cc: the citations among them (citing, cited). The generation is 0 when the document cites no earlier citing
    document, else one more than the highest generation among the earlier citing documents it cites. Earlier: of an earlier
    year, or of the same year with a smaller `node`, the nodes compared as text; a citation of a document that is not earlier
    is left aside. Returns ({node: generation}, the nodes of the longest line from its first document to its last). Among
    lines of equal length the one that ends earliest in the order is taken, and each step goes back to the earlier document
    of the highest generation, the earliest in the order among equals."""
    order = {n: i for i, n in enumerate(cit.sort_values(['year', 'node']).node)}
    up = cc[np.array([order[d] < order[c] for c, d in zip(cc.citing, cc.cited)], dtype=bool)].groupby('citing').cited.agg(list)
    depth, prev = {}, {}
    for n in sorted(order, key=order.get):
        cands = [(depth[d], -order[d], d) for d in up.get(n, []) if d in depth]
        if cands:
            b, _, d = max(cands)
            depth[n], prev[n] = b + 1, d
        else:
            depth[n] = 0
    chain = []
    if depth:
        n = max(depth, key=lambda k: (depth[k], -order[k]))
        chain = [n]
        while chain[-1] in prev:
            chain.append(prev[chain[-1]])
    return depth, chain[::-1]


def draw_tree(ax, tree, document, height_mm, width_mm, maxd, xlim=None, ylim=None, out=None, root_span=None, raster_over=20000):
    """One citation tree on `ax`. tree: what tree_of returns; document: 'paper' or 'patent' (the colour of the trunk).
    height_mm, width_mm: the printed size of the tree (of ylim and xlim when they are given: trees that share their limits
    and sizes share their scales, year for year and leaf for leaf). maxd: the number of generations a full leaf stands for.
    out: a dict that receives the positions of the longest line of descent (`chain`), of the roots (`roots`) and of the focal
    document, the Foundation share and the years the tree spans. root_span: references older than this many years before
    the focal document are drawn at that depth (a long past would leave the crown no room). The thin lines of a tree with
    more than `raster_over` of them are drawn as a picture inside the figure (a PDF would hold every one of them). Returns
    the numbers of citing documents, of citations among them and to the references, and of generations."""
    cit, refs, cc, cr, y0 = tree
    if root_span is not None:
        refs = refs.assign(year=refs.year.clip(lower=y0 - root_span))
    top = (cit.year.max() if len(cit) else y0) + 0.8
    bottom = (refs.year.min() if len(refs) else y0 - 1) - 0.8
    span = top - bottom
    dense = len(cit) > 100
    depth, chain = generations(cit, cc)
    on_chain = set(chain) if len(chain) > 1 else set()
    mm_per_year = height_mm / (ylim[1] - ylim[0] if ylim else span)
    mm_per_x = width_mm / (xlim[1] - xlim[0] if xlim else 2.2)
    rise = np.tan(np.radians(16)) * mm_per_x / mm_per_year          # years of rise per unit of leaf length (a 16 degree frond)
    typ = dict(zip(cit.node, cit.type))
    # leaves: one per citer at its year, its length the citer's generation in the lineage; the deepest line on the right
    tip, base = {}, {}
    for yr, grp in cit.sort_values(['year', 'type', 'node']).groupby('year'):
        n, k = len(grp), 0
        for i, r in enumerate(grp.itertuples()):
            if r.node in on_chain:
                s = 1
            else:
                s = 1 if k % 2 == 0 else -1
                k += 1
            y = yr + (0.0 if n == 1 else (i / (n - 1) - 0.5) * min(0.8, max(0.06 * n, 1.3 * (n - 1) / mm_per_year)))   # 1.3 mm apart at least
            L = 0.12 + 0.86 * depth[r.node] / maxd
            base[r.node], tip[r.node] = (0.0, y), (s * L, y + rise * L)
    # roots: the references at their years, alternating
    rpos = {}
    for yr, grp in refs.sort_values(['year', 'node']).groupby('year'):
        step = min(0.13, 0.55 / max(1, (len(grp) - 1) // 2))            # the references of a year side by side, within 0.85 of the trunk
        for i, r in enumerate(grp.itertuples()):
            s = 1 if (i + int(yr)) % 2 == 0 else -1
            rpos[r.node] = (s * (0.3 + step * (i // 2)), float(yr))
    trunk = FOCAL_COLOR[document]
    ax.plot([0, 0], [bottom, top], color=trunk, lw=0.8, zorder=3, solid_capstyle='butt')
    step = 1 if span < 25 and mm_per_year >= 3.5 else 5             # a label a year where the years stand far enough apart
    for yy in range(int(np.ceil(bottom)), int(top) + 1):
        if yy % step == 0 and abs(yy - y0) * mm_per_year > 3.0:        # (not under the focal document)
            ax.text(0, yy, str(yy), color=trunk, fontsize=5.0, ha='center', va='center', zorder=9,
                    bbox=dict(boxstyle='square,pad=0.06', fc='white', ec='none', alpha=0.9))
    # the roots
    segs = [bezier((0, y0), (x * 1.15, y0 - 0.25 * (y0 - y)), (x, y)) for x, y in rpos.values()]
    ax.add_collection(LineCollection(segs, colors=TREE_COLOR['R'], linewidths=0.7, zorder=2))
    rp = np.array(list(rpos.values())).reshape(-1, 2)
    ax.scatter(rp[:, 0], rp[:, 1], s=6, color=TREE_COLOR['R'], zorder=4, linewidths=0)
    # a citer's links to the focal document's references: from its year on the trunk down to the root
    segs, cols = [], []
    for c, r in zip(cr.citing, cr.cited):
        if c in base and r in rpos:
            (x0, ya), (x1, yb) = base[c], rpos[r]
            segs.append(bezier((x0, ya), (np.sign(x1 or 1) * (0.2 + 0.4 * min(1, (ya - yb) / 20)), (ya + yb) / 2), (x1, yb)))
            cols.append(TREE_COLOR['E'])
    if segs:
        faint = FAINT['to_reference'] * min(1.0, 2000 / len(segs)) ** 0.5       # (fainter where thousands of them lie on one another)
        ax.add_collection(LineCollection(segs, colors=cols, linewidths=0.3 if dense else 0.7, alpha=faint if dense else 0.7, zorder=1,
                                         rasterized=len(segs) > raster_over))
    # the lineage: a citer's links to the citers it cites, earlier or not, leaf tip to leaf tip
    segs, cols = [], []
    for c, d in zip(cc.citing, cc.cited):
        if c in tip and d in tip:
            (x0, ya), (x1, yb) = tip[c], tip[d]
            segs.append(bezier((x0, ya), ((x0 + x1) / 2 * 1.08, (ya + yb) / 2), (x1, yb), n=10))
            cols.append(TREE_COLOR[typ[c]])
    if segs:
        many = len(segs) > raster_over                                   # (fainter still, so that the crown keeps its shape)
        ax.add_collection(LineCollection(segs, colors=cols, linewidths=0.2 if dense else 0.9, alpha=(FAINT['to_citer_many'] if many else FAINT['to_citer']) if dense else 0.85, zorder=2,
                                         rasterized=many))
    # the leaves
    segs, cols = [], []
    for n, (x, y) in tip.items():
        bx, by = base[n]
        segs.append(bezier((bx, by), (x * 0.55, by + (y - by) * 0.2), (x, y), n=16))
        cols.append(TREE_COLOR[typ[n]])
    ax.add_collection(LineCollection(segs, colors=cols, linewidths=0.45 if dense else 1.3, alpha=FAINT['leaf'] if dense else 1.0, zorder=5,
                                     capstyle='round'))
    p = np.array([tip[n] for n in tip]).reshape(-1, 2)
    ax.scatter(p[:, 0], p[:, 1], s=2.5 if dense else 8, c=[TREE_COLOR[typ[n]] for n in tip], zorder=6, linewidths=0)
    # the deepest line of descent, tip to tip
    if on_chain:
        pts = np.array([tip[n] for n in chain])
        ax.plot(pts[:, 0], pts[:, 1], color=DESCENT, lw=1.5, zorder=7, solid_capstyle='round')
        ax.scatter(pts[:, 0], pts[:, 1], s=9, color=DESCENT, zorder=8, linewidths=0)
    ax.scatter([0], [y0], s=46, marker='D', color=trunk, edgecolors='white', linewidths=0.7, zorder=10)
    high = max([top] + [y for _, y in tip.values()]) + 0.4
    low = bottom - 0.16 * (high - bottom)          # room for the numbers under the roots
    ax.set_xlim(*(xlim or (-1.1, 1.1)))
    ax.set_ylim(*(ylim or (low, high)))
    ax.axis('off')
    k, n = cit.type.value_counts(), len(cit)
    F = (k.get('F', 0) + 0.5 * k.get('T', 0)) / n if n else np.nan
    if out is not None:
        out.update(chain=np.array([tip[c] for c in chain]).reshape(-1, 2) if on_chain else np.empty((0, 2)), roots=rp, focal=(0.0, float(y0)),
                   foundation_share=F, bottom=float(bottom), top=float(high))
    return dict(citers=n, links_among_citers=len(cc), links_to_references=len(cr),
                deepest_generation=max(depth.values(), default=0))


def summary(tree):
    """A tree in numbers: its citing documents, in all and by type (one tied between Foundation and Extension counts half for
    each), the Foundation share, the citations among the citing documents and to the references, and the number of
    generations of the longest line of descent."""
    cit, refs, cc, cr, _ = tree
    n = cit.type.value_counts()
    half = n.get('T', 0) / 2
    depth, _ = generations(cit, cc)
    foundation = n.get('F', 0) + half
    return dict(citing_documents=len(cit), foundation=foundation, extension=n.get('E', 0) + half, generalization=n.get('G', 0),
                foundation_share=foundation / len(cit) if len(cit) else float('nan'), references=len(refs),
                citations_among_citing_documents=len(cc), citations_to_references=len(cr), longest_line_of_descent=max(depth.values(), default=0))
