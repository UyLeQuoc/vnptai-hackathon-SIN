"""One slide description, two outputs: a native .pptx and an HTML page (for the PDF and for review).

Units are CSS pixels on a 1280 x 720 slide; 1 px = 0.75 pt in PowerPoint.
Inline marks in text: **bold**, [[amber]], ~~muted~~. A newline starts a new paragraph.
"""
import html, pathlib, re

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

NAVY, TEAL, AMBER, RED = "0B2236", "0F4F6E", "E6A517", "B23A26"
INK, MUTED, WHITE = "14232F", "55677A", "FFFFFF"
TINT, SAND, ROSE, LINE = "EEF4F7", "FDF5E3", "FBECE8", "CBD8E0"
FONT = "Arial"
NATURAL = 1.149  # Arial's own line height, which PowerPoint uses for "single"
ASVG = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
MARK = re.compile(r"(\*\*.+?\*\*|\[\[.+?\]\]|~~.+?~~)")


def emu(px):
    return Emu(int(round(px * 9525)))


def rgb(h):
    return RGBColor.from_string(h)


def runs(line, color, bold):
    for part in MARK.split(line):
        if not part:
            continue
        if part.startswith("**"):
            yield part[2:-2], color, True
        elif part.startswith("[["):
            yield part[2:-2], AMBER, True
        elif part.startswith("~~"):
            yield part[2:-2], MUTED, False
        else:
            yield part, color, bold


class Slide:
    def __init__(self, deck, bg):
        self.deck, self.bg, self.h, self.title_text, self.under = deck, bg, [], "", 0
        self.s = deck.prs.slides.add_slide(deck.prs.slide_layouts[5])  # Title Only
        self.s.background.fill.solid()
        self.s.background.fill.fore_color.rgb = rgb(bg)
        self.dark = bg == NAVY

    # --- shapes -----------------------------------------------------------
    def box(self, x, y, w, h, fill=TINT, r=14, stroke=None, sw=1.5, dash=False):
        sh = self.s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if r else MSO_SHAPE.RECTANGLE, emu(x), emu(y), emu(w), emu(h))
        if r:
            sh.adjustments[0] = min(0.5, r / min(w, h))
        sh.shadow.inherit = False
        if fill:
            sh.fill.solid(); sh.fill.fore_color.rgb = rgb(fill)
        else:
            sh.fill.background()
        if stroke:
            sh.line.color.rgb = rgb(stroke); sh.line.width = Pt(sw * 0.75)
            if dash:
                sh.line.dash_style = MSO_LINE.DASH
        else:
            sh.line.fill.background()
        border = f"border:{sw}px {'dashed' if dash else 'solid'} #{stroke};" if stroke else ""
        self.h.append(f'<div style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{"background:#" + fill + ";" if fill else ""}border-radius:{r}px;{border}"></div>')

    def text(self, x, y, w, h, s, size=20, color=None, bold=False, align="l", v="t", gap=6, lead=1.05, title=False, link=None):
        color = color or (WHITE if self.dark else INK)
        if title:
            shape = self.s.shapes.title
            shape.left, shape.top, shape.width, shape.height = emu(x), emu(y), emu(w), emu(h)
            self.title_text = re.sub(r"[*\[\]~]", "", s)
        else:
            shape = self.s.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
        if link:  # on the box, not the words: PowerPoint recolours linked words
            shape.click_action.hyperlink.address = link
        tf = shape.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[v]
        paras = s.split("\n")
        out = []
        for i, line in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            p.line_spacing = lead
            p.space_before, p.space_after = Pt(0), Pt(gap * 0.75 if i < len(paras) - 1 else 0)
            spans = []
            for t, c, b in runs(line, color, bold):
                r = p.add_run(); r.text = t
                f = r.font; f.name, f.size, f.bold = FONT, Pt(size * 0.75), b
                f.color.rgb = rgb(c)
                spans.append(f'<span style="color:#{c};font-weight:{700 if b else 400}">{html.escape(t)}</span>')
            out.append(f'<p style="margin:0 0 {gap if i < len(paras) - 1 else 0}px">{"".join(spans)}</p>')
        body = "".join(out)
        if link:
            body = f'<a href="{link}" style="color:inherit;text-decoration:none">{body}</a>'
        flex = {"t": "flex-start", "m": "center", "b": "flex-end"}[v]
        ta = {"l": "left", "c": "center", "r": "right"}[align]
        # 1.5% narrower than in PowerPoint, so a small difference in text width cannot add a line there
        self.h.append(f'<div class="t" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;justify-content:{flex}">'
                      f'<div style="width:{w * 0.985:.1f}px;font-size:{size}px;line-height:{lead * NATURAL:.4f};text-align:{ta}">{body}</div></div>')

    def icon(self, name, x, y, s=48, way=None, pad=None, tile=None):
        way = way or ("white" if self.dark else "teal")
        if tile:
            pad = s * 0.14 if pad is None else pad
            self.box(x, y, s, s, tile, r=s * 0.26)
            x, y, s = x + pad, y + pad, s - 2 * pad
        self.pic(self.deck.icons / f"{name}-{way}.png", x, y, s, s, alt="")

    def pic(self, path, x, y, w, h, crop=None, alt="", frame=None, r=0):
        """crop = (left, top, right, bottom) as fractions cut away."""
        path = pathlib.Path(path)
        p = self.s.shapes.add_picture(str(path), emu(x), emu(y), emu(w), emu(h))
        c = crop or (0, 0, 0, 0)
        p.crop_left, p.crop_top, p.crop_right, p.crop_bottom = c
        p._element.nvPicPr.cNvPr.set("descr", alt)
        if frame:
            p.line.color.rgb = rgb(frame); p.line.width = Pt(1)
        iw, ih = w / (1 - c[0] - c[2]), h / (1 - c[1] - c[3])
        self.h.append(f'<div style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;overflow:hidden;border-radius:{r}px;{"outline:1.3px solid #" + frame if frame else ""}">'
                      f'<img src="{path.resolve().as_uri()}" style="position:absolute;left:{-iw * c[0]}px;top:{-ih * c[1]}px;width:{iw}px;height:{ih}px"></div>')

    def back(self, p):
        """Send a picture behind everything else, the title included."""
        tree = self.s.shapes._spTree; tree.remove(p._element); tree.insert(2 + self.under, p._element); self.h.insert(self.under, self.h.pop()); self.under += 1

    def art(self, name, x=0, y=0, w=1280, h=720, alt="", behind=True):
        """A drawing from proposal/art: the SVG for new versions of PowerPoint, the PNG for everything else."""
        svg, png = self.deck.arts / f"{name}.svg", self.deck.arts / f"{name}.png"
        p = self.s.shapes.add_picture(str(png), emu(x), emu(y), emu(w), emu(h)); p._element.nvPicPr.cNvPr.set("descr", alt)
        part = self.deck.svg.get(name) or self.deck.svg.setdefault(name, Part(PackURI(f"/ppt/media/art-{name}.svg"), "image/svg+xml", self.deck.prs.part.package, svg.read_bytes()))
        blip = p._element.find(".//" + qn("a:blip")); ext = etree.SubElement(etree.SubElement(blip, qn("a:extLst")), qn("a:ext"), uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}")
        etree.SubElement(ext, "{%s}svgBlip" % ASVG, nsmap={"asvg": ASVG}).set(qn("r:embed"), self.s.part.relate_to(part, RT.IMAGE))
        self.h.append(f'<img src="{svg.resolve().as_uri()}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px">')
        if behind:
            self.back(p)

    def plate(self, path, x=0, y=0, w=1280, h=720, crop=None, alt=""):
        """A 3D picture, behind the text."""
        self.pic(path, x, y, w, h, crop, alt); self.back(self.s.shapes[-1])

    def arrow(self, x1, y1, x2, y2, color=TEAL, sw=3, dash=False):
        c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x1), emu(y1), emu(x2), emu(y2))
        c.line.color.rgb = rgb(color); c.line.width = Pt(sw * 0.75)
        if dash:
            c.line.dash_style = MSO_LINE.DASH
        ln = c.line._get_or_add_ln()
        ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
        i = f"m{len(self.h)}_{id(self) % 9999}"
        self.h.append(f'<svg style="left:0;top:0" width="1280" height="720"><defs><marker id="{i}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="3.4" markerHeight="3.4" orient="auto"><path d="M0 0L10 5L0 10z" fill="#{color}"/></marker></defs>'
                      f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="#{color}" stroke-width="{sw}" {"stroke-dasharray=8,5" if dash else ""} marker-end="url(#{i})"/></svg>')

    # --- data -------------------------------------------------------------
    def bars(self, x, y, w, h, cats, vals, colors, top, size=20, fmt="{}"):
        """Native bar chart with one highlighted bar."""
        cd = CategoryChartData(); cd.categories = cats; cd.add_series("n", vals)
        ch = self.s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, emu(x), emu(y), emu(w), emu(h), cd).chart
        ch.has_legend = False; ch.has_title = False
        ch.font.size, ch.font.name = Pt(size * 0.75), FONT
        va, ca = ch.value_axis, ch.category_axis
        va.maximum_scale, va.minimum_scale = top, 0
        va.visible = False; va.has_major_gridlines = False
        ca.format.line.color.rgb = rgb(LINE); ca.tick_labels.font.color.rgb = rgb(INK)
        ca.has_major_gridlines = False
        pl = ch.plots[0]; pl.gap_width = 55; pl.has_data_labels = True
        dl = pl.data_labels; dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size, dl.font.bold, dl.font.name = Pt(size * 1.7 * 0.75), True, FONT
        dl.font.color.rgb = rgb(INK)
        for i, c in enumerate(colors):
            f = pl.series[0].points[i].format.fill; f.solid(); f.fore_color.rgb = rgb(c)
        n, base, plot = len(vals), h - size * 2.9, h - size * 2.9 - size * 2.4
        bw = w / n
        for i, val in enumerate(vals):
            bh = plot * val / top
            self.h.append(f'<div style="left:{x + bw * i + bw * .18}px;top:{y + base - bh}px;width:{bw * .64}px;height:{max(bh, 0)}px;background:#{colors[i]}"></div>')
            self.h.append(f'<div style="left:{x + bw * i}px;top:{y + base - bh - size * 2.1}px;width:{bw}px;text-align:center;font:700 {size * 1.7}px Arial;color:#{INK}">{val}</div>')
            self.h.append(f'<div style="left:{x + bw * i}px;top:{y + base + 8}px;width:{bw}px;text-align:center;font:{size}px/1.15 Arial;color:#{INK}">{html.escape(cats[i])}</div>')
        self.h.append(f'<div style="left:{x}px;top:{y + base}px;width:{w}px;height:1.5px;background:#{LINE}"></div>')

    def table(self, x, y, widths, row_h, rows, size=16, head=NAVY, styles=None, rule=0):
        """styles(r, c, text) -> (fill, color, bold) or None."""
        n, m = len(rows), len(widths)
        hs = row_h if isinstance(row_h, list) else [row_h] * n
        g = self.s.shapes.add_table(n, m, emu(x), emu(y), emu(sum(widths)), emu(sum(hs)))
        tb = g.table
        tid = g._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId"))
        if tid is not None:
            tid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # no style, no grid
        for c, w in enumerate(widths):
            tb.columns[c].width = emu(w)
        yy = y
        for r in range(n):
            tb.rows[r].height = emu(hs[r]); xx = x
            for c in range(m):
                t = rows[r][c]
                fill, col, b = (head, WHITE, True) if r == 0 else (WHITE if r % 2 else TINT, INK, False)
                if styles and styles(r, c, t):
                    f2, c2, b2 = styles(r, c, t); fill, col, b = f2 or fill, c2 or col, b if b2 is None else b2
                cell = tb.cell(r, c); cell.fill.solid(); cell.fill.fore_color.rgb = rgb(fill)
                cell.margin_left = cell.margin_right = emu(10); cell.margin_top = cell.margin_bottom = emu(3)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                if rule:  # white lines between the cells
                    pr = cell._tc.get_or_add_tcPr()
                    for k, side in enumerate(("lnL", "lnR", "lnT", "lnB")):
                        ln = pr.makeelement(qn(f"a:{side}"), {"w": str(int(rule * 9525)), "cmpd": "sng"}); fl = etree.SubElement(ln, qn("a:solidFill")); etree.SubElement(fl, qn("a:srgbClr"), val=WHITE); pr.insert(k, ln)
                p = cell.text_frame.paragraphs[0]; p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
                sp = []
                for t2, c3, b3 in runs(t, col, b):
                    q = p.add_run(); q.text = t2; q.font.name, q.font.size, q.font.bold = FONT, Pt(size * 0.75), b3
                    q.font.color.rgb = rgb(c3)
                    sp.append(f'<span style="color:#{c3};font-weight:{700 if b3 else 400}">{html.escape(t2)}</span>')
                self.h.append(f'<div class="t" style="left:{xx}px;top:{yy}px;width:{widths[c]}px;height:{hs[r]}px;background:#{fill};{f"box-shadow:inset 0 0 0 {rule / 2}px #fff;" if rule else ""}justify-content:center">'
                              f'<div style="margin:0 10px;width:{(widths[c] - 20) * .985:.1f}px;font-size:{size}px;line-height:{NATURAL};text-align:{"left" if c == 0 else "center"}">{"".join(sp)}</div></div>')
                xx += widths[c]
            yy += hs[r]

    def notes(self, s):
        self.s.notes_slide.notes_text_frame.text = s


class Deck:
    def __init__(self, icons, arts, title, lang):
        self.prs = Presentation(); self.prs.slide_width, self.prs.slide_height = emu(1280), emu(720)
        self.icons, self.slides, self.lang, self.arts, self.svg = pathlib.Path(icons), [], lang, pathlib.Path(arts), {}
        cp = self.prs.core_properties; cp.title, cp.author, cp.language = title, "Second Thought", lang
        self.name = title

    def slide(self, bg=WHITE):
        s = Slide(self, bg); self.slides.append(s); return s

    def save(self, path):
        el, ids = self.prs.part._element, [k for k, r in self.prs.part.rels.items() if r.reltype == RT.NOTES_MASTER]
        if ids and el.find(qn("p:notesMasterIdLst")) is None:  # python-pptx leaves this out, and Keynote then refuses the file
            lst = etree.Element(qn("p:notesMasterIdLst")); etree.SubElement(lst, qn("p:notesMasterId")).set(qn("r:id"), ids[0]); el.find(qn("p:sldMasterIdLst")).addnext(lst)
        self.prs.save(path)

    def page(self):
        body = "".join(f'<section style="background:#{s.bg}">{"".join(s.h)}</section>' for s in self.slides)
        return f'''<!doctype html><html lang="{self.lang}"><meta charset="utf8"><title>{html.escape(self.name)}</title><style>
@page{{size:1280px 720px;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font-family:Arial;-webkit-print-color-adjust:exact;print-color-adjust:exact}}
section{{position:relative;width:1280px;height:720px;overflow:hidden;break-after:page}}section>*{{position:absolute}}
.t{{display:flex;flex-direction:column}}</style>{body}
<script>const bad=[];document.querySelectorAll('section').forEach((s,i)=>s.querySelectorAll('.t').forEach(t=>{{const d=t.firstElementChild,x=d.textContent.slice(0,46);
if(d.scrollHeight>t.clientHeight+1||d.scrollWidth>d.clientWidth+1)bad.push(`slide ${{i+1}} OVERFLOW ${{d.scrollHeight}}>${{t.clientHeight}}: ${{x}}`);
const b=t.getBoundingClientRect(),q=s.getBoundingClientRect();if(b.right>q.right+1||b.bottom>q.bottom+1)bad.push(`slide ${{i+1}} OFF SLIDE: ${{x}}`);
d.querySelectorAll('p').forEach(p=>{{const w=[...p.childNodes].flatMap(n=>{{const o=[],tn=n.firstChild,re=/\\S+/g;let m;while(tn&&(m=re.exec(tn.data))){{const r=document.createRange();r.setStart(tn,m.index);r.setEnd(tn,m.index+m[0].length);o.push([Math.round(r.getBoundingClientRect().bottom/6),m[0]])}}return o}});
if(w.length>5){{const l=w[w.length-1][0],k=w.filter(a=>Math.abs(a[0]-l)<=1).length;if(k===1&&Math.abs(w[0][0]-l)>1)bad.push(`slide ${{i+1}} lone word "${{w[w.length-1][1]}}": ${{x}}`)}}}})}}));
document.documentElement.dataset.bad=bad.join(' || ')</script></html>'''
