"""Look of the figures: fonts, colours, type sizes, and helpers for laying panels out in millimetres.

The figures are drawn at their printed size (180 mm wide), so sizes below are points and millimetres on the page.
A colour or a type size changed here changes in every figure that takes it from here, which is not every figure:
`pair_rows.py` sets the type sizes and line widths of Figure 1 and of the supplementary figures that repeat its panels
E to H (ROW_TYPE, ROW_LW), `figure4.py` sets the two colours of its brackets (UP, DOWN), and several supplementary
modules give a type size or a colour directly where they draw.
"""
from pathlib import Path

import matplotlib as mpl
import matplotlib.figure
import matplotlib.pyplot as plt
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


def save_figure(fig, name, folder=None):
    """Save fig as <name>.pdf and <name>.png in output/figures (or in `folder`)."""
    folder = Path(folder) if folder else OUTPUT / 'figures'
    folder.mkdir(parents=True, exist_ok=True)
    for extension in ('pdf', 'png'):
        fig.savefig(folder / f'{name}.{extension}')
