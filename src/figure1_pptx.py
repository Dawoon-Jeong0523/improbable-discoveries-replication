"""An editable PowerPoint copy of panels A and B of Figure 1 (static/Figure1_panels_AB.pptx), one panel a slide.

    python -m src.figure1_pptx          (from the folder; needs python-pptx, which nothing else in the folder uses)

The shapes are the marks of figure1.py (the lists that the notebook Figure1 draws), so the slides and the figure hold the same
boxes, arrows and words at the same places; a slide is the panel enlarged. Boxes, ovals, cylinders and words are PowerPoint's
own shapes and text boxes; lines, arrows and outlines are freeforms (custom geometry) whose points can be edited; an arrow's
head is the line's own end.
"""
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent

import matplotlib  # noqa: E402
matplotlib.use('Agg')
from pptx import Presentation  # noqa: E402
from pptx.dml.color import RGBColor  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN  # noqa: E402
from pptx.oxml import parse_xml  # noqa: E402
from pptx.util import Emu, Pt  # noqa: E402

from . import figure1 as FP  # noqa: E402

TYPE_COLORS, TYPE_NAMES = FP.TYPE_COLORS, FP.TYPE_NAMES
OUT = HERE.parent / 'static' / 'Figure1_panels_AB.pptx'
SLIDE = (338.667, 190.5)                             # mm: a 16:9 slide (13.333 x 7.5 in)
FONT = 'Arial'
MM = 36000                                           # EMU per mm
NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
rgb = lambda c: RGBColor.from_string(c.lstrip('#').upper())
hexa = lambda c: c.lstrip('#').upper()


class Sheet:
    """A slide that takes marks in mm from a panel's lower left corner, enlarged k times and centred."""

    def __init__(self, slide, size, k):
        self.slide, self.k, self.h = slide, k, size[1]
        self.ox, self.oy = (SLIDE[0] - size[0] * k) / 2, (SLIDE[1] - size[1] * k) / 2
        self.n = 0

    X = lambda self, x: (self.ox + x * self.k) * MM                      # EMU from the slide's left edge
    Y = lambda self, y: (self.oy + (self.h - y) * self.k) * MM           # EMU from its top (the panel's y runs upward)
    L = lambda self, v: v * self.k * MM

    def name(self, kind):
        self.n += 1
        return f'{kind} {self.n}'

    def words(self, frame, runs, size, align):
        frame.word_wrap, frame.auto_size, frame.vertical_anchor = False, MSO_AUTO_SIZE.NONE, MSO_ANCHOR.MIDDLE
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        par = frame.paragraphs[0]
        par.alignment = align
        for r in runs:
            run = par.add_run()
            run.text = r['t']
            f = run.font
            f.name, f.size, f.bold, f.italic = FONT, Pt(round(size * self.k * 2) / 2), r['b'], r['i']
            f.color.rgb = rgb(r['c'])
            if r['sub']:
                f._element.set('baseline', '-25000')

    def look(self, shape, fill, edge, lw):
        shape.shadow.inherit = False
        if fill:
            shape.fill.solid()
            shape.fill.fore_color.rgb = rgb(fill)
        else:
            shape.fill.background()
        if edge:
            shape.line.color.rgb = rgb(edge)
            shape.line.width = Pt(lw * self.k)
        else:
            shape.line.fill.background()

    def auto(self, kind, k):
        """A box, an oval or a cylinder: PowerPoint's own shape, its words inside it."""
        shape = self.slide.shapes.add_shape(kind, Emu(int(self.X(k['x']))), Emu(int(self.Y(k['y'] + k['h']))), Emu(int(self.L(k['w']))), Emu(int(self.L(k['h']))))
        shape.name = self.name({MSO_SHAPE.ROUNDED_RECTANGLE: 'Box', MSO_SHAPE.OVAL: 'Node', MSO_SHAPE.CAN: 'Corpus'}[kind])
        self.look(shape, k.get('fill'), k.get('edge'), k.get('lw', 0.6))
        if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
            shape.adjustments[0] = min(0.5, k['r'] / min(k['w'], k['h']))
        if k.get('runs'):
            self.words(shape.text_frame, k['runs'], k['size'], PP_ALIGN.CENTER)
        return shape

    def text(self, k):
        size = k['size']
        width = sum(len(r['t']) * size * (0.57 if r['b'] else 0.52) * (0.68 if r['sub'] else 1) for r in k['runs']) * 25.4 / 72 + 0.6   # mm, about the words' own
        height = size * 1.7 * 25.4 / 72
        left = k['x'] - width * {'left': 0.0, 'center': 0.5, 'right': 1.0}[k['ha']]
        box = self.slide.shapes.add_textbox(Emu(int(self.X(left))), Emu(int(self.Y(k['y'] + height / 2))), Emu(int(self.L(width))), Emu(int(self.L(height))))
        box.name = self.name('Words')
        self.words(box.text_frame, k['runs'], size, {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER, 'right': PP_ALIGN.RIGHT}[k['ha']])

    def freeform(self, points, curve=False, closed=False, fill=None, edge=None, lw=0.6, dash=None, ends=(False, False), label='Line'):
        """A freeform through the points (curve: start, control point, end of a quadratic curve); ends: a head at the start, at
        the end."""
        xs, ys = [self.X(x) for x, _ in points], [self.Y(y) for _, y in points]
        x0, y0 = min(xs), min(ys)
        w, h = max(int(max(xs) - x0), 1), max(int(max(ys) - y0), 1)
        pt = lambda i: f'<a:pt x="{int(xs[i] - x0)}" y="{int(ys[i] - y0)}"/>'
        body = f'<a:moveTo>{pt(0)}</a:moveTo>'
        body += f'<a:quadBezTo>{pt(1)}{pt(2)}</a:quadBezTo>' if curve else ''.join(f'<a:lnTo>{pt(i)}</a:lnTo>' for i in range(1, len(points)))
        body += '<a:close/>' if closed else ''
        paint = f'<a:solidFill><a:srgbClr val="{hexa(fill)}"/></a:solidFill>' if fill else '<a:noFill/>'
        if edge:
            width = lw * self.k
            size = 'med' if width >= 2.5 else 'lg'
            line = (f'<a:ln w="{int(width * 12700)}" cap="{"rnd" if dash == "sysDot" or not closed else "flat"}"><a:solidFill><a:srgbClr val="{hexa(edge)}"/></a:solidFill>'
                    + (f'<a:prstDash val="{dash}"/>' if dash else '') + '<a:round/>'
                    + (f'<a:headEnd type="triangle" w="{size}" len="{size}"/>' if ends[0] else '')
                    + (f'<a:tailEnd type="triangle" w="{size}" len="{size}"/>' if ends[1] else '') + '</a:ln>')
        else:
            line = '<a:ln><a:noFill/></a:ln>'
        xml = (f'<p:sp {NS}><p:nvSpPr><p:cNvPr id="{self.slide.shapes._next_shape_id}" name="{escape(self.name(label))}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
               f'<p:spPr><a:xfrm><a:off x="{int(x0)}" y="{int(y0)}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'
               f'<a:custGeom><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/>'
               f'<a:pathLst><a:path w="{w}" h="{h}"{"" if fill else " fill=" + chr(34) + "none" + chr(34)}>{body}</a:path></a:pathLst></a:custGeom>'
               f'{paint}{line}</p:spPr></p:sp>')
        self.slide.shapes._spTree.append(parse_xml(xml))

    def draw(self, marks):
        for k in marks:
            kind = k['k']
            if kind == 'box':
                self.auto(MSO_SHAPE.ROUNDED_RECTANGLE, k)
            elif kind == 'oval':
                self.auto(MSO_SHAPE.OVAL, k)
            elif kind == 'cyl':
                self.auto(MSO_SHAPE.CAN, k)
            elif kind == 'text':
                self.text(k)
            elif kind == 'path':
                self.freeform(k['p'], closed=k['closed'], fill=k['fill'], edge=k['edge'], lw=k['lw'], dash='dash' if k['dashes'] else None,
                              label='Outline' if k['closed'] else 'Line')
            elif kind == 'arrow':
                self.freeform(k['p'], curve=len(k['p']) == 3, edge=k['color'], lw=k['lw'], dash='sysDot' if k['dots'] else None, ends=(k['both'], True), label='Arrow')
            else:
                raise ValueError(kind)


def build():
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(int(SLIDE[0] * MM)), Emu(int(SLIDE[1] * MM))
    blank = prs.slide_layouts[6]
    # A: improbability
    a = Sheet(prs.slides.add_slide(blank), FP.F1_A_SIZE, 2.6)
    a.draw(FP.panel_head('A', 'Improbability', height=FP.F1_A_SIZE[1]) + FP.panel_improbability())
    # B: the citation types, time running upward (the drawing under its head, as in the figure)
    size = (FP.F1_B_SIZE[0] + 3.0, FP.F1_B_SIZE[1] + 9.0)
    b = Sheet(prs.slides.add_slide(blank), size, 3.6)
    names = [(TYPE_NAMES[t] + ('   ' if t != 'G' else ''), TYPE_COLORS[t], True) for t in 'FEG']
    b.draw(FP.panel_head('B', 'Citation types', height=size[1]) + [FP.text(5.0, size[1] - 6.6, names, 6.5, ha='left')])
    shifted = []
    for k in FP.panel_types():                       # the drawing, 2.5 mm from the left
        k = dict(k)
        if 'p' in k:
            k['p'] = [[x + 2.5, y] for x, y in k['p']]
        else:
            k['x'] = k['x'] + 2.5
        shifted.append(k)
    b.draw(shifted)
    prs.core_properties.title = 'Figure 1, panels A and B'
    prs.core_properties.author = prs.core_properties.last_modified_by = prs.core_properties.comments = ''    # (the blank file's own)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    for i, sheet in enumerate((a, b), 1):
        print(f'slide {i}: {sheet.n} shapes, enlarged {sheet.k} times')
    print(f'wrote {OUT.relative_to(HERE.parent)} ({OUT.stat().st_size:,} bytes)')


if __name__ == '__main__':
    build()
