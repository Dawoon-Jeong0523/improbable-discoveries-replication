"""Look of the figures: fonts, colours, type sizes, and helpers for laying panels out in millimetres.

The figures are drawn at their printed size (180 mm wide), so sizes below are points and millimetres on the page.
A colour or a type size changed here changes in every figure that takes it from here, which is not every figure:
`pair_rows.py` sets the type sizes and line widths of Figure 1 and of the supplementary figures that repeat its panels
D to G (ROW_TYPE, ROW_LW), `figure4.py` sets the two colours of its brackets (UP, DOWN), and several supplementary
modules give a type size or a colour directly where they draw.
"""
import re
from pathlib import Path

import matplotlib as mpl
import matplotlib.axes
import matplotlib.figure
import matplotlib.pyplot as plt
import matplotlib.text
import matplotlib.transforms
import numpy as np
from matplotlib import font_manager
from matplotlib.gridspec import GridSpec

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                      # the replication folder
FONT_DIR = HERE / 'fonts'
STATIC = ROOT / 'static'                # hand-drawn panels
OUTPUT = ROOT / 'output'

# colours
PAPER = '#C13B5A'                       # papers (science)
PATENT = '#3B76B4'                      # patents (technology)
INK = '#222222'
GRAY = '#8C8C8C'
LIGHT = '#c3c2b7'
GRID = '#e6e6e6'
# the citation types: green, gold and purple, apart from the red of papers and the blue of patents
CITATION_TYPE = {'F': ('Foundation', '#09711B'), 'E': ('Extension', '#C99A00'), 'G': ('Generalization', '#6C2C96')}
RISE, FALL = '#01665E', '#8C510A'       # a contrast that rises / falls
EARLY_CAREER, SENIOR_CAREER = '#1baf7a', '#6250d6'
CITING_PAPERS = '#7B5EA7'               # non-PPP patents that cite papers

# sizes: type in points, lines in points, lengths in mm
MM = 1 / 25.4                           # inches per mm
FULL_WIDTH = 180                        # mm
TYPE = dict(letter=9, title=7, label=7, tick=6.5, legend=6.5, annot=6.5, small=6)
LW = dict(data=1.1, thin=0.7, bold=1.6, axis=0.5, ref=0.6, grid=0.35, err=0.7, arrow=0.8)
MS = dict(data=2.8, small=2.0, big=3.6)
DASH = (0, (3.4, 1.7))

FIELDS = ['Mathematics', 'GeoScience', 'Physics', 'Chemistry', 'Materials Science', 'Engineering',
          'Computer Science', 'Biology', 'Medicine', 'Social Sciences']
CPC_SECTIONS = {'A': 'Human necessities', 'B': 'Operations; transport', 'C': 'Chemistry; metallurgy',
                'D': 'Textiles; paper', 'E': 'Fixed constructions', 'F': 'Mechanical engineering',
                'G': 'Physics', 'H': 'Electricity', 'Y': 'Cross-sectional technologies'}


def field_colors():
    """One colour per scientific field."""
    return dict(zip(FIELDS, plt.cm.tab10.colors))


def section_colors():
    """One colour per CPC section."""
    return dict(zip(CPC_SECTIONS, plt.cm.Dark2.colors + (plt.cm.tab10.colors[7],)))


def section_label(s):
    """'H  Electricity'."""
    return f'{s}  {CPC_SECTIONS[s]}' if s in CPC_SECTIONS else str(s)


def register_fonts():
    """Make Nimbus Sans TT (a Helvetica clone shipped in src/fonts) known to matplotlib."""
    files = sorted(FONT_DIR.glob('NimbusSansTT-*.ttf'))
    for f in files:
        font_manager.fontManager.addfont(str(f))
    return 'Nimbus Sans TT' if files else 'DejaVu Sans'


def print_style(dpi=100):
    """Matplotlib settings of the printed figures: one type scale, thin lines, text kept as text in the PDF."""
    font = register_fonts()
    mpl.rcdefaults()
    mpl.rcParams.update({
        'font.family': 'sans-serif', 'font.sans-serif': [font, 'DejaVu Sans'],
        'mathtext.fontset': 'custom', 'mathtext.rm': font, 'mathtext.it': font + ':italic',
        'mathtext.bf': font + ':bold', 'mathtext.cal': font, 'mathtext.default': 'regular',
        'font.size': TYPE['tick'], 'axes.labelsize': TYPE['label'], 'axes.titlesize': TYPE['title'],
        'xtick.labelsize': TYPE['tick'], 'ytick.labelsize': TYPE['tick'], 'legend.fontsize': TYPE['legend'],
        'axes.linewidth': LW['axis'], 'axes.edgecolor': INK, 'axes.labelcolor': INK, 'text.color': INK,
        'xtick.color': INK, 'ytick.color': INK, 'xtick.major.width': LW['axis'], 'ytick.major.width': LW['axis'],
        'xtick.major.size': 2.2, 'ytick.major.size': 2.2, 'xtick.minor.size': 1.2, 'ytick.minor.size': 1.2,
        'xtick.minor.width': .4, 'ytick.minor.width': .4, 'xtick.major.pad': 1.5, 'ytick.major.pad': 1.5,
        'axes.labelpad': 2.0, 'axes.titlepad': 3.0, 'axes.spines.top': False, 'axes.spines.right': False,
        'lines.linewidth': LW['data'], 'lines.markersize': MS['data'], 'patch.linewidth': .5,
        'legend.frameon': False, 'legend.handlelength': 1.8, 'legend.handletextpad': .5, 'legend.labelspacing': .35,
        'legend.borderaxespad': .3, 'legend.borderpad': .2, 'legend.columnspacing': 1.0,
        'hatch.linewidth': .45, 'grid.color': GRID, 'grid.linewidth': LW['grid'],
        'pdf.fonttype': 42, 'ps.fonttype': 42, 'savefig.dpi': 300, 'figure.dpi': dpi,
        'figure.facecolor': 'white', 'savefig.facecolor': 'white',
    })
    return font


# --- layout in millimetres ------------------------------------------------------------------------------------------

def size_mm(c):
    """Width and height of a figure or of a panel cell, in mm."""
    root = c if isinstance(c, matplotlib.figure.Figure) else c.figure
    return c.bbox.width / root.dpi / MM, c.bbox.height / root.dpi / MM


def canvas(width, height):
    """An empty figure of width x height mm."""
    return plt.figure(figsize=(width * MM, height * MM))


def cell(fig, x, y, w, h):
    """A panel cell (a transparent subfigure) x, y mm from the canvas's top left, w x h mm."""
    W, H = size_mm(fig)
    e = 1e-6
    gs = GridSpec(3, 3, figure=fig, width_ratios=[max(x, e), w, max(W - x - w, e)],
                  height_ratios=[max(y, e), h, max(H - y - h, e)])
    sf = fig.add_subfigure(gs[1, 1])
    sf.set_facecolor('none')
    return sf


def ax_at(c, x, y, w, h, **kw):
    """An axes x, y mm from the cell's lower left, w x h mm."""
    W, H = size_mm(c)
    return c.add_axes([x / W, y / H, w / W, h / H], **kw)


def mm_canvas(c, zorder=5):
    """An invisible axes over the whole cell with mm as its units, for labels and keys placed by hand."""
    W, H = size_mm(c)
    ax = c.add_axes([0, 0, 1, 1], zorder=zorder)
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.axis('off')
    ax.patch.set_alpha(0)
    return ax


def letter(c, s, x=0.0, y=0.0):
    """The panel letter at the cell's top left."""
    W, H = size_mm(c)
    return c.text(x / W, 1 - y / H, s, transform=c.transSubfigure, fontsize=TYPE['letter'], fontweight='bold',
                  ha='left', va='top')


def mm_to_data(ax, dy_mm=0, dx_mm=0):
    """A length of dy (or dx) mm in the data units of ax (linear axes, current limits)."""
    bb = ax.get_window_extent()
    root = ax.figure if isinstance(ax.figure, matplotlib.figure.Figure) else ax.figure.figure
    h_mm, w_mm = bb.height / root.dpi / MM, bb.width / root.dpi / MM
    (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
    return dy_mm * (y1 - y0) / h_mm if dy_mm else dx_mm * (x1 - x0) / w_mm


def text_width_mm(fig, s, size, weight='normal'):
    """Width of a piece of text in mm at the given size and weight."""
    t = fig.text(0, 0, s, fontsize=size, fontweight=weight)
    w = t.get_window_extent(fig.canvas.get_renderer()).width
    t.remove()
    root = fig if isinstance(fig, matplotlib.figure.Figure) else fig.figure
    return w / root.dpi / MM


def open_axes(ax, grid=None):
    """Drop the top and right spines; optionally a light grid along one axis behind the data."""
    for side in ('top', 'right'):
        ax.spines[side].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=LW['grid'])
        ax.set_axisbelow(True)


# --- the files written ----------------------------------------------------------------------------------------------

def _manuscript_files():
    """{(kind, name): file} from static/manuscript_files.tsv: the file of the manuscript that a figure or a table of this
    folder is, 'Figure1' for a main figure and 'SM/S07' for the seventh figure, or table, of the Supplementary Materials;
    kind is 'figure' or 'table'."""
    listing = STATIC / 'manuscript_files.tsv'
    if not listing.exists():
        return {}
    rows = [line.split('\t') for line in listing.read_text().splitlines()[1:] if line.strip()]
    return {(kind, name): file for kind, name, file, *_ in rows}


MANUSCRIPT_FILES = _manuscript_files()


def figure_file(name):
    """Where a figure is saved, without the extension: output/figures/Figure1 for a main figure, output/figures/SM/S07 for
    the seventh figure of the Supplementary Materials, output/figures/<name> for a figure the manuscript does not hold."""
    return OUTPUT / 'figures' / MANUSCRIPT_FILES.get(('figure', name), name)


def table_path(name):
    """The CSV file of a table: output/tables/SM/S58.csv for table S58 of the Supplementary Materials, output/tables/<name>.csv
    for a table the manuscript does not number. Its folder is made when missing."""
    path = OUTPUT / 'tables' / (MANUSCRIPT_FILES.get(('table', name), name) + '.csv')
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


_PANEL_HEAD = re.compile(r'^(?:\$\\(?:bf|mathbf)\{([A-Z])\}\$|([A-Z]))(\s{2,}\S.*)?$', re.S)


def _panel_letter(t, plain=False):
    """The letter of a panel head, None for any other text. A panel head is a capital letter in bold, alone ('A') or before
    two spaces and the name of the panel ('A  Coverage and agreement'); the letter may be the only bold part of the text
    ('$\\bf{A}$  Coverage and agreement'). With `plain`, a head with the name of its panel counts in any weight."""
    if not t.get_visible():
        return None
    m = _PANEL_HEAD.match(t.get_text().strip())
    if not m:
        return None
    w = t.get_fontweight()
    heavy = w in ('bold', 'heavy', 'semibold', 'demibold', 'extra bold', 'black') or (isinstance(w, (int, float)) and w >= 600)
    return m.group(1) or (m.group(2) if heavy or (plain and m.group(3)) else None)


def panel_letters(fig):
    """{letter: its text} for the lettered panels of a figure, empty when it has none. The letters are those of the panel
    heads of the largest type size (see _panel_letter; heads in bold first, and heads of any weight when the bold ones do not
    make a set); each must stand once and they must follow one another without a gap (A, B, C, ...; or C, D in a figure that
    repeats two panels of another)."""
    root = fig if isinstance(fig, matplotlib.figure.Figure) else fig.figure
    texts = root.findobj(mpl.text.Text)
    for plain in (False, True):
        marks = [t for t in texts if _panel_letter(t, plain)]
        if len(marks) < 2:
            continue
        size = max(t.get_fontsize() for t in marks)
        marks = [t for t in marks if t.get_fontsize() > size - 0.05]
        names = [_panel_letter(t, plain) for t in marks]
        if len(names) >= 2 and len(set(names)) == len(names) and ord(max(names)) - ord(min(names)) + 1 == len(names):
            return dict(sorted(zip(names, marks)))
    return {}


def _parent_figure(artist):
    """The figure or subfigure an artist was added to."""
    try:
        return artist.get_figure(root=False)
    except TypeError:                                  # matplotlib before 3.9
        return artist.figure


def _is_canvas(ax):
    """An axes without its frame laid over its whole figure or subfigure (mm_canvas): labels and keys placed by hand."""
    x0, y0, w, h = ax.get_position().bounds
    return not ax.axison and x0 < 0.02 and y0 < 0.02 and w > 0.96 and h > 0.96


def _extent(artist, renderer, dpi, limit):
    """What an artist takes when drawn, (x0, y0, x1, y1) in inches from the figure's lower left corner, cut to `limit`;
    None for an artist that draws nothing."""
    try:
        b = artist.get_tightbbox(renderer)
    except Exception:
        return None
    if b is None:
        return None
    v = np.array([b.x0, b.y0, b.x1, b.y1], float) / dpi
    if not np.isfinite(v).all():
        return None
    x0, y0, x1, y1 = max(v[0], limit[0]), max(v[1], limit[1]), min(v[2], limit[2]), min(v[3], limit[3])
    return (x0, y0, x1, y1) if x1 >= x0 and y1 >= y0 else None


def _union(boxes):
    b = np.array(boxes, float)
    return (b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max())


def _common(a, b, k):
    """The length two boxes have in common along x (k = 0) or y (k = 1); negative when they stand apart."""
    return min(a[k + 2], b[k + 2]) - max(a[k], b[k])


def _letter_regions(at, outer, gap, tol):
    """The figure divided among letters placed freely on it: a region starts at its letter (at the figure's edge for the
    leftmost and for the topmost letters), runs right to the next letter of its row and down to the next letter under it.
    at: {letter: (left, top) in inches}."""
    names = sorted(at)
    x, y = {n: at[n][0] for n in names}, {n: at[n][1] for n in names}
    left = {n: outer[0] if x[n] <= min(x.values()) + tol else x[n] - gap for n in names}
    top = {n: outer[3] if y[n] >= max(y.values()) - tol else y[n] + gap for n in names}
    right, bottom = {}, {}
    for n in names:
        later = [m for m in names if abs(y[m] - y[n]) <= tol and x[m] > x[n] + tol]
        right[n] = min(x[m] for m in later) - gap if later else outer[2]
    for n in names:
        under = [m for m in names if y[m] < y[n] - tol and left[m] < right[n] - tol and right[m] > left[n] + tol]
        bottom[n] = max(y[m] for m in under) + gap if under else outer[1]
    return {n: (left[n], bottom[n], right[n], top[n]) for n in names}


def _panel_of(box, among, rect):
    """The panel that a part outside every lettered cell or axes belongs to, among the panels `among`: the panel that holds
    most of it; else none (None) for a part that runs along two panels standing side by side or one over the other (a key
    over a row of panels, a label under two of them or along a column); else the nearest panel. A part runs along a panel
    when three tenths of its length, or half of the panel's, lies over the panel."""
    area = (box[2] - box[0]) * (box[3] - box[1])
    if area > 0:
        held = {n: max(_common(box, rect[n], 0), 0) * max(_common(box, rect[n], 1), 0) / area for n in among}
    else:                                              # a straight line: by its middle
        x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        held = {n: float(rect[n][0] <= x <= rect[n][2] and rect[n][1] <= y <= rect[n][3]) for n in among}
    best = max(among, key=lambda n: held[n])
    if held[best] >= 0.6:
        return best
    for k in (0, 1):                                   # along x, then along y
        size = lambda b: b[k + 2] - b[k]
        if size(box) <= 0:
            continue
        along = [n for n in among if _common(box, rect[n], k) >= 0.3 * size(box) or _common(box, rect[n], k) > 0.5 * size(rect[n])]
        for i, p in enumerate(along):
            for q in along[i + 1:]:
                if _common(rect[p], rect[q], k) <= 0.1 * min(size(rect[p]), size(rect[q])):
                    return None
    def away(n):
        dx, dy = max(-_common(box, rect[n], 0), 0), max(-_common(box, rect[n], 1), 0)
        return (dx * dx + dy * dy, -held[n])
    return min(among, key=away)


def panel_parts(fig, pad=0.5, gap=0.5, same=2.0):
    """The lettered panels of a figure, each with the artists that draw it: ({letter: (x0, y0, x1, y1)} in inches from the
    figure's lower left corner, [(artists, letter or None)] for every part of the figure); both empty when the figure has no
    lettered panels (see panel_letters).

    A panel is what holds its letter: the cell (subfigure) or the axes with the letter, and all that is drawn in it. A part
    outside these (an axes; a cell without a letter, such as a key; a mark or a word placed by hand) goes to the panel that
    holds most of it or stands nearest, among the panels of the cell it lies in; a part that runs along several panels goes
    to none (see _panel_of). Letters placed freely on the figure divide it into regions (see _letter_regions), and a part
    goes to its region. The box of a panel takes its cell or axes and all its parts, with `pad` mm around."""
    root = fig if isinstance(fig, matplotlib.figure.Figure) else fig.figure
    marks = panel_letters(root)
    if not marks:
        return {}, []
    root.canvas.draw()
    r, dpi = root.canvas.get_renderer(), root.dpi
    W, H = root.get_size_inches()
    if mpl.rcParams['savefig.bbox'] == 'tight':
        t = root.get_tightbbox(r).padded(MM)
        outer = (t.x0, t.y0, t.x1, t.y1)
    else:
        outer = (0.0, 0.0, W, H)
    letter_of = {id(t): n for n, t in marks.items()}
    parts, home, scope = [], {}, {}                    # [artists, letter, box, cells it lies in]; letter -> its cell or axes; -> cells

    def letters_in(artist):
        return [letter_of[id(t)] for t in artist.findobj(mpl.text.Text) if id(t) in letter_of]

    def add(artists, owner, path, drawn=None):
        artists = [a for a in artists if a.get_visible()]
        boxes = [b for b in (_extent(a, r, dpi, outer) for a in (artists if drawn is None else drawn) if a.get_visible()) if b]
        if artists:
            parts.append([artists, owner, _union(boxes) if boxes else None, path])

    def free(container):                               # what a figure or subfigure holds itself, besides axes and subfigures
        return [*container.texts, *container.lines, *container.patches, *container.artists, *container.legends, *container.images]

    def all_in(container):                             # every axes and free artist of a cell and of the cells in it
        out = free(container) + [x for x in root.axes if _parent_figure(x) is container]
        for sub in container.subfigs:
            out += all_in(sub)
        return out

    def visit(container, owner, path):
        path = path + (id(container),)
        own = [letter_of[id(t)] for t in container.texts if id(t) in letter_of]
        if container is not root and len(own) == 1:                      # a lettered cell: all in it is its panel
            owner = own[0]
            home[owner], scope[owner] = container, path
        for a in free(container):
            mine = letter_of.get(id(a))
            if mine is not None and mine not in home:                    # a letter placed freely
                scope[mine] = path
            add([a], mine if mine is not None else owner, path)
        for ax in [x for x in root.axes if _parent_figure(x) is container]:
            inside = letters_in(ax)
            if len(inside) == 1 and inside[0] not in home:               # a lettered axes
                home[inside[0]], scope[inside[0]] = ax, path
                add([ax], inside[0], path)
            elif owner is not None and not inside:
                add([ax], owner, path)
            elif inside or _is_canvas(ax):                               # marks and words placed by hand: each for itself
                kids = [*ax.texts, *ax.lines, *ax.patches, *ax.collections, *ax.images, *ax.artists, *ax.tables, *ax.child_axes]
                for n in inside:
                    scope.setdefault(n, path)
                for a in kids + ([ax.legend_] if ax.legend_ else []):
                    add([a], letter_of.get(id(a), owner), path)
            else:
                add([ax], None, path)
        for sub in container.subfigs:
            if owner is None and not letters_in(sub):                    # a cell without a letter (a key, a legend): one part
                add([sub], None, path, drawn=all_in(sub))
            else:
                visit(sub, owner, path)

    visit(root, None, ())
    at = {n: marks[n].get_window_extent(r) for n in marks}
    region = _letter_regions({n: (at[n].x0 / dpi, at[n].y1 / dpi) for n in marks}, outer, gap * MM, same * MM)
    rect = {}
    for n in marks:
        h = home.get(n)
        if isinstance(h, mpl.axes.Axes):
            rect[n] = _extent(h, r, dpi, outer) or region[n]
        elif h is not None:
            rect[n] = (h.bbox.x0 / dpi, h.bbox.y0 / dpi, h.bbox.x1 / dpi, h.bbox.y1 / dpi)
        else:
            rect[n] = region[n]
    for part in parts:
        _, owner, box, path = part
        if owner is None and box is not None:
            for cell_ in reversed(path):                                 # the panels of the innermost cell that has any
                among = [n for n in marks if cell_ in scope.get(n, ())]
                if among:
                    part[1] = _panel_of(box, among, rect)
                    break
    boxes = {}
    for n in marks:
        own = [box for _, owner, box, _ in parts if owner == n and box is not None]
        x0, y0, x1, y1 = _union(own + ([rect[n]] if home.get(n) is not None else [])) if own or home.get(n) is not None else rect[n]
        boxes[n] = (max(x0 - pad * MM, outer[0]), max(y0 - pad * MM, outer[1]), min(x1 + pad * MM, outer[2]), min(y1 + pad * MM, outer[3]))
    return boxes, [(artists, owner) for artists, owner, _, _ in parts]


def save_figure(fig, name, folder=None, panels=True):
    """Save fig as PDF and PNG under the name the manuscript gives it (output/figures/Figure1.pdf, output/figures/SM/S07.pdf:
    see figure_file), and each of its lettered panels alone beside the whole figures, under output/figures/panels/
    (Figure1A.pdf, SM/S07A.pdf; panels=False saves none). A panel's file holds the parts of that panel only, drawn where
    they stand in the figure (see panel_parts): a key or a label that several panels share is in the whole figure alone.
    With `folder`, the figure is saved there under `name` itself, without panels."""
    if folder:
        path = Path(folder) / name
        panels = False
    else:
        path = figure_file(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    for extension in ('pdf', 'png'):
        fig.savefig(path.with_name(f'{path.name}.{extension}'))
    if not panels:
        return
    part = OUTPUT / 'figures' / 'panels' / path.relative_to(OUTPUT / 'figures')
    part.parent.mkdir(parents=True, exist_ok=True)
    root = fig if isinstance(fig, matplotlib.figure.Figure) else fig.figure
    boxes, parts = panel_parts(root)
    written = set()
    engine = root.get_layout_engine()
    if boxes and engine is not None:
        root.set_layout_engine('none')                 # the panels are drawn where the whole figure has them
    try:
        for letter_, (x0, y0, x1, y1) in boxes.items():
            for artists, owner in parts:
                for a in artists:
                    a.set_visible(owner == letter_)
            for extension in ('pdf', 'png'):
                file = part.with_name(f'{part.name}{letter_}.{extension}')
                root.savefig(file, bbox_inches=mpl.transforms.Bbox([[x0, y0], [x1, y1]]))
                written.add(file.name)
    finally:
        for artists, _ in parts:
            for a in artists:
                a.set_visible(True)
        if boxes and engine is not None:
            root.set_layout_engine(engine)
    for old in part.parent.glob(f'{part.name}[A-Z].*'):            # a panel of an earlier drawing that this one does not have
        if old.suffix in ('.pdf', '.png') and old.name not in written:
            old.unlink()
