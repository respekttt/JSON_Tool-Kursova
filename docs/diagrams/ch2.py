"""Діаграми другого розділу: сховище, архітектура, класи, послідовність, патерни."""
import sys
from uml import Diagram, font

OUT = sys.argv[1] if len(sys.argv) > 1 else "../img"


def storage():
    d = Diagram(1000, 470)
    d.package(20, 50, 390, 140, "%USERPROFILE%\\.jsontool")
    d.text(40, 90, "autosave.json", font())
    d.text(40, 130, "history\\", font())
    d.text(60, 162, "yyyyMMdd-HHmmss-SSS.json", font())
    sess = d.cls(530, 30, "Файл сесії (JSON)", [
        "version: number = 1",
        "savedAt: string (ISO-8601, UTC)",
        "schemaFile: string | null",
        "schemaText: string",
        "instanceText: string",
    ], [], w=400)
    d.arrow([(180, 90), (470, 90), (470, 110), (530, 110)], head="open", dash=True)
    d.arrow([(340, 162), (470, 162), (470, 140), (530, 140)], head=None, dash=True)
    d.label((730, 235), "формат обох файлів")
    d.package(20, 290, 390, 150, "Каталоги користувача")
    d.text(40, 325, "*.schema.json", font())
    d.text(40, 362, "*.json (документи)", font())
    d.text(40, 399, "*.md, *.csv (експорт)", font())
    d.note(450, 280, "Запис: файл.tmp, потім ATOMIC_MOVE\n"
                     "autosave.json перезаписується через 1,5 с\n"
                     "після останньої зміни\n"
                     "history\\: не частіше 1 разу на хвилину,\n"
                     "зберігаються 30 найновіших знімків", w=530)
    d.save(f"{OUT}/storage.png")


def architecture():
    d = Diagram(1000, 760)
    d.package(20, 50, 945, 150, "ui (подання)")
    d.component(40, 75, 220, 100, "MainWindow")
    d.component(280, 75, 200, 100, "JsonEditor")
    d.component(500, 75, 250, 100, "PropertyTable-\nModel, IssueList")
    d.component(770, 75, 180, 100, "ui.highlight")

    d.package(20, 260, 460, 150, "editing (зміни)")
    d.component(40, 285, 200, 100, "Command-\nHistory")
    d.component(260, 285, 200, 100, "Command\nта нащадки")
    d.package(520, 260, 445, 150, "export (вивантаження)")
    d.component(540, 285, 200, 100, "Schema-\nExporter")
    d.component(760, 285, 190, 100, "Markdown,\nCsv")

    d.package(20, 470, 460, 150, "schema (предметна логіка)")
    d.component(40, 495, 200, 100, "Schema-\nDocument")
    d.component(260, 495, 200, 100, "SchemaChecker,\nInstanceValidator")
    d.package(520, 470, 445, 150, "storage (збереження)")
    d.component(540, 495, 200, 100, "AutoSave-\nService")
    d.component(760, 495, 190, 100, "Session-\nStore")

    d.package(20, 680, 945, 60, "json (розбір і друк JSON)")
    d.text(492, 710, "Json, JsonFlattener, JsonParseException", font(), anchor="mm")

    dep = dict(head="open", dash=True)
    d.arrow([(250, 200), (250, 232)], **dep)
    d.arrow([(750, 200), (750, 232)], **dep)
    d.arrow([(250, 410), (250, 442)], **dep)
    d.arrow([(540, 410), (540, 436), (500, 436), (500, 545), (480, 545)], **dep)
    d.arrow([(965, 125), (985, 125), (985, 545), (965, 545)], **dep)
    d.arrow([(250, 620), (250, 652)], **dep)
    d.arrow([(750, 620), (750, 652)], **dep)
    d.save(f"{OUT}/architecture.png")


def classes_model():
    d = Diagram(1000, 990)
    doc = d.cls(20, 30, "SchemaDocument", [
        "- text: String",
        "- root: Object",
        "- issues: List<ValidationIssue>",
        "- properties: List<SchemaProperty>",
        "- file: Path",
        "- dirty: boolean",
    ], [
        "+ load(text, file)",
        "+ setText(text, origin)",
        "+ setField(pointer, field, value, origin)",
        "+ getField(pointer, field): String",
        "+ markSaved(file)",
        "+ addListener(l: Listener)",
    ], w=430)
    lst = d.cls(560, 30, "SchemaDocument.Listener", [], ["+ schemaChanged(doc, origin)"], stereo="interface", w=420)
    origin = d.cls(560, 150, "SchemaDocument.Origin", ["TEXT_EDITOR, PROPERTY_TABLE,", "FILE, HISTORY, RESTORE"], [],
                   stereo="enumeration", w=420)
    issue = d.cls(560, 310, "ValidationIssue", [
        "+ severity: Severity",
        "+ path: String",
        "+ message: String",
        "+ line: int",
    ], ["+ error(path, msg)", "+ warning(path, msg)"], stereo="record", w=420)
    chk = d.cls(560, 620, "SchemaChecker", [], ["+ check(schema): List<ValidationIssue>"], w=420)
    val = d.cls(560, 760, "InstanceValidator", ["- rootSchema: Object"],
                ["+ validate(schema, instance):", "     List<ValidationIssue>"], w=420)
    prop = d.cls(20, 470, "SchemaProperty", [
        "+ pointer: List<String>",
        "+ path: String",
        "+ type, format: String",
        "+ description, example: String",
        "+ required: boolean",
    ], ["+ get(f: Field): String"], stereo="record", w=380)
    field = d.cls(20, 830, "SchemaProperty.Field", ["TYPE, FORMAT, REQUIRED,", "DESCRIPTION, EXAMPLE"], [],
                  stereo="enumeration", w=380)

    d.arrow([(doc.x + doc.w, 80), (lst.x, 80)], head="open", tail="diamond", label="listeners", lpos=(505, 64),
            mult_head=("0..*", (530, 98)))
    d.arrow([(doc.x + doc.w, 220), (origin.x, 220)], head="open", dash=True, label="«use»", lpos=(505, 204))
    d.arrow([(doc.x + doc.w, 350), (issue.x, 350)], head="open", tail="fdiamond", label="issues", lpos=(505, 334),
            mult_head=("0..*", (530, 368)))
    d.arrow([doc.bottom(0.3), prop.top(0.34)], head="open", tail="fdiamond", label="properties",
            lpos=(215, 430), mult_head=("0..*", (110, 450)))
    d.arrow([(doc.x + doc.w, doc.y + doc.h - 20), (505, doc.y + doc.h - 20), (505, chk.y + 50), (chk.x, chk.y + 50)],
            head="open", dash=True, label="«use»", lpos=(470, 560))
    d.arrow([chk.top(0.5), issue.bottom(0.5)], head="open", dash=True, label="створює", lpos=(830, 590))
    d.arrow([(val.x + val.w, val.y + 40), (990, val.y + 40), (990, issue.y + 60), (issue.x + issue.w, issue.y + 60)],
            head="open", dash=True)
    d.label((925, 740), "створює")
    d.arrow([prop.bottom(0.5), field.top(0.5)], head="open", dash=True, label="«use»", lpos=(250, 800))
    d.save(f"{OUT}/classes_model.png")


def classes_editing():
    d = Diagram(1000, 920)
    cmd = d.cls(20, 30, "Command", [], ["+ execute()", "+ undo()", "+ description(): String"], stereo="interface", w=300)
    hist = d.cls(540, 30, "CommandHistory", [
        "- undo, redo: Deque<Command>",
        "- journal: List<Entry>",
        "- limit: int",
    ], ["+ execute(c: Command)", "+ undo()", "+ redo()", "+ canUndo(), canRedo(): boolean",
        "+ journal(): List<Entry>", "+ addListener(l: Runnable)"], w=420)
    epc = d.cls(20, 360, "EditPropertyCommand", ["- pointer: List<String>", "- field: Field",
                                                 "- newValue, oldValue: String"], [], w=330)
    tec = d.cls(380, 360, "TextEditCommand", ["- before, after: String", "- origin: Origin"],
                ["+ typed(doc, before, after)"], w=320)
    d.arrow([(hist.x, 80), (cmd.x + cmd.w, 80)], head="open", tail="diamond", mult_head=("0..*", (345, 64)))
    d.arrow([epc.top(0.5), (185, 320), (170, 320), cmd.bottom(0.5)], head="triangle", dash=True)
    d.arrow([tec.top(0.5), (540, 320), (185, 320)], head=None, dash=True)

    exp = d.cls(20, 580, "SchemaExporter", [], ["+ name(): String", "+ fileExtension(): String",
                                               "+ export(title, props): String"], stereo="interface", w=360)
    tab = d.cls(470, 560, "TableExporter", ["# COLUMNS: List<String>"], [
        "+ export(title, props): String {final}", "# title(sb, title)", "# headerRow(sb, columns)",
        "# row(sb, cells)", "# footer(sb, count)"], abstract=True, w=400)
    md = d.cls(470, 850, "MarkdownExporter", [], [], w=190)
    csv = d.cls(680, 850, "CsvExporter", [], [], w=190)
    d.arrow([(tab.x, 640), (exp.x + exp.w, 640)], head="triangle", dash=True)
    d.arrow([md.top(0.5), (565, 818), (670, 818), tab.bottom(0.5)], head="triangle")
    d.arrow([csv.top(0.5), (775, 818), (670, 818)], head=None)
    d.save(f"{OUT}/classes_editing.png")


def classes_storage():
    d = Diagram(1000, 510)
    sess = d.cls(20, 30, "Session", ["+ savedAt: Instant", "+ schemaFile: String", "+ schemaText: String",
                                    "+ instanceText: String"], ["+ toJson(): String", "+ fromJson(text): Session"],
                 stereo="record", w=340)
    store = d.cls(500, 30, "SessionStore", ["- home: Path", "- maxSnapshots: int"],
                  ["+ saveAutosave(s), loadAutosave()", "+ clearAutosave()", "+ saveSnapshot(s), snapshots()",
                   "+ writeAtomically(path, text)"], w=420)
    auto = d.cls(500, 300, "AutoSaveService", ["- delayMs: long", "- snapshotInterval: Duration"],
                 ["+ changed()", "+ flush()", "+ shutdown()"], w=420)
    d.arrow([(store.x, 100), (sess.x + sess.w, 100)], head="open", dash=True, label="«use»", lpos=(430, 84))
    d.arrow([auto.top(0.5), store.bottom(0.5)], head="open", label="store", lpos=(750, 278))
    d.arrow([(auto.x, 380), (190, 380), sess.bottom(0.5)], head="open", dash=True, label="Supplier<Session>",
            lpos=(330, 364))
    d.save(f"{OUT}/classes_storage.png")


def classes_ui():
    d = Diagram(1000, 760)
    mw = d.cls(20, 30, "MainWindow", [
        "- doc: SchemaDocument",
        "- history: CommandHistory",
        "- store: SessionStore",
        "- autoSave: AutoSaveService",
        "- schemaEditor, instanceEditor: JsonEditor",
    ], [
        "+ schemaChanged(doc, origin)",
        "+ offerRestore(s: Session)",
        "+ refreshAll()",
        "- validateInstance()",
        "- refreshFlat()",
        "- save(as: boolean): boolean",
        "- export(e: SchemaExporter)",
        "- restoreSnapshot()",
    ], stereo="JFrame", w=470)
    app = d.cls(620, 30, "App", ["~ TEMPLATE_SCHEMA: String"], ["+ main(args)"], w=330)
    ed = d.cls(620, 230, "JsonEditor", ["- idle: Timer"], ["+ onEdit(listener)", "+ setTextSilently(text)",
                                                         "+ flushPendingEdit()", "+ highlight()", "+ goToLine(n)"],
               stereo="JTextPane", w=330)
    ptm = d.cls(20, 560, "PropertyTableModel", ["- rows: List<SchemaProperty>"],
                ["+ setValueAt(v, row, col)", "+ schemaChanged(doc, origin)"], stereo="AbstractTableModel", w=380)
    il = d.cls(450, 630, "IssueList", [], ["+ show(issues, okText)"], stereo="JList", w=230)
    lex = d.cls(720, 520, "JsonLexer", [], ["+ tokenize(text): List<Token>"], w=270)
    sty = d.cls(720, 650, "TokenStyles", [], ["+ get(type): AttributeSet"], w=270)
    d.arrow([(app.x, 80), (mw.x + mw.w, 80)], head="open", dash=True, label="створює", lpos=(545, 64))
    d.arrow([(mw.x + mw.w, 290), (ed.x, 290)], head="open", tail="fdiamond", mult_head=("2", (600, 274)))
    d.arrow([mw.bottom(0.4), ptm.top(0.5)], head="open", tail="fdiamond")
    d.arrow([mw.bottom(0.9), (443, 600), (565, 600), il.top(0.5)], head="open", tail="fdiamond",
            mult_head=("2", (585, 615)))
    d.arrow([ed.bottom(0.5), lex.top(0.4)], head="open", dash=True, label="«use»", lpos=(845, 495))
    d.arrow([(ed.x + ed.w, ed.y + 100), (995, ed.y + 100), (995, sty.y + 40), (sty.x + sty.w, sty.y + 40)],
            head="open", dash=True)
    d.save(f"{OUT}/classes_ui.png")


def sequence():
    d = Diagram(1000, 620)
    xs = [60, 215, 375, 535, 700, 900]
    names = ["Користувач", "PropertyTable-\nModel", "Command-\nHistory", "EditProperty-\nCommand",
             "Schema-\nDocument", "Слухачі"]
    for x, n in zip(xs, names):
        d.lifeline(x, 20, n, 610, w=150 if x not in (60, 900) else 115)
    d.activation(xs[1], 120, 400)
    d.activation(xs[2], 145, 380)
    d.activation(xs[3], 175, 350)
    d.activation(xs[4], 205, 330)
    d.message(xs[0], xs[1] - 6, 120, "змінює комірку")
    d.message(xs[1] + 6, xs[2] - 6, 145, "execute(cmd)")
    d.message(xs[2] + 6, xs[3] - 6, 175, "execute()")
    d.message(xs[3] + 6, xs[4] - 6, 205, "setField(...)")
    d.message(xs[4], 0, 230, "розбір і\nперевірка", self_call=True)
    d.message(xs[4] + 6, xs[5] - 6, 305, "schemaChanged()")
    d.message(xs[4] - 6, xs[3] + 6, 330, "", reply=True)
    d.message(xs[3] - 6, xs[2] + 6, 350, "", reply=True)
    d.message(xs[2] - 6, xs[1] + 6, 380, "журнал оновлено", reply=True)
    d.note(560, 420, "Слухачі: MainWindow (текст, помилки,\nперевірка документа), PropertyTableModel\n"
                     "(рядки), AutoSaveService.changed()", w=430)
    d.note(20, 525, "Через 1,5 с без змін AutoSaveService пише autosave.json у фоновому потоці.\n"
                    "Ctrl+Z викликає CommandHistory.undo(), команда повертає старе значення.", w=740)
    d.save(f"{OUT}/sequence_edit.png")


def pattern_command():
    d = Diagram(1000, 470)
    inv = d.cls(20, 30, "CommandHistory", ["- undo, redo: Deque"], ["+ execute(c)", "+ undo()", "+ redo()"],
                stereo="Invoker", w=300)
    cmd = d.cls(420, 30, "Command", [], ["+ execute()", "+ undo()", "+ description()"], stereo="Command", w=260)
    cl = d.cls(760, 30, "PropertyTableModel", [], ["+ setValueAt(...)"], stereo="Client", w=230)
    c1 = d.cls(300, 270, "EditPropertyCommand", ["- field, oldValue, newValue"], [], stereo="ConcreteCommand", w=330)
    c2 = d.cls(20, 270, "TextEditCommand", ["- before, after"], [], stereo="ConcreteCommand", w=250)
    rec = d.cls(700, 270, "SchemaDocument", [], ["+ setField(...)", "+ setText(...)"], stereo="Receiver", w=280)
    d.arrow([(inv.x + inv.w, 80), (cmd.x, 80)], head="open", tail="diamond", mult_head=("0..*", (395, 64)))
    d.arrow([(cl.x, 80), (cmd.x + cmd.w, 80)], head="open", dash=True, label="створює", lpos=(720, 64))
    d.arrow([c1.top(0.5), (465, 230), (550, 230), cmd.bottom(0.5)], head="triangle", dash=True)
    d.arrow([c2.top(0.5), (145, 230), (465, 230)], head=None, dash=True)
    d.arrow([(c1.x + c1.w, 320), (rec.x, 320)], head="open", label="receiver", lpos=(665, 304))
    d.arrow([c2.bottom(0.5), (145, 440), (840, 440), rec.bottom(0.5)], head="open", label="receiver", lpos=(500, 424))
    d.save(f"{OUT}/pattern_command.png")


def pattern_observer():
    d = Diagram(1000, 420)
    subj = d.cls(20, 30, "SchemaDocument", ["- listeners: List<Listener>"],
                 ["+ addListener(l)", "+ removeListener(l)", "- fire(origin)"], stereo="Subject", w=360)
    obs = d.cls(560, 30, "Listener", [], ["+ schemaChanged(doc, origin)"], stereo="Observer", w=360)
    o1 = d.cls(20, 290, "MainWindow", [], [], stereo="ConcreteObserver", w=260)
    o2 = d.cls(330, 290, "PropertyTableModel", [], [], stereo="ConcreteObserver", w=300)
    d.note(680, 270, "MainWindow передає зміну\nв AutoSaveService.changed(),\nкрім відкриття файлу", w=300)
    d.arrow([(subj.x + subj.w, 80), (obs.x, 80)], head="open", tail="diamond", mult_head=("0..*", (530, 64)))
    d.arrow([o1.top(0.5), (150, 230), (740, 230), obs.bottom(0.5)], head="triangle", dash=True)
    d.arrow([o2.top(0.5), (480, 230)], head=None, dash=True)
    d.save(f"{OUT}/pattern_observer.png")


def pattern_export():
    d = Diagram(1000, 540)
    ctx = d.cls(20, 30, "MainWindow", ["- EXPORTERS: List<SchemaExporter>"], ["- export(e: SchemaExporter)"],
                stereo="Context", w=400)
    strat = d.cls(560, 30, "SchemaExporter", [], ["+ export(title, props)"], stereo="Strategy", w=330)
    tmpl = d.cls(560, 190, "TableExporter", [], ["+ export(...) {final}", "# headerRow(...)", "# row(...)",
                                                 "# title(...), footer(...)"], stereo="AbstractClass",
                 abstract=True, w=330)
    md = d.cls(440, 440, "MarkdownExporter", [], [], stereo="ConcreteClass", w=250)
    csv = d.cls(720, 440, "CsvExporter", [], [], stereo="ConcreteClass", w=250)
    d.arrow([(ctx.x + ctx.w, 80), (strat.x, 80)], head="open", tail="diamond", mult_head=("2", (540, 64)))
    d.arrow([tmpl.top(0.5), strat.bottom(0.5)], head="triangle", dash=True)
    d.arrow([md.top(0.5), (565, 410), (725, 410), tmpl.bottom(0.5)], head="triangle")
    d.arrow([csv.top(0.5), (845, 410), (725, 410)], head=None)
    n = d.note(20, 210, "export():\n  title(sb, title)\n  headerRow(sb, COLUMNS)\n  для кожної властивості\n"
                        "    row(sb, cells)\n  footer(sb, count)", w=330)
    d.arrow([(n.x + n.w, 280), (tmpl.x, 280)], head=None, dash=True)
    d.save(f"{OUT}/pattern_export.png")


def pattern_flyweight():
    d = Diagram(1000, 450)
    fac = d.cls(20, 30, "TokenStyles", ["- CACHE: EnumMap<TokenType, AttributeSet>"], ["+ get(type): AttributeSet"],
                stereo="FlyweightFactory", w=460)
    fw = d.cls(620, 30, "AttributeSet", ["колір, жирність"], [], stereo="Flyweight", w=300)
    cl = d.cls(20, 250, "JsonEditor", [], ["+ highlight()"], stereo="Client", w=260)
    tok = d.cls(620, 250, "JsonLexer.Token", ["+ type: TokenType", "+ start, length: int"], [],
                stereo="зовнішній стан", w=300)
    d.arrow([(fac.x + fac.w, 80), (fw.x, 80)], head="open", tail="diamond", mult_head=("≤ 6", (590, 64)))
    d.arrow([cl.top(0.5), (150, fac.y + fac.h)], head="open", dash=True, label="get(type)", lpos=(220, 215))
    d.arrow([(cl.x + cl.w, 300), (tok.x, 300)], head="open", dash=True, label="tokenize()", lpos=(450, 284))
    d.note(300, 395, "Документ на 1 МБ дає близько 100 тис. лексем і лише 6 об'єктів стилю", w=680)
    d.save(f"{OUT}/pattern_flyweight.png")


if __name__ == "__main__":
    storage()
    architecture()
    classes_model()
    classes_editing()
    classes_storage()
    classes_ui()
    sequence()
    pattern_command()
    pattern_observer()
    pattern_export()
    pattern_flyweight()
