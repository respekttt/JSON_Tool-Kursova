"""Переводить записані виклики uml.Diagram у файл draw.io (mxGraph XML).

Файл відкривається в draw.io / diagrams.net для ручного редагування. Стрілки прив'язані
до блоків, тому після перетягування блоку вони тягнуться слідом. Сітку вимкнено,
фон білий, отже PNG з draw.io відповідає вимогам кафедри без додаткових налаштувань.
"""
import inspect
import os
from html import escape
from xml.sax.saxutils import quoteattr

import uml

BASE = uml.BASE
HEADS = {
    None: "endArrow=none;", "open": "endArrow=open;endFill=0;endSize=12;",
    "triangle": "endArrow=block;endFill=0;endSize=16;", "filled": "endArrow=block;endFill=1;endSize=12;",
    "diamond": "endArrow=diamond;endFill=0;endSize=20;", "fdiamond": "endArrow=diamond;endFill=1;endSize=20;",
}
FONT = "fontFamily=Arial;fontColor=#000000;"
LINE = "strokeColor=#000000;strokeWidth=1.5;"


def _args(name, a, k):
    sig = inspect.signature(getattr(uml._PilDiagram, name))
    b = sig.bind(None, *a, **k)
    b.apply_defaults()
    return b.arguments


def _font(f):
    if f is None:
        return BASE, False, False
    path = os.path.basename(getattr(f, "path", "arial.ttf")).lower()
    bold = "bd" in path or path.startswith("arialbi")
    italic = path.endswith("i.ttf")
    return f.size / uml.S, bold, italic


def _lines(text):
    return "<br>".join(escape(t) for t in text.split("\n"))


class _Writer:
    def __init__(self):
        self.cells = []
        self.boxes = []  # (id, Box) для прив'язки стрілок
        self.n = 1

    def id(self):
        self.n += 1
        return f"c{self.n}"

    def vertex(self, value, style, x, y, w, h, parent="1", connectable=True, box=True):
        cid = self.id()
        self.cells.append(
            f'<mxCell id="{cid}" value={quoteattr(value)} style={quoteattr(style)} vertex="1" parent="{parent}"'
            + ('' if connectable else ' connectable="0"') + '>'
            f'<mxGeometry x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" as="geometry"/></mxCell>')
        if box:
            self.boxes.append((cid, uml.Box(x, y, w, h)))
        return cid

    def text(self, value, x, y, w, h, size, align="center", bold=False, italic=False):
        style = (f"text;html=1;{FONT}fontSize={size:.0f};align={align};verticalAlign=middle;"
                 f"whiteSpace=nowrap;fontStyle={(1 if bold else 0) + (2 if italic else 0)};")
        return self.vertex(value, style, x, y, w, h, box=False)

    def _attach(self, p):
        best = None
        for cid, b in self.boxes:
            on_x = b.x - 3 <= p[0] <= b.x + b.w + 3
            on_y = b.y - 3 <= p[1] <= b.y + b.h + 3
            near = min(abs(p[0] - b.x), abs(p[0] - b.x - b.w), abs(p[1] - b.y), abs(p[1] - b.y - b.h)) <= 4
            if on_x and on_y and near and (best is None or b.w * b.h < best[1].w * best[1].h):
                best = (cid, b)
        if best is None:
            return None, ""
        cid, b = best
        fx = min(max((p[0] - b.x) / b.w, 0), 1)
        fy = min(max((p[1] - b.y) / b.h, 0), 1)
        return cid, f"{fx:.3f};{fy:.3f}"

    def edge(self, pts, head=None, tail=None, dash=False, label=None, extras=()):
        src, sc = self._attach(pts[0])
        dst, dc = self._attach(pts[-1])
        style = f"edgeStyle=none;rounded=0;html=1;{LINE}{FONT}fontSize={BASE - 1};labelBackgroundColor=#FFFFFF;"
        style += HEADS[head]
        style += HEADS[tail].replace("end", "start") if tail else "startArrow=none;"
        if dash:
            style += "dashed=1;"
        if src:
            x, y = sc.split(";")
            style += f"exitX={x};exitY={y};exitDx=0;exitDy=0;"
        if dst:
            x, y = dc.split(";")
            style += f"entryX={x};entryY={y};entryDx=0;entryDy=0;"
        eid = self.id()
        attrs = (f' source="{src}"' if src else "") + (f' target="{dst}"' if dst else "")
        geo = '<mxGeometry relative="1" as="geometry">'
        if not src:
            geo += f'<mxPoint x="{pts[0][0]:.1f}" y="{pts[0][1]:.1f}" as="sourcePoint"/>'
        if not dst:
            geo += f'<mxPoint x="{pts[-1][0]:.1f}" y="{pts[-1][1]:.1f}" as="targetPoint"/>'
        if len(pts) > 2:
            geo += '<Array as="points">' + "".join(
                f'<mxPoint x="{p[0]:.1f}" y="{p[1]:.1f}"/>' for p in pts[1:-1]) + "</Array>"
        geo += "</mxGeometry>"
        self.cells.append(f'<mxCell id="{eid}" value={quoteattr(_lines(label) if label else "")} '
                          f'style={quoteattr(style)} edge="1" parent="1"{attrs}>{geo}</mxCell>')
        # кратності та підписи біля кінців лінії
        for text, rel in extras:
            lid = self.id()
            self.cells.append(
                f'<mxCell id="{lid}" value={quoteattr(_lines(text))} '
                f'style="edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;{FONT}fontSize={BASE - 1};'
                f'labelBackgroundColor=#FFFFFF;" vertex="1" connectable="0" parent="{eid}">'
                f'<mxGeometry x="{rel}" y="-14" relative="1" as="geometry"><mxPoint as="offset"/></mxGeometry></mxCell>')
        return eid


def write(path, name, diagram):
    w = _Writer()
    for meth, a, k, res in diagram.rec:
        g = _args(meth, a, k)
        if meth == "cls":
            b = res
            head = (f'<i style="font-size:{BASE - 2}px">«{escape(g["stereo"])}»</i><br>' if g["stereo"] else "")
            name_html = f'<b>{"<i>" if g["abstract"] else ""}{escape(g["name"])}{"</i>" if g["abstract"] else ""}</b>'
            html = f'<p style="margin:4px 0 0 0;text-align:center">{head}{name_html}</p><hr size="1" style="border-style:solid;margin:3px 0;"/>'
            html += '<p style="margin:0 0 0 8px;line-height:1.25;">' + "<br>".join(escape(t) for t in g["attrs"]) + "</p>"
            html += '<hr size="1" style="border-style:solid;margin:3px 0;"/><p style="margin:0 0 0 8px;line-height:1.25;">' + \
                    "<br>".join(escape(t) for t in g["methods"]) + "</p>"
            w.vertex(html, f"verticalAlign=top;align=left;overflow=fill;html=1;whiteSpace=wrap;rounded=0;"
                           f"{FONT}{LINE}fillColor=#FFFFFF;fontSize={g['size']};", b.x, b.y, b.w,
                     # у draw.io рядки HTML трохи вищі, ніж у Pillow: додаємо запас, щоб текст не обрізався
                     b.h + 2 * (len(g["attrs"]) + len(g["methods"])))
        elif meth == "rect":
            st = f"rounded={1 if g['radius'] else 0};whiteSpace=wrap;html=1;fillColor=#FFFFFF;{LINE}"
            if g["dash"]:
                st += "dashed=1;"
            w.vertex("", st, g["x"], g["y"], g["w"], g["h"])
        elif meth in ("text", "mtext", "label"):
            if meth == "label":
                size, bold, italic = g["size"], False, False
                x, y = g["pos"]
                anchor = g["anchor"]
                txt = g["text"]
            else:
                size, bold, italic = _font(g["f"])
                x, y = (g["x"], g["y"]) if meth == "text" else (g["cx"], g["cy"])
                anchor = g["anchor"] if meth == "text" else "mm"
                txt = g["text"]
            lines = txt.split("\n")
            tw = max(len(t) for t in lines) * size * 0.56 + 8
            th = len(lines) * size * 1.25 + 4
            if anchor[0] == "m":
                left, align = x - tw / 2, "center"
            elif anchor[0] == "r":
                left, align = x - tw, "right"
            else:
                left, align = x - 4, "left"
            top = y - th / 2 if anchor[1] == "m" else y - 4
            w.text(_lines(txt), left, top, tw, th, size, align, bold, italic)
        elif meth == "segment":
            w.edge([g["a"], g["b"]], dash=g["dash"])
        elif meth == "polyline":
            w.edge(list(g["pts"]), dash=g["dash"])
        elif meth == "arrow":
            extras = []
            if g["mult_head"]:
                extras.append((g["mult_head"][0], 0.8))
            if g["mult_tail"]:
                extras.append((g["mult_tail"][0], -0.8))
            w.edge(list(g["pts"]), g["head"], g["tail"], g["dash"], g["label"], extras)
        elif meth == "usecase":
            b = res
            w.vertex(_lines(g["text"]), f"ellipse;whiteSpace=wrap;html=1;fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE - 1};",
                     b.x, b.y, b.w, b.h)
        elif meth == "actor":
            cx, top = g["cx"], g["top"]
            w.vertex(escape(g["name"]), f"shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;"
                                        f"outlineConnect=0;fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE};",
                     cx - 26, top, 52, 104)
        elif meth == "node":
            d = g["depth"]
            w.vertex(_lines(g["title"]), f"shape=cube;size={d};flipH=1;whiteSpace=wrap;html=1;verticalAlign=top;"
                                         f"spacingTop={d + 6};fontStyle=1;fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE};",
                     g["x"], g["y"] - d, g["w"] + d, g["h"] + d)
        elif meth == "component":
            w.vertex(f'<i>«{escape(g["stereo"])}»</i><br><b>{_lines(g["text"])}</b>',
                     f"shape=component;align=center;whiteSpace=wrap;html=1;fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE};",
                     g["x"], g["y"], g["w"], g["h"])
        elif meth == "artifact":
            w.vertex(f'<i>«artifact»</i><br>{_lines(g["text"])}',
                     f"whiteSpace=wrap;html=1;fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE - 1};",
                     g["x"], g["y"], g["w"], g["h"])
        elif meth == "package":
            w.vertex(f'<b>{escape(g["name"])}</b>',
                     f"shape=folder;tabWidth={len(g['name']) * g['size'] * 0.6 + 20:.0f};tabHeight=28;tabPosition=left;"
                     f"html=1;whiteSpace=wrap;verticalAlign=top;align=left;spacingLeft=10;spacingTop=-26;"
                     f"fillColor=#FFFFFF;{LINE}{FONT}fontSize={g['size']};",
                     g["x"], g["y"] - 28, g["w"], g["h"] + 28)
        elif meth == "note":
            b = res
            w.vertex(_lines(g["text"]), f"shape=note;size=12;whiteSpace=wrap;html=1;align=left;spacingLeft=8;"
                                        f"fillColor=#FFFFFF;{LINE}{FONT}fontSize={g['size']};", b.x, b.y, b.w, b.h)
        elif meth == "lifeline":
            lines = g["name"].split("\n")
            lw = g["w"] or max(len(t) for t in lines) * (BASE - 1) * 0.56 + 20
            hh = len(lines) * 24 + 12
            w.vertex(_lines(g["name"]), f"shape=umlLifeline;perimeter=lifelinePerimeter;whiteSpace=wrap;html=1;"
                                        f"container=0;size={hh};fillColor=#FFFFFF;{LINE}{FONT}fontSize={BASE - 1};",
                     g["cx"] - lw / 2, g["top"], lw, g["bottom"] - g["top"], box=False)
        elif meth == "activation":
            w.vertex("", f"html=1;fillColor=#FFFFFF;{LINE}", g["cx"] - 6, g["y0"], 12, g["y1"] - g["y0"])
        elif meth == "message":
            x1, x2, y = g["x1"], g["x2"], g["y"]
            if g["self_call"]:
                pts = [(x1 + 6, y), (x1 + 50, y), (x1 + 50, y + 26), (x1 + 6, y + 26)]
                w.edge(pts, "open", dash=g["reply"], label=g["text"])
            else:
                w.edge([(x1, y), (x2, y)], "open" if g["reply"] else "filled", dash=g["reply"], label=g["text"])

    xml = (f'<mxfile host="JSONTool-docs"><diagram name={quoteattr(name)} id="{name}">'
           f'<mxGraphModel dx="{diagram.w}" dy="{diagram.h}" grid="0" gridSize="10" guides="1" tooltips="1" '
           f'connect="1" arrows="1" fold="1" page="0" pageScale="1" pageWidth="{diagram.w}" '
           f'pageHeight="{diagram.h}" background="#FFFFFF" math="0" shadow="0"><root>'
           '<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(w.cells) + "</root></mxGraphModel></diagram></mxfile>")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
