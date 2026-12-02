"""Усі діаграми записки у форматі draw.io.

Запуск з кореня репозиторію:  python docs/diagrams/diagrams.py [назва ...]
Пише docs/diagrams/drawio/*.drawio (їх можна правити в draw.io) і docs/img/*.png.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from drawio_kit import Diagram, FS  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "docs", "diagrams", "drawio")
IMG = os.path.join(ROOT, "docs", "img")

ELLIPSE = "ellipse;whiteSpace=wrap;html=1;"
ACTOR = "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;outlineConnect=0;"
FOLDER = ("shape=folder;fontStyle=1;tabWidth={tw};tabHeight=26;tabPosition=left;html=1;verticalAlign=top;"
          "align=left;spacingLeft=8;spacingTop=2;")
NODE = "shape=cube;whiteSpace=wrap;html=1;boundedLbl=1;size=12;verticalAlign=top;fontStyle=1;spacingTop=4;"
COMP = "shape=component;align=center;verticalAlign=middle;jettyWidth=10;jettyHeight=6;whiteSpace=wrap;"


def dashed_last(d):
    d.cells[-1] = d.cells[-1].replace("endArrow=none;", "endArrow=none;dashed=1;", 1)


def use_cases():
    d = Diagram("use_cases")
    d.box(170, 10, 620, 770, "<b>JSON Tool</b>", "verticalAlign=top;spacingTop=6;")
    actor = d.box(40, 360, 40, 80, "Користувач", ACTOR)
    names = ["Відкрити або<br>створити схему", "Редагувати<br>текст схеми", "Редагувати метадані<br>властивостей",
             "Скасувати або<br>повторити зміну", "Відновити збережену<br>версію",
             "Перевірити JSON-<br>документ за схемою", "Переглянути<br>пласке подання",
             "Експортувати таблицю<br>властивостей", "Зберегти схему<br>у файл",
             "Відновити сесію<br>після збою"]
    ucs = []
    for i, n in enumerate(names):
        b = d.box(210, 50 + i * 72, 240, 60, n, ELLIPSE)
        ucs.append(b)
        d.edge(actor, b, "line", orth=False, exit=(1, 0.35), entry=(0, 0.5))
    auto = d.box(540, 60, 220, 60, "Автоматично<br>зберегти сесію", ELLIPSE)
    check = d.box(540, 250, 220, 60, "Перевірити<br>коректність схеми", ELLIPSE)
    for i in (1, 2):
        d.edge(ucs[i], auto, "dep", orth=False, exit=(1, 0.5), entry=(0, 0.5))
        d.edge(ucs[i], check, "dep", orth=False, exit=(1, 0.5), entry=(0, 0.5))
    d.text(455, 92, 80, 22, "«include»", FS)
    d.text(455, 290, 80, 22, "«include»", FS)
    d.edge(ucs[5], check, "dep", exit=(1, 0.5), entry=(0.5, 1))
    d.text(660, 420, 90, 22, "«include»", FS)
    return d


def conceptual():
    d = Diagram("conceptual")
    ch = d.cls(10, 10, "Зміна", ["час", "опис"], show_methods=False, w=160)
    se = d.cls(310, 10, "Сесія роботи", ["час збереження"], show_methods=False, w=190)
    sn = d.cls(620, 10, "Знімок версії", ["час", "текст схеми"], show_methods=False, w=170)
    rep = d.cls(10, 230, "Звіт експорту", ["формат", "вміст"], show_methods=False, w=170)
    sc = d.cls(310, 230, "JSON-схема", ["текст", "файл", "ознака змін"], show_methods=False, w=190)
    doc = d.cls(620, 230, "JSON-документ", ["текст"], show_methods=False, w=170)
    pr = d.cls(150, 470, "Властивість", ["шлях", "тип", "формат", "опис", "приклад", "обов'язковість"],
               show_methods=False, w=190)
    er = d.cls(470, 470, "Помилка перевірки", ["рівень", "шлях (JSON Pointer)", "повідомлення", "рядок"],
               show_methods=False, w=230)
    y1 = 40
    d.edge(ch, se, "line", out=(ch.right, y1), into=(se.x, y1), label="історія", ly=14,
           labels=[("0..*", -0.7, 0, -12), ("1", 0.8, 0, -12)])
    d.edge(se, sn, "line", out=(se.right, y1), into=(sn.x, y1), label="знімки", ly=14,
           labels=[("1", -0.8, 0, -12), ("0..30", 0.65, 0, -12)])
    d.edge(se, sc, "comp_line", out=(370, se.bottom), into=(370, sc.y), label="містить", lx=36,
           labels=[("1", 0.8, -12, 0)])
    d.edge(se, doc, "aggr_line", out=(460, se.bottom), into=(705, doc.y), points=[(460, 160), (705, 160)],
           label="містить", ly=-12, labels=[("0..1", 0.9, 22, 0)])
    y2 = 270
    d.edge(doc, sc, "assoc", out=(doc.x, y2), into=(sc.right, y2), label="перевіряється<br>за", ly=24,
           labels=[("0..*", -0.65, 0, -12), ("1", 0.8, 0, -12)])
    d.edge(sc, rep, "assoc", out=(sc.x, y2), into=(rep.right, y2), label="експорт у", ly=14,
           labels=[("1", -0.8, 0, -12), ("0..*", 0.65, 0, -12)])
    d.edge(sc, pr, "comp_line", out=(350, sc.bottom), into=(245, pr.y), points=[(350, 420), (245, 420)],
           label="складається з", ly=-12, labels=[("0..*", 0.85, 22, 0)])
    d.edge(pr, pr, "line", out=(pr.x, pr.y + 50), into=(pr.x, pr.y + 110), points=[(115, pr.y + 50), (115, pr.y + 110)],
           label="вкладені", lx=-42, labels=[("0..*", 0.9, -10, 14)])
    d.edge(sc, er, "line", out=(460, sc.bottom), into=(540, er.y), points=[(460, 420), (540, 420)],
           label="результат перевірки", ly=-12, labels=[("0..*", 0.85, 22, 0)])
    d.edge(doc, er, "line", out=(705, doc.bottom), into=(660, er.y), points=[(705, 440), (660, 440)],
           labels=[("0..*", 0.85, 22, 0)])
    return d


def deployment():
    d = Diagram("deployment")
    d.box(10, 10, 780, 420, "ПК користувача: Windows 10/11 x64", NODE)
    d.box(40, 70, 330, 340, "Каталог JSONTool", NODE)
    d.box(430, 70, 330, 340, "Файлова система", NODE)
    art = "align=center;"
    a1 = d.box(65, 120, 270, 60, "«artifact»<br>JSONTool.exe", art)
    d.box(65, 200, 270, 60, "«artifact»<br>app\\JSONTool.jar", art)
    d.box(65, 280, 270, 100, "«artifact»<br>runtime\\<br>JRE 21: java.desktop<br>і залежні модулі", art)
    f1 = d.box(455, 120, 270, 60, "«artifact»<br>*.schema.json, *.json", art)
    d.box(455, 200, 270, 80, "«artifact»<br>%USERPROFILE%\\.jsontool\\<br>autosave.json, history\\", art)
    d.box(455, 300, 270, 80, "«artifact»<br>*.md, *.csv<br>(експорт)", art)
    d.edge(a1, f1, "line", out=(a1.right, 150), into=(f1.x, 150), label="java.nio.file", ly=-14)
    return d


def storage():
    d = Diagram("storage")
    d.box(10, 10, 370, 220, "%USERPROFILE%\\.jsontool", FOLDER.format(tw=260))
    auto = d.box(30, 60, 200, 40, "autosave.json", "align=left;spacingLeft=8;")
    d.box(30, 120, 330, 90, "history\\", FOLDER.format(tw=90) + "fontStyle=0;")
    snap = d.box(50, 160, 290, 36, "yyyyMMdd-HHmmss-SSS.json", "align=left;spacingLeft=8;")
    fmt = d.cls(470, 10, "Файл сесії (JSON)", ["version: number = 1", "savedAt: string (ISO-8601, UTC)",
                                              "schemaFile: string | null", "schemaText: string",
                                              "instanceText: string"], show_methods=False, w=320)
    d.edge(auto, fmt, "dep", out=(auto.right, 80), into=(fmt.x, 80), label="«формат»", ly=-12)
    d.edge(snap, fmt, "dep", out=(snap.right, 178), into=(fmt.x, 140), points=[(420, 178), (420, 140)])
    d.box(10, 270, 370, 130, "Каталоги користувача<br><span style=\"font-weight:normal\">"
                             "<br>*.schema.json<br>*.json (документи)<br>*.md, *.csv (експорт)</span>",
          FOLDER.format(tw=230))
    d.note(430, 270, 360, 130, "Запис: файл.tmp, потім ATOMIC_MOVE.<br>autosave.json: через 1,5 с після "
                               "останньої зміни.<br>history\\: не частіше 1 разу на хвилину, лишаються "
                               "30 найновіших.")
    return d


def architecture():
    d = Diagram("architecture")

    def pk(x, y, w, h, t, tw):
        return d.box(x, y, w, h, t, FOLDER.format(tw=tw))

    ui = pk(45, 10, 735, 130, "ui (подання)", 150)
    for i, n in enumerate(["MainWindow", "JsonEditor", "PropertyTableModel,<br>IssueList", "ui.highlight"]):
        d.box(58 + i * 180, 50, 168, 75, n, COMP)
    ed = pk(45, 200, 350, 130, "editing (зміни)", 150)
    d.box(58, 240, 160, 75, "CommandHistory", COMP)
    d.box(228, 240, 155, 75, "Command<br>та нащадки", COMP)
    ex = pk(430, 200, 350, 130, "export (вивантаження)", 210)
    d.box(443, 240, 160, 75, "SchemaExporter", COMP)
    d.box(613, 240, 155, 75, "Markdown-,<br>CsvExporter", COMP)
    sc = pk(45, 390, 350, 130, "schema (предметна логіка)", 240)
    d.box(58, 430, 160, 75, "SchemaDocument", COMP)
    d.box(228, 430, 155, 75, "SchemaChecker,<br>InstanceValidator", COMP)
    st = pk(430, 390, 350, 130, "storage (збереження)", 200)
    d.box(443, 430, 160, 75, "AutoSaveService", COMP)
    d.box(613, 430, 155, 75, "SessionStore,<br>Session", COMP)
    js = pk(45, 580, 735, 80, "json (розбір і друк JSON)", 230)
    d.text(45, 615, 735, 30, "Json, JsonFlattener, JsonParseException, JsonNull")
    d.edge(ui, ed, "dep", out=(220, ui.bottom), into=(220, ed.y))
    d.edge(ui, ex, "dep", out=(605, ui.bottom), into=(605, ex.y))
    d.edge(ui, st, "dep", out=(ui.right, 75), into=(st.right, 455), points=[(795, 75), (795, 455)])
    d.edge(ui, sc, "dep", out=(ui.x, 95), into=(sc.x, 455), points=[(28, 95), (28, 455)])
    d.edge(ui, js, "dep", out=(ui.x, 60), into=(js.x, 625), points=[(12, 60), (12, 625)])
    d.edge(ed, sc, "dep", out=(220, ed.bottom), into=(220, sc.y))
    d.edge(ex, sc, "dep", out=(460, ex.bottom), into=(sc.right, 420), points=[(460, 360), (412, 360), (412, 420)])
    d.edge(sc, js, "dep", out=(220, sc.bottom), into=(220, js.y))
    d.edge(st, js, "dep", out=(605, st.bottom), into=(605, js.y))
    return d


def classes_model():
    d = Diagram("classes_model")
    doc = d.cls(10, 10, "SchemaDocument",
                ["- text: String", "- root: Object", "- issues: List<ValidationIssue>",
                 "- properties: List<SchemaProperty>", "- file: Path", "- dirty: boolean"],
                ["+ load(text, file)", "+ setText(text, origin)", "+ setField(pointer, field,",
                 "      value, origin)", "+ getField(pointer, field): String", "+ markSaved(file)",
                 "+ addListener(l: Listener)"], w=340)
    lst = d.cls(440, 10, "SchemaDocument.Listener", [], ["+ schemaChanged(doc, origin)"], "interface", w=330)
    org = d.cls(440, lst.bottom + 30, "SchemaDocument.Origin", ["TEXT_EDITOR, PROPERTY_TABLE,",
                                                                "FILE, HISTORY, RESTORE"],
                stereo="enumeration", show_methods=False, w=330)
    iss = d.cls(440, org.bottom + 30, "ValidationIssue", ["+ severity: Severity", "  {ERROR, WARNING}",
                                                          "+ path: String", "+ message: String", "+ line: int"],
                ["+ error(path, msg)", "+ warning(path, msg)"], "record", w=330)
    prop = d.cls(10, doc.bottom + 60, "SchemaProperty",
                 ["+ pointer: List<String>", "+ path: String", "+ type, format: String",
                  "+ description, example: String", "+ required: boolean"], ["+ get(f: Field): String"],
                 "record", w=340)
    fld = d.cls(10, prop.bottom + 60, "SchemaProperty.Field", ["TYPE, FORMAT, REQUIRED,", "DESCRIPTION, EXAMPLE"],
                stereo="enumeration", show_methods=False, w=340)
    chk = d.cls(440, iss.bottom + 60, "SchemaChecker", [], ["+ check(schema):", "      List<ValidationIssue>"],
                w=330)
    val = d.cls(440, chk.bottom + 40, "InstanceValidator", ["- rootSchema: Object"],
                ["+ validate(schema, instance):", "      List<ValidationIssue>"], w=330)
    y = lst.y + 60
    d.edge(doc, lst, "aggr", out=(doc.right, y), into=(lst.x, y), label="listeners", ly=-12,
           labels=[("0..*", 0.75, 0, 12)])
    y = org.y + 40
    d.edge(doc, org, "dep", out=(doc.right, y), into=(org.x, y), label="«use»", ly=-12)
    y = iss.y + 40
    d.edge(doc, iss, "comp", out=(doc.right, y), into=(iss.x, y), label="issues", ly=-12,
           labels=[("0..*", 0.75, 0, 12)])
    d.edge(doc, prop, "comp", out=(110, doc.bottom), into=(110, prop.y), label="properties", lx=48,
           labels=[("0..*", 0.75, -24, 0)])
    d.edge(doc, chk, "dep", out=(doc.right, doc.bottom - 20), into=(chk.x, chk.y + 30),
           points=[(392, doc.bottom - 20), (392, chk.y + 30)])
    d.text(394, chk.y + 6, 45, 20, "«use»", FS, "align=left;")
    d.edge(chk, iss, "dep", out=(605, chk.y), into=(605, iss.bottom), label="«create»", lx=42)
    d.edge(val, iss, "dep", out=(val.right, val.y + 40), into=(iss.right, iss.y + 100),
           points=[(790, val.y + 40), (790, iss.y + 100)])
    d.text(670, chk.bottom + 9, 112, 22, "«create»", FS, "align=right;")
    d.edge(prop, fld, "dep", out=(180, prop.bottom), into=(180, fld.y), label="«use»", lx=30)
    return d


def classes_editing():
    d = Diagram("classes_editing")
    cmd = d.cls(10, 10, "Command", [], ["+ execute()", "+ undo()", "+ description(): String"], "interface", w=260)
    his = d.cls(390, 10, "CommandHistory", ["- undo, redo: Deque<Command>", "- journal: List<Entry>",
                                            "  Entry(time, description)", "- limit: int"],
                ["+ execute(c: Command)", "+ undo()", "+ redo()", "+ canUndo(), canRedo(): boolean",
                 "+ journal(): List<Entry>", "+ addListener(l: Runnable)"], w=390)
    bus = his.bottom + 25
    y2 = bus + 35
    ep = d.cls(10, y2, "EditPropertyCommand", ["- pointer: List<String>", "- field: Field",
                                                "- oldValue, newValue: String"], [], w=290)
    te = d.cls(320, y2, "TextEditCommand", ["- before, after: String", "- origin: Origin"],
               ["+ typed(doc, before, after)"], w=240)
    doc = d.cls(625, y2, "SchemaDocument", [], ["+ setField(...)", "+ setText(...)"], w=155)
    y = 60
    d.edge(his, cmd, "aggr", out=(his.x, y), into=(cmd.right, y), labels=[("0..*", 0.75, 0, -12)])
    d.edge(ep, cmd, "realize", out=(155, ep.y), into=(140, cmd.bottom), points=[(155, bus), (140, bus)])
    d.edge(te, cmd, "realize", out=(440, te.y), into=(140, cmd.bottom), points=[(440, bus), (140, bus)])
    y = te.y + 45
    d.edge(te, doc, "assoc", out=(te.right, y), into=(doc.x, y), label="doc", ly=-12)
    low = max(ep.bottom, te.bottom, doc.bottom) + 25
    d.edge(ep, doc, "assoc", out=(155, ep.bottom), into=(702, doc.bottom), points=[(155, low), (702, low)],
           label="doc", ly=-12)
    top = low + 45
    se = d.cls(10, top, "SchemaExporter", [], ["+ name(): String", "+ fileExtension(): String",
                                              "+ export(title, props): String"], "interface", w=310)
    ta = d.cls(390, top, "TableExporter", ["# COLUMNS: List<String>"],
               ["+ export(title, props) {final}", "# title(sb, title)", "# headerRow(sb, columns)",
                "# row(sb, cells)", "# footer(sb, count)"], w=390, abstract=True)
    md = d.cls(390, ta.bottom + 60, "MarkdownExporter", [], [], w=185)
    cs = d.cls(595, ta.bottom + 60, "CsvExporter", [], [], w=185)
    y = top + 60
    d.edge(ta, se, "realize", out=(ta.x, y), into=(se.right, y))
    bus = ta.bottom + 30
    d.edge(md, ta, "inherit", out=(482, md.y), into=(585, ta.bottom), points=[(482, bus), (585, bus)])
    d.edge(cs, ta, "inherit", out=(687, cs.y), into=(585, ta.bottom), points=[(687, bus), (585, bus)])
    return d


def classes_storage():
    d = Diagram("classes_storage")
    se = d.cls(10, 10, "Session", ["+ savedAt: Instant", "+ schemaFile: String", "+ schemaText: String",
                                  "+ instanceText: String"], ["+ toJson(): String", "+ fromJson(text): Session"],
               "record", w=300)
    st = d.cls(410, 10, "SessionStore", ["- home: Path", "- maxSnapshots: int"],
               ["+ saveAutosave(s), loadAutosave()", "+ clearAutosave()", "+ saveSnapshot(s), snapshots()",
                "+ writeAtomically(path, text)"], w=370)
    au = d.cls(410, st.bottom + 60, "AutoSaveService", ["- delayMs: long", "- snapshotInterval: Duration"],
               ["+ changed()", "+ flush()", "+ shutdown()"], w=370)
    y = 70
    d.edge(st, se, "dep", out=(st.x, y), into=(se.right, y), label="«use»", ly=-12)
    d.edge(au, st, "assoc", out=(595, au.y), into=(595, st.bottom), label="store", lx=30)
    y = au.y + 60
    d.edge(au, se, "dep", out=(au.x, y), into=(160, se.bottom), points=[(160, y)], label="Supplier&lt;Session&gt;",
           ly=-12)
    # пакет json
    top = au.bottom + 60
    js = d.cls(10, top, "Json", [], ["+ parse(text): Object", "+ pretty(value): String", "+ quote(s): String",
                                     "+ compact(value): String"], w=300)
    ex = d.cls(410, top, "JsonParseException", ["- line, column, offset: int"],
               ["+ line(), column(), offset(): int"], w=370)
    nu = d.cls(410, ex.bottom + 40, "JsonNull", ["NULL"], stereo="enumeration", show_methods=False, w=170)
    fl = d.cls(10, js.bottom + 50, "JsonFlattener", [], ["+ flatten(root): Map<String, Object>"], w=300)
    y = top + 50
    d.edge(js, ex, "dep", out=(js.right, y), into=(ex.x, y), label="«throws»", ly=-12)
    y = nu.y + 40
    d.edge(js, nu, "dep", out=(js.right, js.bottom - 20), into=(nu.x, y), points=[(360, js.bottom - 20), (360, y)],
           label="«use»", lx=26)
    d.edge(fl, js, "dep", out=(160, fl.y), into=(160, js.bottom), label="«use»", lx=30)
    d.edge(se, js, "dep", out=(60, se.bottom), into=(60, js.y), label="«use»", lx=-30)
    return d


def classes_ui():
    d = Diagram("classes_ui")
    mw = d.cls(10, 10, "MainWindow",
               ["- doc: SchemaDocument", "- history: CommandHistory", "- store: SessionStore",
                "- autoSave: AutoSaveService", "- schemaEditor: JsonEditor", "- instanceEditor: JsonEditor"],
               ["+ schemaChanged(doc, origin)", "+ offerRestore(s: Session)", "+ refreshAll()",
                "- validateInstance()", "- refreshFlat()", "- save(as: boolean): boolean",
                "- export(e: SchemaExporter)", "- restoreSnapshot()"], "JFrame", w=340)
    app = d.cls(480, 10, "App", ["~ TEMPLATE_SCHEMA: String"], ["+ main(args)"], w=280)
    ed = d.cls(480, app.bottom + 50, "JsonEditor", ["- idle: Timer"],
               ["+ onEdit(listener)", "+ setTextSilently(text)", "+ flushPendingEdit()", "+ highlight()",
                "+ goToLine(n)"], "JTextPane", w=280)
    pt = d.cls(10, mw.bottom + 60, "PropertyTableModel", ["- rows: List<SchemaProperty>"],
               ["+ setValueAt(v, row, col)", "+ schemaChanged(doc, origin)"], "AbstractTableModel", w=340)
    lx = d.cls(480, ed.bottom + 60, "JsonLexer", [], ["+ tokenize(text): List<Token>"], w=280)
    ts = d.cls(480, lx.bottom + 40, "TokenStyles", [], ["+ get(type): AttributeSet"], w=280)
    il = d.cls(480, max(ts.bottom + 40, pt.y), "IssueList", [], ["+ show(issues, okText)"], "JList", w=280)
    n = d.note(10, pt.bottom + 40, 340, 110, "MainWindow також викликає InstanceValidator.validate, "
                                             "JsonFlattener.flatten і SchemaExporter.export (рис. 2.3–2.5)")
    y = 40
    d.edge(app, mw, "dep", out=(app.x, y), into=(mw.right, y), label="«create»", ly=-12)
    y = ed.y + 40
    d.edge(mw, ed, "comp", out=(mw.right, y), into=(ed.x, y), labels=[("2", 0.75, 0, -12)])
    d.edge(mw, pt, "comp", out=(180, mw.bottom), into=(180, pt.y))
    d.edge(mw, il, "comp", out=(mw.right, mw.bottom - 30), into=(il.x, il.y + 40),
           points=[(415, mw.bottom - 30), (415, il.y + 40)], labels=[("2", 0.85, 0, -12)])
    d.edge(ed, lx, "dep", out=(620, ed.bottom), into=(620, lx.y), label="«use»", lx=30)
    d.edge(ed, ts, "dep", out=(ed.right, ed.y + 100), into=(ts.right, ts.y + 40),
           points=[(785, ed.y + 100), (785, ts.y + 40)])
    d.text(665, lx.bottom + 9, 112, 22, "«use»", FS, "align=right;")
    d.edge(n, mw, "line", out=(n.x, n.y + 30), into=(mw.x, mw.bottom - 20),
           points=[(-5, n.y + 30), (-5, mw.bottom - 20)])
    dashed_last(d)
    return d


def sequence():
    d = Diagram("sequence_edit")
    xs = [55, 190, 335, 480, 625, 750]
    names = ["Користувач", "PropertyTable-<br>Model", "Command-<br>History", "EditProperty-<br>Command",
             "Schema-<br>Document", "Слухачі"]
    for x, n in zip(xs, names):
        w = 120 if x not in (55, 750) else 100
        d.box(x - w / 2, 10, w, 50, n)
        d.line((x, 60), (x, 540), "line")
        dashed_last(d)
    act = "fillColor=#ffffff;"
    d.box(xs[1] - 6, 100, 12, 260, "", act)
    d.box(xs[2] - 6, 125, 12, 215, "", act)
    d.box(xs[3] - 6, 150, 12, 170, "", act)
    d.box(xs[4] - 6, 175, 12, 120, "", act)
    d.line((xs[0], 100), (xs[1] - 6, 100), "msg", "змінює комірку")
    d.line((xs[1] + 6, 125), (xs[2] - 6, 125), "msg", "execute(cmd)")
    d.line((xs[2] + 6, 150), (xs[3] - 6, 150), "msg", "execute()")
    d.line((xs[3] + 6, 175), (xs[4] - 6, 175), "msg", "setField(...)")
    d.line((xs[4] + 6, 200), (xs[4] + 6, 228), "msg", None, points=[(xs[4] + 45, 200), (xs[4] + 45, 228)])
    d.text(xs[4] + 48, 198, 100, 34, "розбір,<br>перевірка", FS, "align=left;")
    d.line((xs[4] + 6, 270), (xs[5], 270), "msg")
    d.text(xs[4] + 8, 245, 130, 22, "schemaChanged()", FS, "align=left;")
    d.line((xs[4] - 6, 295), (xs[3] + 6, 295), "reply")
    d.line((xs[3] - 6, 320), (xs[2] + 6, 320), "reply")
    d.line((xs[2] - 6, 340), (xs[1] + 6, 340), "reply", "журнал оновлено")
    d.note(430, 380, 360, 64, "Слухачі: MainWindow (текст, помилки, вердикт), PropertyTableModel (рядки), "
                              "AutoSaveService.changed()")
    d.note(10, 470, 440, 64, "Через 1,5 с без змін AutoSaveService пише autosave.json у фоновому потоці. "
                             "Ctrl+Z викликає CommandHistory.undo().")
    return d


def pattern_command():
    d = Diagram("pattern_command")
    inv = d.cls(10, 10, "CommandHistory", ["- undo, redo: Deque"], ["+ execute(c)", "+ undo()", "+ redo()"],
                "Invoker", w=230)
    cmd = d.cls(310, 10, "Command", [], ["+ execute()", "+ undo()", "+ description()"], "Command", w=200)
    cl = d.cls(580, 10, "PropertyTableModel", [], ["+ setValueAt(...)"], "Client", w=210)
    y2 = max(inv.bottom, cmd.bottom) + 70
    te = d.cls(10, y2, "TextEditCommand", ["- before, after"], [], "ConcreteCommand", w=220)
    ep = d.cls(260, y2, "EditPropertyCommand", ["- field, oldValue,", "  newValue"], [], "ConcreteCommand", w=250)
    rc = d.cls(580, y2, "SchemaDocument", [], ["+ setField(...)", "+ setText(...)"], "Receiver", w=210)
    y = 60
    d.edge(inv, cmd, "aggr", out=(inv.right, y), into=(cmd.x, y), labels=[("0..*", 0.7, 0, -12)])
    d.edge(cl, cmd, "dep", out=(cl.x, y), into=(cmd.right, y), label="«create»", ly=-12)
    bus = cmd.bottom + 35
    d.edge(te, cmd, "realize", out=(120, te.y), into=(410, cmd.bottom), points=[(120, bus), (410, bus)])
    d.edge(ep, cmd, "realize", out=(385, ep.y), into=(410, cmd.bottom), points=[(385, bus), (410, bus)])
    y = ep.y + 50
    d.edge(ep, rc, "assoc", out=(ep.right, y), into=(rc.x, y), label="receiver", ly=-12)
    low = max(te.bottom, ep.bottom, rc.bottom) + 35
    d.edge(te, rc, "assoc", out=(120, te.bottom), into=(685, rc.bottom), points=[(120, low), (685, low)],
           label="receiver", ly=-12)
    return d


def pattern_observer():
    d = Diagram("pattern_observer")
    su = d.cls(10, 10, "SchemaDocument", ["- listeners: List<Listener>"],
               ["+ addListener(l)", "+ removeListener(l)", "- fire(origin)"], "Subject", w=300)
    ob = d.cls(450, 10, "Listener", [], ["+ schemaChanged(doc, origin)"], "Observer", w=340)
    y2 = su.bottom + 70
    o1 = d.cls(300, y2, "MainWindow", [], [], "ConcreteObserver", w=220)
    o2 = d.cls(550, y2, "PropertyTableModel", [], [], "ConcreteObserver", w=240)
    n = d.note(10, y2, 250, 90, "MainWindow передає зміну в AutoSaveService.changed(), крім відкриття файлу")
    y = 60
    d.edge(su, ob, "aggr", out=(su.right, y), into=(ob.x, y), labels=[("0..*", 0.8, 0, -12)])
    bus = ob.bottom + 35
    d.edge(o1, ob, "realize", out=(410, o1.y), into=(620, ob.bottom), points=[(410, bus), (620, bus)])
    d.edge(o2, ob, "realize", out=(670, o2.y), into=(620, ob.bottom), points=[(670, bus), (620, bus)])
    d.edge(n, o1, "line", out=(n.right, o1.y + 30), into=(o1.x, o1.y + 30))
    dashed_last(d)
    return d


def pattern_export():
    d = Diagram("pattern_export")
    cx = d.cls(10, 10, "MainWindow", ["- EXPORTERS: List<SchemaExporter>"], ["- export(e: SchemaExporter)"],
               "Context", w=340)
    sg = d.cls(470, 10, "SchemaExporter", [], ["+ export(title, props)"], "Strategy", w=320)
    ab = d.cls(470, sg.bottom + 50, "TableExporter", [], ["+ export(...) {final}", "# headerRow(...)", "# row(...)",
                                                         "# title(...), footer(...)"], "AbstractClass",
               w=320, abstract=True)
    md = d.cls(380, ab.bottom + 60, "MarkdownExporter", [], [], "ConcreteClass", w=200)
    cs = d.cls(600, ab.bottom + 60, "CsvExporter", [], [], "ConcreteClass", w=190)
    n = d.note(10, ab.y, 340, 140, "export():<br>&nbsp;&nbsp;title(sb, title)<br>&nbsp;&nbsp;headerRow(sb, COLUMNS)"
                                   "<br>&nbsp;&nbsp;для кожної властивості:<br>&nbsp;&nbsp;&nbsp;&nbsp;row(sb, cells)"
                                   "<br>&nbsp;&nbsp;footer(sb, count)")
    y = 60
    d.edge(cx, sg, "aggr", out=(cx.right, y), into=(sg.x, y), labels=[("2", 0.8, 0, -12)])
    d.edge(ab, sg, "realize", out=(630, ab.y), into=(630, sg.bottom))
    bus = ab.bottom + 30
    d.edge(md, ab, "inherit", out=(480, md.y), into=(630, ab.bottom), points=[(480, bus), (630, bus)])
    d.edge(cs, ab, "inherit", out=(695, cs.y), into=(630, ab.bottom), points=[(695, bus), (630, bus)])
    d.edge(n, ab, "line", out=(n.right, ab.y + 40), into=(ab.x, ab.y + 40))
    dashed_last(d)
    return d


def pattern_flyweight():
    d = Diagram("pattern_flyweight")
    fa = d.cls(10, 10, "TokenStyles", ["- CACHE: EnumMap<TokenType,", "      AttributeSet>"],
               ["+ get(type): AttributeSet"], "FlyweightFactory", w=330)
    fw = d.cls(500, 10, "AttributeSet", ["колір, жирність"], [], "Flyweight", w=290)
    cl = d.cls(10, fa.bottom + 60, "JsonEditor", [], ["+ highlight()"], "Client", w=330)
    tk = d.cls(500, fa.bottom + 60, "JsonLexer.Token", ["+ type: TokenType", "+ start, length: int"], [],
               "зовнішній стан", w=290)
    y = 60
    d.edge(fa, fw, "aggr", out=(fa.right, y), into=(fw.x, y), labels=[("≤ 6", 0.8, 0, -12)])
    d.edge(cl, fa, "dep", out=(175, cl.y), into=(175, fa.bottom), label="get(type)", lx=50)
    y = cl.y + 50
    d.edge(cl, tk, "dep", out=(cl.right, y), into=(tk.x, y), label="tokenize()", ly=-12)
    d.note(10, max(cl.bottom, tk.bottom) + 30, 780, 44,
           "Схема на 1 МБ дає 150–220 тис. лексем і лише 6 об'єктів стилю")
    return d


ALL = [use_cases, conceptual, deployment, storage, architecture, classes_model, classes_editing,
       classes_storage, classes_ui, sequence, pattern_command, pattern_observer, pattern_export, pattern_flyweight]

if __name__ == "__main__":
    os.makedirs(SRC, exist_ok=True)
    only = set(sys.argv[1:])
    for fn in ALL:
        if only and fn.__name__ not in only:
            continue
        print(fn().save(SRC, IMG))
