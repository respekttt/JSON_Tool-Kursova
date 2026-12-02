"""Мінімальний набір примітивів UML поверх Pillow.

Координати задаються в логічних одиницях; полотно 1000 одиниць завширшки
вставляється у записку на 16,5 см, тому шрифт 20 одиниць дає близько 9,3 pt.
Зображення рендериться з масштабом S для чіткості під час друку.
"""
from PIL import Image, ImageDraw, ImageFont
import math

S = 2
FONT_DIR = "C:/Windows/Fonts/"
BASE = 20


def font(size=BASE, bold=False, italic=False):
    name = "arial" + ("bd" if bold and not italic else "") + ("i" if italic and not bold else "") + \
           ("bi" if bold and italic else "")
    name = {"arialbdi": "arialbi"}.get(name, name)
    return ImageFont.truetype(FONT_DIR + name + ".ttf", int(size * S))


class Box:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h

    def top(self, f=0.5):
        return (self.x + self.w * f, self.y)

    def bottom(self, f=0.5):
        return (self.x + self.w * f, self.y + self.h)

    def left(self, f=0.5):
        return (self.x, self.y + self.h * f)

    def right(self, f=0.5):
        return (self.x + self.w, self.y + self.h * f)

    @property
    def cx(self):
        return self.x + self.w / 2

    @property
    def cy(self):
        return self.y + self.h / 2


class _PilDiagram:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.img = Image.new("RGB", (int(w * S), int(h * S)), "white")
        self.d = ImageDraw.Draw(self.img)

    # ---- базові ----
    def _p(self, pt):
        return (pt[0] * S, pt[1] * S)

    def text_size(self, text, f):
        b = self.d.textbbox((0, 0), text, font=f)
        return (b[2] - b[0]) / S, (b[3] - b[1]) / S

    def text(self, x, y, text, f=None, anchor="la", fill="black"):
        f = f or font()
        self.d.text(self._p((x, y)), text, font=f, fill=fill, anchor=anchor)

    def mtext(self, cx, cy, text, f=None, spacing=1.25):
        """Багаторядковий текст, центрований у точці."""
        f = f or font()
        lines = text.split("\n")
        lh = f.size / S * spacing
        y0 = cy - lh * (len(lines) - 1) / 2
        for i, line in enumerate(lines):
            self.text(cx, y0 + i * lh, line, f, anchor="mm")

    def rect(self, x, y, w, h, fill="white", width=1.5, dash=False, radius=0):
        if dash:
            pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
            self.polyline(pts, dash=True, width=width)
            return
        if radius:
            self.d.rounded_rectangle([self._p((x, y)), self._p((x + w, y + h))], radius=radius * S,
                                     outline="black", fill=fill, width=int(width * S))
        else:
            self.d.rectangle([self._p((x, y)), self._p((x + w, y + h))], outline="black", fill=fill,
                             width=int(width * S))

    def segment(self, a, b, dash=False, width=1.5):
        if not dash:
            self.d.line([self._p(a), self._p(b)], fill="black", width=int(width * S))
            return
        L = math.dist(a, b)
        if L == 0:
            return
        n = int(L // 10)
        for i in range(n + 1):
            t0 = i * 10 / L
            t1 = min((i * 10 + 6) / L, 1)
            if t0 >= 1:
                break
            p0 = (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0)
            p1 = (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)
            self.d.line([self._p(p0), self._p(p1)], fill="black", width=int(width * S))

    def polyline(self, pts, dash=False, width=1.5):
        for a, b in zip(pts, pts[1:]):
            self.segment(a, b, dash, width)

    # ---- стрілки ----
    def _head(self, tip, frm, kind):
        ang = math.atan2(tip[1] - frm[1], tip[0] - frm[0])

        def pt(dist, off):
            return (tip[0] - dist * math.cos(ang) + off * math.sin(ang),
                    tip[1] - dist * math.sin(ang) - off * math.cos(ang))

        if kind == "open":
            self.segment(pt(14, 7), tip)
            self.segment(pt(14, -7), tip)
            return tip
        if kind in ("triangle", "filled"):
            poly = [tip, pt(18, 10), pt(18, -10)]
            self.d.polygon([self._p(p) for p in poly], outline="black",
                           fill="black" if kind == "filled" else "white", width=int(1.5 * S))
            return pt(18, 0)
        if kind in ("diamond", "fdiamond"):
            poly = [tip, pt(12, 7), pt(24, 0), pt(12, -7)]
            self.d.polygon([self._p(p) for p in poly], outline="black",
                           fill="black" if kind == "fdiamond" else "white", width=int(1.5 * S))
            return pt(24, 0)
        return tip

    def arrow(self, pts, head="open", tail=None, dash=False, label=None, lpos=None, lanchor="mm",
              mult_head=None, mult_tail=None):
        pts = list(pts)
        end = self._head(pts[-1], pts[-2], head) if head else pts[-1]
        start = self._head(pts[0], pts[1], tail) if tail else pts[0]
        self.polyline([start] + pts[1:-1] + [end], dash=dash)
        if label:
            if lpos is None:
                a, b = pts[len(pts) // 2 - 1], pts[len(pts) // 2]
                lpos = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 12)
            self.label(lpos, label, lanchor)
        if mult_head:
            self.label(mult_head[1], mult_head[0], mult_head[2] if len(mult_head) > 2 else "mm")
        if mult_tail:
            self.label(mult_tail[1], mult_tail[0], mult_tail[2] if len(mult_tail) > 2 else "mm")

    def label(self, pos, text, anchor="mm", size=BASE - 1):
        f = font(size)
        lines = text.split("\n")
        lh = size * 1.2
        for i, line in enumerate(lines):
            w, h = self.text_size(line, f)
            x, y = pos[0], pos[1] + i * lh
            # білий фон під підписом, щоб лінії не перекреслювали текст
            bx = x - w / 2 if anchor[0] == "m" else (x - w if anchor[0] == "r" else x)
            self.d.rectangle([self._p((bx - 2, y - size * 0.6)), self._p((bx + w + 2, y + size * 0.6))], fill="white")
            self.text(x, y, line, f, anchor=anchor)

    # ---- UML-елементи ----
    def cls(self, x, y, name, attrs=(), methods=(), stereo=None, w=None, abstract=False, size=BASE):
        fn = font(size, bold=True, italic=abstract)
        fs = font(size - 2, italic=True)
        fa = font(size)
        pad = 8
        lh = size * 1.32
        widths = [self.text_size(name, fn)[0]]
        if stereo:
            widths.append(self.text_size("«" + stereo + "»", fs)[0])
        widths += [self.text_size(t, fa)[0] for t in list(attrs) + list(methods)]
        w = w or max(widths) + 2 * pad + 4
        head_h = lh + pad + (lh if stereo else 0)
        attr_h = (len(attrs) * lh + pad) if attrs else 10
        meth_h = (len(methods) * lh + pad) if methods else 10
        h = head_h + attr_h + meth_h
        self.rect(x, y, w, h)
        cy = y + pad / 2 + lh / 2
        if stereo:
            self.text(x + w / 2, cy, "«" + stereo + "»", fs, anchor="mm")
            cy += lh
        self.text(x + w / 2, cy, name, fn, anchor="mm")
        yy = y + head_h
        self.segment((x, yy), (x + w, yy))
        for i, a in enumerate(attrs):
            self.text(x + pad, yy + pad / 2 + i * lh + lh / 2, a, fa, anchor="lm")
        yy += attr_h
        self.segment((x, yy), (x + w, yy))
        for i, m in enumerate(methods):
            self.text(x + pad, yy + pad / 2 + i * lh + lh / 2, m, fa, anchor="lm")
        return Box(x, y, w, h)

    def note(self, x, y, text, w=None, size=BASE - 1):
        f = font(size)
        lines = text.split("\n")
        w = w or max(self.text_size(t, f)[0] for t in lines) + 24
        h = len(lines) * size * 1.3 + 14
        c = 12
        poly = [(x, y), (x + w - c, y), (x + w, y + c), (x + w, y + h), (x, y + h)]
        self.d.polygon([self._p(p) for p in poly], outline="black", fill="white", width=int(1.5 * S))
        self.polyline([(x + w - c, y), (x + w - c, y + c), (x + w, y + c)])
        for i, t in enumerate(lines):
            self.text(x + 10, y + 7 + i * size * 1.3 + size * 0.65, t, f, anchor="lm")
        return Box(x, y, w, h)

    def package(self, x, y, w, h, name, size=BASE):
        f = font(size, bold=True)
        tw = self.text_size(name, f)[0] + 20
        self.rect(x, y - 28, tw, 28)
        self.text(x + 10, y - 14, name, f, anchor="lm")
        self.rect(x, y, w, h)
        return Box(x, y, w, h)

    def actor(self, cx, top, name):
        r = 14
        self.d.ellipse([self._p((cx - r, top)), self._p((cx + r, top + 2 * r))], outline="black", width=int(1.5 * S))
        neck = top + 2 * r
        self.segment((cx, neck), (cx, neck + 40))
        self.segment((cx - 26, neck + 14), (cx + 26, neck + 14))
        self.segment((cx, neck + 40), (cx - 22, neck + 76))
        self.segment((cx, neck + 40), (cx + 22, neck + 76))
        self.text(cx, neck + 96, name, font(), anchor="mm")
        return Box(cx - 26, top, 52, 2 * r + 76)

    def usecase(self, cx, cy, text, w=300, h=62):
        self.d.ellipse([self._p((cx - w / 2, cy - h / 2)), self._p((cx + w / 2, cy + h / 2))],
                       outline="black", fill="white", width=int(1.5 * S))
        self.mtext(cx, cy, text, font(BASE - 1))
        return Box(cx - w / 2, cy - h / 2, w, h)

    def node(self, x, y, w, h, title, depth=14):
        poly = [(x, y), (x + depth, y - depth), (x + w + depth, y - depth), (x + w + depth, y + h - depth), (x + w, y + h)]
        self.d.polygon([self._p(p) for p in poly], outline="black", fill="white", width=int(1.5 * S))
        self.segment((x + w, y), (x + w + depth, y - depth))
        self.rect(x, y, w, h)
        self.mtext(x + w / 2, y + 26, title, font(BASE, bold=True))
        return Box(x, y, w, h)

    def component(self, x, y, w, h, text, stereo="component"):
        self.rect(x, y, w, h)
        ix, iy = x + w - 30, y + 8
        self.rect(ix, iy, 20, 24, width=1.2)
        self.rect(ix - 5, iy + 4, 10, 5, width=1.2)
        self.rect(ix - 5, iy + 14, 10, 5, width=1.2)
        self.text(x + w / 2 - 10, y + 22, "«" + stereo + "»", font(BASE - 2, italic=True), anchor="mm")
        self.mtext(x + w / 2, y + h / 2 + 12, text, font(BASE, bold=True))
        return Box(x, y, w, h)

    def artifact(self, x, y, w, h, text):
        self.rect(x, y, w, h)
        self.text(x + 10, y + 18, "«artifact»", font(BASE - 2, italic=True), anchor="lm")
        self.mtext(x + w / 2, y + h / 2 + 10, text, font(BASE - 1))
        return Box(x, y, w, h)

    # ---- послідовності ----
    def lifeline(self, cx, top, name, bottom, w=None):
        f = font(BASE - 1)
        lines = name.split("\n")
        w = w or max(self.text_size(t, f)[0] for t in lines) + 20
        h = len(lines) * 24 + 12
        self.rect(cx - w / 2, top, w, h)
        self.mtext(cx, top + h / 2, name, f)
        self.segment((cx, top + h), (cx, bottom), dash=True)
        return top + h

    def activation(self, cx, y0, y1):
        self.rect(cx - 6, y0, 12, y1 - y0)

    def message(self, x1, x2, y, text, reply=False, self_call=False):
        if self_call:
            pts = [(x1 + 6, y), (x1 + 50, y), (x1 + 50, y + 26), (x1 + 6, y + 26)]
            self.arrow(pts, head="open", dash=reply)
            self.label((x1 + 56, y + 12), text, anchor="lm")
            return
        self.arrow([(x1, y), (x2, y)], head="open" if reply else "filled", dash=reply)
        self.label(((x1 + x2) / 2, y - 13), text)

    def save(self, path):
        self.img.save(path, dpi=(300, 300))


# ---- запис викликів для експорту в draw.io ----
RECORDED = ["cls", "rect", "text", "mtext", "label", "segment", "polyline", "arrow", "usecase", "actor",
            "node", "component", "artifact", "package", "note", "lifeline", "activation", "message"]


class Diagram(_PilDiagram):
    """Малює PNG і паралельно запам'ятовує елементи, щоб зберегти редагований файл .drawio."""

    def __init__(self, w, h):
        super().__init__(w, h)
        self.rec = []
        self._depth = 0

    def save(self, path):
        super().save(path)
        import os
        import drawio
        name = os.path.splitext(os.path.basename(path))[0]
        out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "drawio", name + ".drawio")
        drawio.write(out, name, self)


def _wrap(name):
    orig = getattr(_PilDiagram, name)

    def f(self, *a, **k):
        top = self._depth == 0
        self._depth += 1
        try:
            res = orig(self, *a, **k)
        finally:
            self._depth -= 1
        if top:
            self.rec.append((name, a, k, res))
        return res
    return f


for _n in RECORDED:
    setattr(Diagram, _n, _wrap(_n))
