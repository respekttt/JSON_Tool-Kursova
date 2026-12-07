"""Допоміжні функції для збирання записки на основі шаблону кафедри (python-docx)."""
import copy
import re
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
        self.splits = {}      # key таблиці -> номери рядків даних, з яких починаються продовження
        self.table_log = []   # (key, перший рядок) для кожної таблиці Word у порядку появи
        self.shifts = {}      # key рисунка -> на скільки абзаців тексту відкласти його розміщення
        self.pending = []     # відкладені рисунки: [залишок абзаців, аргументи]
        self.order = []       # ("fig"|"tab", key) у порядку появи в документі

    # ---- базове ----
    def _new_p(self, style="Normal"):
        p = self.doc.add_paragraph(style=style)
        self.body.remove(p._p)
        self.sect.addprevious(p._p)
        return p

    def para(self, text="", align=None, indent=True, keep=False, size=None, bold=False, italic=False, spacing=None,
             _count=True):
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
        if _count and text:
            self.tick()
        return p

    CITE = re.compile(r"(?<![\w\]\)$])\[(\d+(?:\s*[,–-]\s*\d+)*)\]")

    def _runs(self, p, text, size=None, bold=False, italic=False):
        # **жирний** фрагмент у тексті; [n] стає посиланням на джерело n у переліку
        parts = text.split("**")
        for i, part in enumerate(parts):
            if not part:
                continue
            b = bold or (i % 2 == 1)
            pos = 0
            for m in self.CITE.finditer(part):
                self._run(p, part[pos:m.start() + 1], size, b, italic)
                for piece in re.split(r"(\d+)", m[1]):
                    if piece.isdigit() and int(piece) > 0:
                        self._link(p, piece, f"src_{piece}", size, b, italic)
                    elif piece:
                        self._run(p, piece, size, b, italic)
                pos = m.end() - 1
            self._run(p, part[pos:], size, b, italic)

    @staticmethod
    def _run(p, text, size, bold, italic):
        if not text:
            return None
        r = p.add_run(text)
        r.bold = bold
        r.italic = italic
        if size:
            r.font.size = Pt(size)
        return r

    def _link(self, p, text, anchor, size, bold, italic):
        """Внутрішнє посилання на закладку; виглядає як звичайний текст, як того вимагає ДСТУ."""
        r = self._run(p, text, size, bold, italic)
        h = OxmlElement("w:hyperlink")
        h.set(qn("w:anchor"), anchor)
        h.set(qn("w:history"), "1")
        r._r.addprevious(h)
        h.append(r._r)

    def ext_link(self, p, text, url):
        """Зовнішнє посилання (URL), оформлене як звичайний текст."""
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        rid = p.part.relate_to(url, RT.HYPERLINK, is_external=True)
        r = self._run(p, text, None, False, False)
        h = OxmlElement("w:hyperlink")
        h.set(qn("r:id"), rid)
        h.set(qn("w:history"), "1")
        r._r.addprevious(h)
        h.append(r._r)

    def bookmark(self, p, name):
        self.bm_id = getattr(self, "bm_id", 1000) + 1
        start = OxmlElement("w:bookmarkStart")
        start.set(qn("w:id"), str(self.bm_id))
        start.set(qn("w:name"), name)
        end = OxmlElement("w:bookmarkEnd")
        end.set(qn("w:id"), str(self.bm_id))
        first = p._p.find(qn("w:r"))
        first.addprevious(start)
        p._p.append(end)

    def blank(self):
        # два порожні рядки поспіль кафедра вважає помилкою: повертаємо вже наявний
        prev = self.sect.getprevious()
        if prev is not None and prev.tag == qn("w:p") and not "".join(prev.itertext()).strip() \
                and not prev.xpath(".//w:drawing") and not prev.xpath(".//w:br"):
            from docx.text.paragraph import Paragraph
            return Paragraph(prev, self.doc._body)
        return self.para("", _count=False)

    def page_break(self):
        p = self._new_p()
        p.add_run().add_break(WD_BREAK.PAGE)

    # ---- заголовки ----
    def h1(self, text, numbered=True):
        self.flush()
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
        self.flush()
        self.blank().paragraph_format.keep_with_next = True
        p = self._new_p("Heading 2")
        p.add_run(f"{num} {text}")
        p.paragraph_format.keep_with_next = True
        self.blank().paragraph_format.keep_with_next = True

    def h3(self, num, text):
        self.flush()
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
        # СОУ ІСТ 01-22, п. 5.6: перший рівень переліку позначають малими літерами з дужкою
        letters = "абвгдежиклмнпрстуфхцшщюя"
        for i, it in enumerate(items):
            end = "." if i == len(items) - 1 else ";"
            self.para(f"{letters[i]}) {it}{end}")

    # ---- рисунки й таблиці ----
    def figure(self, key, file, caption, width_cm=None, crop=None):
        """Рисунок можна відкласти на кілька абзаців (self.shifts), щоб текст заповнив сторінку,
        на якій рисунок уже не вміщується. Через заголовок рисунок не переходить."""
        self.flush()
        n = self.shifts.get(key, 0)
        if n:
            self.pending.append([n, (key, file, caption, width_cm, crop)])
            return None
        return self._place(key, file, caption, width_cm, crop)

    def tick(self):
        for item in list(self.pending):
            item[0] -= 1
            if item[0] <= 0:
                self.pending.remove(item)
                self._place(*item[1])

    def flush(self):
        while self.pending:
            self._place(*self.pending.pop(0)[1])

    def _place(self, key, file, caption, width_cm=None, crop=None):
        """width_cm=None: схема draw.io; ширина від розміру PNG, щоб шрифт на всіх схемах був ~9 pt."""
        self.order.append(("fig", key))
        if width_cm is None:
            from PIL import Image
            px = Image.open(f"{self.img_dir}/{file}").size[0] / 2  # експорт у масштабі 2
            width_cm = min(16.5, px * 16.5 / 824)
        self.fig += 1
        num = f"{self.chapter}.{self.fig}"
        self.refs[key] = num
        self.blank().paragraph_format.keep_with_next = True
        p = self.para(indent=False, align="center", keep=True, spacing=1.0, _count=False)
        path = f"{self.img_dir}/{file}"
        if crop:
            from PIL import Image
            im = Image.open(path)
            w, h = im.size
            im = im.crop((0, 0, w, int(h * crop)))
            path = path.replace(".png", "_crop.png")
            im.save(path)
        p.add_run().add_picture(path, width=Cm(width_cm))
        c = self.para(f"Рисунок {num} – {caption}", align="center", indent=False, _count=False)
        c.paragraph_format.keep_with_next = False
        self.blank()
        return num

    def ref(self, key):
        return self.refs[key]

    def table(self, key, caption, header, rows, widths, size=12):
        """Таблиця з підписом. Якщо в self.splits є розриви для key, таблиця ділиться на частини,
        і кожна наступна частина починається з нової сторінки з написом «Продовження таблиці»."""
        self.tab += 1
        num = f"{self.chapter}.{self.tab}"
        self.refs[key] = num
        self.blank().paragraph_format.keep_with_next = True
        self.flush()
        self.order.append(("tab", key))
        self.para(f"Таблиця {num} – {caption}", align="left", keep=True, _count=False)
        cuts = [0] + sorted(self.splits.get(key, [])) + [len(rows)]
        for i in range(len(cuts) - 1):
            if i > 0:
                cont = self.para(f"Продовження таблиці {num}", align="left", keep=True, _count=False)
                cont.paragraph_format.page_break_before = True
            self._grid(header, rows[cuts[i]:cuts[i + 1]], widths, size)
            self.table_log.append((key, cuts[i]))
        self.blank()
        return num

    def _grid(self, header, rows, widths, size):
        t = self.doc.add_table(rows=1 + len(rows), cols=len(header))
        self.body.remove(t._tbl)
        self.sect.addprevious(t._tbl)
        self._borders(t)
        for r_i, row in enumerate([header] + rows):
            for c_i, val in enumerate(row):
                cell = t.cell(r_i, c_i)
                cell.width = Cm(widths[c_i])
                p = cell.paragraphs[0]
                p.paragraph_format.first_line_indent = Cm(0)
                p.paragraph_format.line_spacing = 1.0
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER if r_i == 0 or len(str(val)) < 6 else WD_ALIGN_PARAGRAPH.LEFT
                self._runs(p, str(val), size=size)
            trPr = t.rows[r_i]._tr.get_or_add_trPr()
            cs = OxmlElement("w:cantSplit")  # рядок не розривається між сторінками
            cs.set(qn("w:val"), "true")
            trPr.append(cs)
            if r_i == 0:
                h = OxmlElement("w:tblHeader")
                h.set(qn("w:val"), "true")
                trPr.append(h)
        return t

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
            p = self.para(indent=False, align="left", spacing=1.0, _count=False)
            r = p.add_run(line.replace("\t", "    ") if line else " ")
            r.font.name = "Courier New"
            r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), "Courier New")
            r.font.size = Pt(size)
