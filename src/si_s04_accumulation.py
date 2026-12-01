"""The first figure of Supplementary section S4. When citations arrive, by citation type, and how the pace varies
across fields.

Panel A is a drawing (static/citation_types_schematic.png). Panels B, D and E show cumulative arrival curves: the share
of a group's 20-year citations of one type received by each year. Panel C sets the curvature exponent of every OpenAlex
subfield and CPC subclass against its size. `draw` builds the whole figure from the tables of data/si/s04_timing;
`panel_a` ... `panel_e` draw one panel alone.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patheffects
from matplotlib.lines import Line2D
from matplotlib.ticker import FixedLocator, FuncFormatter, MaxNLocator, NullLocator

from .stats import stars
from .style import (CITATION_TYPE, CPC_SECTIONS, DASH, FIELDS, FULL_WIDTH, GRAY, INK, LW, STATIC, TYPE, ax_at, canvas, cell,
                    field_colors, letter, mm_canvas, print_style, section_colors, section_label, size_mm)

YEARS = 20                                   # the window of the figure
YEAR_COLUMNS = [f's{t}' for t in range(YEARS + 1)]
TYPES = ('F', 'E', 'G')                      # Foundation, Extension, Generalization
CODE = {'foundation': 'F', 'extension': 'E', 'generalization': 'G'}
MIN_GROUP_DOCUMENTS = 1000                   # a field or section is drawn when this many documents have a citation of the type
FIELD_COLOR, SECTION_COLOR = field_colors(), section_colors()
PCT = FuncFormatter(lambda v, _: f'{100 * v:.0f}%')
X_LABEL, Y_LABEL = 'Years since publication or filing', 'Share of the 20-year\nciters of the type'
CELLS = {'a': (0, 0, 52, 64), 'b': (53, 0, 65, 64), 'c': (120, 0, 60, 64), 'd': (0, 67, 180, 51), 'e': (0, 121, 180, 51)}   # x, y, w, h in mm
years = np.arange(YEARS + 1)

# the tables the panels read, one row per curve with the yearly shares in columns s0..s20; the functions at the end of
# the module fill them in
PATHS = CITATIONS = CURVATURE_SUB = CORRELATION_SUB = None


def path(domain, kind, group='all'):
    """The arrival curve of one citation type (F, E or G) in one group."""
    return PATHS.set_index(['side', 'type', 'group']).loc[(domain, kind, group), YEAR_COLUMNS].to_numpy(float)


def citation_path(domain):
    """The arrival curve of all citations of a domain, as the citation record counts them."""
    return CITATIONS.set_index(['side', 'group']).loc[(domain, 'all'), YEAR_COLUMNS].to_numpy(float)


def above_diagonal(curve):
    """Mean height of a cumulative curve above the straight line of a constant rate: larger means earlier."""
    return float(np.mean(np.asarray(curve, float) - np.arange(YEARS + 1) / YEARS))


def draw_a(c):
    """Panel A: the three types of citation (a drawing)."""
    ax = c.add_axes([0, 0, 1, .96])
    ax.imshow(plt.imread(str(STATIC / 'citation_types_schematic.png')))
    ax.axis('off'); ax.set_anchor('C')


LINE_WEIGHT = {'paper': 1.7, 'patent': 0.75}            # b: papers in a heavy line, patents in a light one (pt)
DASH_POINTS = (3.6, 1.9)                                # b: a dash and its gap in points, the same at either weight
CASING = [patheffects.withStroke(linewidth=LINE_WEIGHT['patent'] + 1.1, foreground='white')]     # a light solid line stays visible on a heavy one


def type_linestyle(k, lw):
    """The line style of a citation type at a line weight: Extension dashed, the others solid. Matplotlib scales a dash
    pattern by the weight of the line, so the pattern is divided by it."""
    return (0, (DASH_POINTS[0] / lw, DASH_POINTS[1] / lw)) if k == 'E' else '-'


def draw_b(c):
    """Panel B: the arrival curves of Foundation (solid) and Extension (dashed) citations, papers in a heavy line and
    patents in a light one; above, all citations and Generalization."""
    W, Hc = size_mm(c)
    L, R, gap = 12.8, 1.5, 6.5
    cw = (W - L - R - gap) / 2
    for i, (name, colr, p) in enumerate((('All citations', INK, citation_path), ('Generalization citers', CITATION_TYPE['G'][1], lambda s: path(s, 'G')))):
        ax = ax_at(c, L + i * (cw + gap), Hc - 19, cw, 12.5)
        ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=LW['ref'])
        for s in ('paper', 'patent'):
            ax.plot(years, p(s), ls='-', color=colr, lw=LINE_WEIGHT[s], path_effects=CASING if s == 'patent' else None)
        ax.set(xlim=(0, YEARS), ylim=(0, 1.02), xticks=[0, 10, 20], yticks=[0, .5, 1])
        ax.yaxis.set_major_formatter(PCT); ax.tick_params(labelsize=TYPE['small'], labelleft=i == 0)
        ax.text(0, 1.06, name, transform=ax.transAxes, fontsize=TYPE['small'], color=colr, fontweight='bold', va='bottom')
    ax = ax_at(c, L, 9.5, W - L - R, Hc - 9.5 - 27.5)
    ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=LW['ref'])
    for s in ('paper', 'patent'):
        for k in ('F', 'E'):
            ax.plot(years, path(s, k), ls=type_linestyle(k, LINE_WEIGHT[s]), color=CITATION_TYPE[k][1], lw=LINE_WEIGHT[s], dash_capstyle='butt',
                    path_effects=CASING if (s, k) == ('patent', 'F') else None)
    ax.set(xlim=(0, YEARS), ylim=(0, 1.02), xticks=range(0, YEARS + 1, 5), yticks=[0, .25, .5, .75, 1])
    ax.yaxis.set_major_formatter(PCT); ax.set_xlabel(X_LABEL); ax.set_ylabel(Y_LABEL)
    e_top = max(path(s, 'E')[:7].max() for s in ('paper', 'patent'))
    ax.text(.5, min(e_top + .1, .93), 'Extension', color=CITATION_TYPE['E'][1], fontsize=TYPE['annot'], fontweight='bold', va='bottom')
    f_low = min(path(s, 'F')[12:18].min() for s in ('paper', 'patent'))
    ax.text(12.3, f_low - .08, 'Foundation', color=CITATION_TYPE['F'][1], fontsize=TYPE['annot'], fontweight='bold', va='top')
    ax.legend(handles=[Line2D([], [], color=INK, lw=LINE_WEIGHT[s], ls='-', label=lab) for s, lab in (('paper', 'Papers'), ('patent', 'Patents'))],
              loc='lower right', handlelength=2.4, borderaxespad=.1)


C_TICKS = (.01, .1, 1, 10, 100)                     # c's axis: N over the median subfield or subclass of the domain, in decades
C_TICK_LABEL = {.01: '$10^{-2}$', .1: '$10^{-1}$', 100: '$10^{2}$'}
FIELD_NAME = {}             # a field's name where the figure spells it otherwise than the data


def draw_c(c):
    """Panel C: the curvature exponent of every OpenAlex subfield (circles) and CPC subclass (triangles) against its
    number of documents, for Foundation, Extension and Generalization (rows), the two domains in one panel, each on its own
    scale: documents over the median of the domain's subgroups (log scale), exponent minus their mean; every point in the
    colour of its field or CPC section (as in D and E). The least-squares line and rho (the correlation of the ranks within
    domain) pool the two domains."""
    W, Hc = size_mm(c)
    L, R, Bm, Tm, GAP = 13.0, 1.5, 8.6, 8.4, 2.2        # Tm: the key's two rows (subfields; subclasses)
    pw, ph = W - L - R, (Hc - Bm - Tm - 2 * GAP) / 3
    rho = CORRELATION_SUB.set_index(['type', 'sample'])          # measured on the subfields and CPC subclasses
    rho_txt = lambda r: f'{r.rho:+.2f}'.replace('-', '−') + stars(r.p)
    sub = CURVATURE_SUB.copy()
    sub['x'] = sub.N / sub.groupby(['side', 'type']).N.transform('median')
    sub['y'] = sub.gamma - sub.groupby(['side', 'type']).gamma.transform('mean')
    x_lo, x_hi = float(sub.x.min()) / 1.3, float(sub.x.max()) * 1.3
    colours = {'paper': FIELD_COLOR, 'patent': SECTION_COLOR}
    mm = mm_canvas(c)
    for i, k in enumerate(TYPES):
        ds = sub[sub.type.eq(k)]
        y0 = Bm + (len(TYPES) - 1 - i) * (ph + GAP)
        ax = ax_at(c, L, y0, pw, ph)
        ax.set_xscale('log')
        ax.axhline(0, color=GRAY, lw=LW['ref'], ls=':', zorder=1)
        for side, mk, size in (('patent', '^', 6), ('paper', 'o', 5)):          # the subclasses first: they outnumber the subfields
            g = ds[ds.side.eq(side)]
            ax.scatter(g.x, g.y, s=size, marker=mk, c=[colours[side][p] for p in g.parent], alpha=.75, linewidths=0, zorder=2.5,
                       clip_on=False)
        lx = np.log10(ds.x.to_numpy(float))                # the line over both domains, where rho is measured
        b, a = np.polyfit(lx, ds.y.to_numpy(float), 1)
        xx = np.linspace(lx.min(), lx.max(), 50)
        ax.plot(10 ** xx, a + b * xx, color=INK, lw=LW['thin'], zorder=4)
        lo, hi = float(ds.y.min()), float(ds.y.max())
        pad = .14 * (hi - lo)
        ax.set_ylim(lo - pad, hi + 2.8 * pad)              # a band above the points for the type's name and rho
        ax.set_xlim(x_lo, x_hi)
        ax.xaxis.set_major_locator(FixedLocator([t_ for t_ in C_TICKS if x_lo <= t_ <= x_hi]))
        ax.xaxis.set_minor_locator(NullLocator())
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: C_TICK_LABEL.get(round(v, 3), f'{v:g}')))
        ax.tick_params(axis='x', labelbottom=i == len(TYPES) - 1)
        ax.yaxis.set_major_locator(MaxNLocator(3, steps=[1, 2, 2.5, 5, 10]))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: '0' if abs(v) < 1e-9 else f'{v:+.1f}'.replace('-', '−')))
        ax.text(.015, .96, CITATION_TYPE[k][0], transform=ax.transAxes, ha='left', va='top', fontsize=TYPE['small'], color=CITATION_TYPE[k][1],
                fontweight='bold')
        ax.text(.985, .96, f"ρ = {rho_txt(rho.loc[(k, 'both domains')])}", transform=ax.transAxes, ha='right', va='top',
                fontsize=TYPE['small'] - .3, color=INK)
    ax.set_xlabel(r"$N\,/\,N_{\mathrm{median}}$ (log scale)", labelpad=1.5)        # median of the domain's subgroups
    # the key (the shapes; the colours are those of d and e), and the vertical axis
    for y_, mk, text in ((Hc - 2.0, 'o', 'Subfields (papers)'), (Hc - 5.4, '^', 'CPC subclasses (patents)')):
        mm.plot([L + 1.0], [y_], marker=mk, ms=3.0, mfc=INK, mec=INK, mew=.5, lw=0)
        mm.text(L + 2.4, y_, text, ha='left', va='center', fontsize=TYPE['small'])
    mm.text(L + pw, Hc - 3.7, 'colours as in D, E', ha='right', va='center', fontsize=TYPE['small'] - .3, color=GRAY)
    mm.text(3.8, Bm + (Hc - Bm - Tm) / 2, r"Relative curvature, $\gamma - \langle\gamma\rangle$ (lower = earlier uptake)", rotation=90,   # mean of the domain; one line
            ha='left', va='center', fontsize=TYPE['label'], linespacing=1.15)


def draw_fields(c, side):
    """Panels D and E: the Foundation (solid) and Extension (dashed) curves of every field (D) or CPC section (E); the
    names beside the plot, ordered by D, the mean height of the curve above the straight line of a constant rate
    (for the curves drawn here that is also the order of the exponent, lowest first, as the label under each
    heading says); inset: Generalization."""
    W, Hc = size_mm(c)
    NL, G_, NR, Bm, Tm = 37, 15.5, 37, 9, 5.5                     # Tm: room above the plot for its subtitle
    ax = ax_at(c, NL + G_, Bm, W - NL - G_ - NR - 2, Hc - Bm - Tm)
    sub = PATHS[PATHS.side == side]
    F, E, Gp = (sub[sub.type == k].set_index('group') for k in TYPES)
    order, colour, name_of = ((FIELDS, FIELD_COLOR, lambda g: FIELD_NAME.get(g, g)) if side == 'paper'
                              else (list(CPC_SECTIONS), SECTION_COLOR, section_label))
    groups = [g for g in order if g in F.index and g in E.index and min(F.n[g], E.n[g]) >= MIN_GROUP_DOCUMENTS]
    ax.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=LW['ref'])
    for g in groups:
        ax.plot(years, F.loc[g, YEAR_COLUMNS].to_numpy(float), '-', color=colour[g], lw=.9)
        ax.plot(years, E.loc[g, YEAR_COLUMNS].to_numpy(float), ls=DASH, color=colour[g], lw=.9)
    ax.set(xlim=(0, YEARS), ylim=(0, 1.01), xticks=range(0, YEARS + 1, 5), yticks=[0, .25, .5, .75, 1])
    ax.yaxis.set_major_formatter(PCT)
    ins = ax.inset_axes([.03, .62, .22, .28])
    ins.plot([0, YEARS], [0, 1], ':', color=GRAY, lw=LW['ref'])
    for g in groups:
        if g in Gp.index:
            ins.plot(years, Gp.loc[g, YEAR_COLUMNS].to_numpy(float), '-', color=colour[g], lw=.7)
    ins.set(xlim=(0, YEARS), ylim=(0, 1.01), xticks=[0, 10, 20], yticks=[0, .5, 1], xticklabels=[], yticklabels=[])
    ins.tick_params(length=1.4, width=.4)
    for sp_ in ins.spines.values():
        sp_.set_linewidth(.4)
    ins.set_title('Generalization', fontsize=TYPE['small'], color=CITATION_TYPE['G'][1], fontweight='bold', pad=1.5, loc='left')
    ax.set_xlabel(f"Years since {'publication' if side == 'paper' else 'filing'}"); ax.set_ylabel(Y_LABEL)
    mm = mm_canvas(c)
    mm.text(NL + G_, Hc - Tm + 1.2, 'Paper trajectory' if side == 'paper' else 'Patent trajectory', ha='left', va='bottom',
            fontsize=TYPE['legend'], fontweight='bold', color=INK)
    top, pitch, sample = Hc - Tm, 3.2, 5.0
    for paths, ls, x_edge, ha, head, sub_head, on_top in ((E, DASH, NL, 'right', 'Extension (dashed)', 'earliest (lowest γ) at top', True),
                                                          (F, '-', W - NR, 'left', 'Foundation (solid)', 'earliest (lowest γ) at top', False)):
        D = {g: above_diagonal(paths.loc[g, YEAR_COLUMNS]) for g in groups}
        ranked = sorted(groups, key=lambda g: -D[g])
        y0 = top - 6.3 if on_top else top - 1.2
        x_line = (x_edge - sample - .8, x_edge - .8) if ha == 'right' else (x_edge + .8, x_edge + .8 + sample)
        x_name = x_line[0] - 1.2 if ha == 'right' else x_line[1] + 1.2
        for i, g in enumerate(ranked):
            y = y0 - i * pitch
            mm.plot(x_line, [y, y], ls=ls, color=colour[g], lw=1.1, solid_capstyle='butt', dash_capstyle='butt')
            mm.text(x_name, y, name_of(g), ha=ha, va='center', fontsize=TYPE['legend'], color=INK)
        y_head = top if on_top else y0 - len(ranked) * pitch - .3
        mm.text(x_name, y_head, head, ha=ha, va='top', fontsize=TYPE['legend'], fontweight='bold')
        mm.text(x_name, y_head - 2.6, sub_head, ha=ha, va='top', fontsize=TYPE['small'], color=GRAY)
    return groups


def _set_paths(paths, groups):
    """The curves, one row each with the yearly shares side by side."""
    global PATHS, CITATIONS
    wide = paths.pivot(index=['domain', 'citation_type', 'group'], columns='year', values='cumulative_share')
    wide.columns = YEAR_COLUMNS
    wide = wide.reset_index().merge(groups, on=['domain', 'citation_type', 'group'])
    wide = wide.rename(columns={'domain': 'side', 'cited_documents': 'n'})
    typed = wide[wide.citation_type.isin(list(CODE))]
    PATHS = typed.assign(type=typed.citation_type.map(CODE))
    CITATIONS = wide[wide.citation_type.eq('citation record')]


def _set_curvature(subgroups, subgroup_correlation):
    """The tables of panel C: the OpenAlex subfields and CPC subclasses, and the correlation of their size and exponent."""
    global CURVATURE_SUB, CORRELATION_SUB
    CURVATURE_SUB = subgroups.assign(type=subgroups.citation_type.map(CODE)).rename(columns={'domain': 'side', 'documents': 'N', 'group': 'sub'})
    CORRELATION_SUB = subgroup_correlation.assign(type=subgroup_correlation.citation_type.map(CODE))


def _alone(name, panel):
    """One panel on a canvas of its own, at its size in the figure."""
    print_style(dpi=110)
    _, _, w, h = CELLS[name]
    fig = canvas(w, h)
    c = cell(fig, 0, 0, w, h)
    panel(c)
    letter(c, name.upper())
    return fig


def panel_a():
    """Panel A alone."""
    return _alone('a', draw_a)


def panel_b(paths, groups):
    """Panel B alone: when Foundation, Extension and Generalization citations arrive, papers and patents."""
    _set_paths(paths, groups)
    return _alone('b', draw_b)


def panel_c(subgroups, subgroup_correlation):
    """Panel C alone: the curvature exponent of every OpenAlex subfield and CPC subclass against its size."""
    _set_curvature(subgroups, subgroup_correlation)
    return _alone('c', draw_c)


def panel_d(paths, groups):
    """Panel D alone: the curves of every scientific field."""
    _set_paths(paths, groups)
    return _alone('d', lambda c: draw_fields(c, 'paper'))


def panel_e(paths, groups):
    """Panel E alone: the curves of every CPC section."""
    _set_paths(paths, groups)
    return _alone('e', lambda c: draw_fields(c, 'patent'))


def draw(paths, groups, subgroups, subgroup_correlation):
    """The whole figure from the tables of data/si/s04_timing. Returns the figure (180 x 172 mm)."""
    _set_paths(paths, groups)
    _set_curvature(subgroups, subgroup_correlation)
    print_style(dpi=110)
    fig = canvas(FULL_WIDTH, 172)
    panels = {'a': draw_a, 'b': draw_b, 'c': draw_c, 'd': lambda c: draw_fields(c, 'paper'), 'e': lambda c: draw_fields(c, 'patent')}
    for name, panel in panels.items():
        c = cell(fig, *CELLS[name])
        panel(c)
        letter(c, name.upper())
    return fig
