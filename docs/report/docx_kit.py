"""Допоміжні функції для збирання записки на основі шаблону кафедри (python-docx)."""
import copy
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


def set_text(p, text):
    """Замінює текст абзацу, зберігаючи формат першого фрагмента."""
    runs = p.runs
    if not runs:
        p.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r._r.getparent().remove(r._r)


class Writer:
    def __init__(self, doc, img_dir):
        self.doc = doc
        self.body = doc.element.body
        self.sect = self.body[-1]  # останній sectPr лишається в кінці
        self.img_dir = img_dir
        self.chapter = 0
        self.fig = 0
        self.tab = 0
        self.refs = {}

    # ---- базове ----
    def _new_p(self, style="Normal"):
        p = self.doc.add_paragraph(style=style)
        self.body.remove(p._p)
        self.sect.addprevious(p._p)
        return p

    def para(self, text="", align=None, indent=True, keep=False, size=None, bold=False, italic=False, spacing=None):
        p = self._new_p()
        if text:
            self._runs(p, text, size=size, bold=bold, italic=italic)
        pf = p.paragraph_format
        if align == "center":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "left":
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        if not indent:
            pf.first_line_indent = Cm(0)
        if keep:
            pf.keep_with_next = True
        if spacing is not None:
            pf.line_spacing = spacing
        return p

    def _runs(self, p, text, size=None, bold=False, italic=False):
        # **жирний** фрагмент у тексті
        parts = text.split("**")
        for i, part in enumerate(parts):
            if not part:
                continue
            r = p.add_run(part)
            r.bold = bold or (i % 2 == 1)
            r.italic = italic
            if size:
                r.font.size = Pt(size)

    def blank(self):
        # два порожні рядки поспіль кафедра вважає помилкою: повертаємо вже наявний
        prev = self.sect.getprevious()
        if prev is not None and prev.tag == qn("w:p") and not "".join(prev.itertext()).strip() \
                and not prev.xpath(".//w:drawing") and not prev.xpath(".//w:br"):
            from docx.text.paragraph import Paragraph
            return Paragraph(prev, self.doc._body)
        return self.para("")

    def page_break(self):
        p = self._new_p()
        p.add_run().add_break(WD_BREAK.PAGE)

    # ---- заголовки ----
    def h1(self, text, numbered=True):
        if numbered:
            self.chapter += 1
            self.fig = 0
            self.tab = 0
            text = f"{self.chapter} {text}"
        p = self._new_p("Heading 1")
        p.add_run(text)
        p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True
        self.blank().paragraph_format.keep_with_next = True
        return p

    def h2(self, num, text):
        self.blank().paragraph_format.keep_with_next = True
        p = self._new_p("Heading 2")
        p.add_run(f"{num} {text}")
        p.paragraph_format.keep_with_next = True
        self.blank().paragraph_format.keep_with_next = True

    def h3(self, num, text):
        self.blank().paragraph_format.keep_with_next = True
        p = self._new_p("Heading 3")
        p.add_run(f"{num} {text}")
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.keep_with_next = True
        self.blank().paragraph_format.keep_with_next = True

    # ---- списки ----
    def bullets(self, items):
        for i, it in enumerate(items):
            end = "." if i == len(items) - 1 else ";"
            self.para(f"– {it}{end}")

    def numbered(self, items):
        for i, it in enumerate(items, 1):
            end = "." if i == len(items) else ";"
            self.para(f"{i}) {it}{end}")

    # ---- рисунки й таблиці ----
    def figure(self, key, file, caption, width_cm=None, crop=None):
        """width_cm=None: схема draw.io; ширина від розміру PNG, щоб шрифт на всіх схемах був ~9 pt."""
        if width_cm is None:
            from PIL import Image
            px = Image.open(f"{self.img_dir}/{file}").size[0] / 2  # експорт у масштабі 2
            width_cm = min(16.5, px * 16.5 / 824)
        self.fig += 1
        num = f"{self.chapter}.{self.fig}"
        self.refs[key] = num
        self.blank().paragraph_format.keep_with_next = True
        p = self.para(indent=False, align="center", keep=True, spacing=1.0)
        path = f"{self.img_dir}/{file}"
        if crop:
            from PIL import Image
            im = Image.open(path)
            w, h = im.size
            im = im.crop((0, 0, w, int(h * crop)))
            path = path.replace(".png", "_crop.png")
            im.save(path)
        p.add_run().add_picture(path, width=Cm(width_cm))
        c = self.para(f"Рисунок {num} – {caption}", align="center", indent=False)
        c.paragraph_format.keep_with_next = False
        self.blank()
        return num

    def ref(self, key):
        return self.refs[key]

    def table(self, key, caption, header, rows, widths, size=12):
        self.tab += 1
        num = f"{self.chapter}.{self.tab}"
        self.refs[key] = num
        self.blank().paragraph_format.keep_with_next = True
        cap = self.para(f"Таблиця {num} – {caption}", align="left", indent=False, keep=True)
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        self.body.remove(t._tbl)
        self.sect.addprevious(t._tbl)
        t.style = self.doc.styles["Table Grid"] if "Table Grid" in [s.name for s in self.doc.styles] else None
        self._borders(t)
        for r_i, row in enumerate([header] + rows):
            for c_i, val in enumerate(row):
                cell = t.cell(r_i, c_i)
                cell.width = Cm(widths[c_i])
                p = cell.paragraphs[0]
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r_i == 0 or len(str(val)) < 6 else WD_ALIGN_PARAGRAPH.LEFT
                r = p.add_run(str(val))
                r.font.size = Pt(size)
                if r_i == 0:
                    r.bold = False
            if r_i == 0:
                trPr = t.rows[0]._tr.get_or_add_trPr()
                h = OxmlElement("w:tblHeader")
                h.set(qn("w:val"), "true")
                trPr.append(h)
        self.blank()
        return num

    @staticmethod
    def _borders(t):
        tblPr = t._tbl.tblPr
        b = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            e = OxmlElement(f"w:{side}")
            e.set(qn("w:val"), "single")
            e.set(qn("w:sz"), "4")
            e.set(qn("w:color"), "000000")
            b.append(e)
        tblPr.append(b)

    def code(self, text, size=10):
        for line in text.rstrip("\n").split("\n"):
            p = self.para(indent=False, align="left", spacing=1.0)
            r = p.add_run(line.replace("\t", "    ") if line else " ")
            r.font.name = "Courier New"
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Courier New")
            r.font.size = Pt(size)
