"""Побудова файлів draw.io рідними UML-фігурами і експорт у PNG через draw.io desktop.

Ширина полотна до 800 одиниць, шрифт 16: після вставки на 16,5 см текст має близько 9 pt.
"""
import html
import os
import subprocess

FS = 16          # шрифт тексту в блоках
FS_EDGE = 16     # шрифт підписів на лініях
LINE = 20        # висота рядка в класі
CHAR = 8.6       # середня ширина символу при FS

DRAWIO = r"C:\Program Files\draw.io\draw.io.exe"

EDGE_BASE = f"html=1;rounded=0;fontSize={FS_EDGE};labelBackgroundColor=#ffffff;endSize=12;startSize=14;"
EDGES = {
    "assoc": "endArrow=open;endFill=0;",
    "line": "endArrow=none;",
    "dep": "endArrow=open;endFill=0;dashed=1;",
    "inherit": "endArrow=block;endFill=0;endSize=16;",
    "realize": "endArrow=block;endFill=0;endSize=16;dashed=1;",
    "comp": "startArrow=diamondThin;startFill=1;startSize=18;endArrow=open;endFill=0;",
    "comp_line": "startArrow=diamondThin;startFill=1;startSize=18;endArrow=none;",
    "aggr_line": "startArrow=diamondThin;startFill=0;startSize=18;endArrow=none;",
    "aggr": "startArrow=diamondThin;startFill=0;startSize=18;endArrow=open;endFill=0;",
    "msg": "endArrow=block;endFill=1;",
    "reply": "endArrow=open;endFill=0;dashed=1;",
}


def esc(s):
    return html.escape(s, quote=True)


def rows(lines):
    """Рядки класу: провідні пробіли стають &nbsp;, бо HTML їх згортає."""
    out = []
    for t in lines:
        n = len(t) - len(t.lstrip(" "))
        out.append("&nbsp;" * n + esc(t.lstrip(" ")))
    return "<br>".join(out)


def note_height(text, w):
    """Висота примітки, у яку вміщується текст: рядки рахуємо за середньою шириною символу."""
    import math
    import re
    lines = 0
    for chunk in text.split("<br>"):
        plain = html.unescape(re.sub(r"<[^>]+>", "", chunk))
        lines += max(1, math.ceil(len(plain) * CHAR / (w - 30)))
    return lines * LINE + 22


def width_for(lines, extra=20):
    return int(max(len(t) for t in lines) * CHAR + extra)


class Diagram:
    def __init__(self, name):
        self.name = name
        self.cells = []
        self.n = 1

    def _id(self):
        self.n += 1
        return f"c{self.n}"

    def _vertex(self, value, style, x, y, w, h, parent="1"):
        i = self._id()
        self.cells.append(
            f'<mxCell id="{i}" value="{esc(value)}" style="{style}" vertex="1" parent="{parent}">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return i

    # ---------- класи ----------
    def cls(self, x, y, name, attrs=(), methods=(), stereo=None, w=None, abstract=False, show_methods=True):
        head = (f"<i>«{esc(stereo)}»</i><br>" if stereo else "") + \
               (f"<b><i>{esc(name)}</i></b>" if abstract else f"<b>{esc(name)}</b>")
        start = LINE * (2 if stereo else 1) + 8
        w = w or width_for([name, "«" + (stereo or "") + "»"] + list(attrs) + list(methods), 24)
        a_h = LINE * len(attrs) + 8 if attrs else 10
        m_h = (LINE * len(methods) + 8 if methods else 10) if show_methods else 0
        h = start + a_h + (8 + m_h if show_methods else 0)
        style = (f"swimlane;html=1;fontStyle=0;align=center;verticalAlign=top;childLayout=stackLayout;"
                 f"horizontal=1;startSize={start};horizontalStack=0;resizeParent=1;resizeParentMax=0;"
                 f"resizeLast=0;collapsible=0;marginBottom=0;fontSize={FS};whiteSpace=wrap;fillColor=#ffffff;")
        cid = self._id()
        self.cells.append(
            f'<mxCell id="{cid}" value="{esc(head)}" style="{style}" vertex="1" parent="1">'
            f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        txt = (f"text;html=1;strokeColor=none;fillColor=none;align=left;verticalAlign=top;spacingLeft=6;"
               f"spacingTop=0;overflow=hidden;rotatable=0;fontSize={FS};whiteSpace=nowrap;")
        sep = "line;strokeWidth=1;fillColor=none;align=left;verticalAlign=middle;spacingTop=-1;rotatable=0;"
        self._vertex(rows(attrs), txt, 0, start, w, a_h, cid)
        if show_methods:
            self._vertex("", sep, 0, start + a_h, w, 8, cid)
            self._vertex(rows(methods), txt, 0, start + a_h + 8, w, m_h, cid)
        return Box(cid, x, y, w, h)

    def box(self, x, y, w, h, text, style="", fs=FS):
        st = f"rounded=0;whiteSpace=wrap;html=1;fontSize={fs};fillColor=#ffffff;" + style
        return Box(self._vertex(text, st, x, y, w, h), x, y, w, h)

    def note(self, x, y, w, h, text, fs=FS):
        st = (f"shape=note;whiteSpace=wrap;html=1;size=14;align=left;verticalAlign=top;spacingLeft=8;"
              f"spacingTop=4;fontSize={fs};fillColor=#ffffff;")
        h = max(h, note_height(text, w))  # примітка не повинна обрізати текст
        return Box(self._vertex(text, st, x, y, w, h), x, y, w, h)

    def text(self, x, y, w, h, value, fs=FS, style=""):
        st = f"text;html=1;align=center;verticalAlign=middle;fontSize={fs};" + style
        return Box(self._vertex(value, st, x, y, w, h), x, y, w, h)

    # ---------- з'єднання ----------
    def edge(self, src, tgt, kind="assoc", label=None, exit=None, entry=None, points=(), orth=True,
             labels=(), lx=0, ly=0, out=None, into=None):
        """out/into: абсолютні точки на межах блоків; так лінія між ними йде прямо."""
        if out:
            exit = src.rel(*out)
        if into:
            entry = tgt.rel(*into)
        st = EDGE_BASE + EDGES[kind] + ("edgeStyle=orthogonalEdgeStyle;" if orth else "")
        if exit:
            st += f"exitX={exit[0]};exitY={exit[1]};exitDx=0;exitDy=0;"
        if entry:
            st += f"entryX={entry[0]};entryY={entry[1]};entryDx=0;entryDy=0;"
        i = self._id()
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        geo = f'<mxGeometry relative="1" as="geometry">{arr}</mxGeometry>'
        self.cells.append(f'<mxCell id="{i}" value="" style="{st}" edge="1" parent="1" '
                          f'source="{src.id}" target="{tgt.id}">{geo}</mxCell>')
        if label:
            self.edge_label(i, label, 0, lx, ly)
        for text, pos, dx, dy in labels:
            self.edge_label(i, text, pos, dx, dy)
        return i

    def edge_label(self, edge_id, text, pos, dx=0, dy=0):
        j = self._id()
        st = f"edgeLabel;html=1;align=center;verticalAlign=middle;resizable=0;points=[];fontSize={FS_EDGE};"
        self.cells.append(
            f'<mxCell id="{j}" value="{esc(text)}" style="{st}" vertex="1" connectable="0" parent="{edge_id}">'
            f'<mxGeometry x="{pos}" relative="1" as="geometry"><mxPoint x="{dx}" y="{dy}" as="offset"/>'
            f'</mxGeometry></mxCell>')

    def line(self, p1, p2, kind="msg", label=None, points=(), ly=-12):
        """Вільна лінія між точками (повідомлення на діаграмі послідовності)."""
        st = EDGE_BASE + EDGES[kind]
        i = self._id()
        pts = "".join(f'<mxPoint x="{px}" y="{py}"/>' for px, py in points)
        arr = f'<Array as="points">{pts}</Array>' if pts else ""
        self.cells.append(
            f'<mxCell id="{i}" value="" style="{st}" edge="1" parent="1"><mxGeometry relative="1" as="geometry">'
            f'<mxPoint x="{p1[0]}" y="{p1[1]}" as="sourcePoint"/><mxPoint x="{p2[0]}" y="{p2[1]}" as="targetPoint"/>'
            f'{arr}</mxGeometry></mxCell>')
        if label:
            self.edge_label(i, label, 0, 0, ly)
        return i

    def xml(self):
        body = "".join(self.cells)
        return (f'<mxfile host="drawio"><diagram name="{esc(self.name)}" id="{self.name}">'
                f'<mxGraphModel dx="800" dy="600" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" '
                f'arrows="1" fold="1" page="0" pageScale="1" pageWidth="827" pageHeight="1169" '
                f'background="#ffffff" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                f'{body}</root></mxGraphModel></diagram></mxfile>')

    def save(self, src_dir, img_dir):
        path = os.path.join(src_dir, self.name + ".drawio")
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.xml())
        png = os.path.join(img_dir, self.name + ".png")
        subprocess.run([DRAWIO, "--export", "--format", "png", "--scale", "2", "--border", "12",
                        "--output", png, path], check=True, capture_output=True)
        return png


class Box:
    def __init__(self, id_, x, y, w, h):
        self.id, self.x, self.y, self.w, self.h = id_, x, y, w, h

    def rel(self, x, y):
        return (round((x - self.x) / self.w, 4), round((y - self.y) / self.h, 4))

    @property
    def bottom(self):
        return self.y + self.h

    @property
    def right(self):
        return self.x + self.w
