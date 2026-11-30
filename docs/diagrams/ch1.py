"""Діаграми першого розділу: варіанти використання, концептуальна модель, розгортання."""
import sys
from uml import Diagram, font

OUT = sys.argv[1] if len(sys.argv) > 1 else "../img"


def use_cases():
    d = Diagram(1000, 800)
    d.rect(250, 20, 735, 765)
    d.text(617, 44, "JSON Tool", font(22, bold=True), anchor="mm")
    d.actor(90, 330, "Користувач")
    hand = (116, 375)
    left = [
        ("Відкрити або\nстворити схему", 90),
        ("Редагувати\nтекст схеми", 170),
        ("Редагувати метадані\nвластивостей", 250),
        ("Скасувати або\nповторити зміну", 330),
        ("Відновити\nзбережену версію", 410),
        ("Перевірити JSON-\nдокумент за схемою", 490),
        ("Переглянути\nпласке подання", 570),
        ("Експортувати таблицю\nвластивостей", 650),
        ("Зберегти схему\nу файл", 730),
    ]
    boxes = []
    for text, cy in left:
        b = d.usecase(450, cy, text, w=260, h=64)
        boxes.append(b)
        d.segment(hand, b.left())
    auto = d.usecase(830, 120, "Автоматично\nзберегти сесію", w=250, h=64)
    check = d.usecase(830, 300, "Перевірити\nкоректність схеми", w=250, h=64)
    for i in (1, 2):
        d.arrow([boxes[i].right(), auto.left()], head="open", dash=True)
        d.arrow([boxes[i].right(), check.left()], head="open", dash=True)
    d.label((655, 100), "«include»")
    d.label((660, 312), "«include»")
    d.arrow([boxes[5].right(), (830, 490), check.bottom()], head="open", dash=True)
    d.label((895, 420), "«include»")
    d.save(f"{OUT}/use_cases.png")


def conceptual():
    d = Diagram(1000, 830)
    change = d.cls(20, 30, "Зміна", ["час", "опис"], [], w=200)
    session = d.cls(390, 30, "Сесія роботи", ["час збереження"], [], w=220)
    snap = d.cls(760, 30, "Знімок версії", ["час", "текст схеми"], [], w=220)
    report = d.cls(20, 300, "Звіт експорту", ["формат (Markdown, CSV)", "вміст"], [], w=250)
    schema = d.cls(390, 300, "JSON-схема", ["текст", "файл", "ознака змін"], [], w=220)
    docu = d.cls(760, 300, "JSON-документ", ["текст"], [], w=220)
    prop = d.cls(170, 580, "Властивість", ["шлях", "тип", "формат", "опис", "приклад", "обов'язковість"], [], w=220)
    issue = d.cls(620, 580, "Помилка перевірки", ["рівень", "шлях (JSON Pointer)", "повідомлення", "рядок"], [], w=260)

    y = 70
    d.arrow([(change.x + change.w, y), (session.x, y)], head=None, mult_tail=("0..*", (245, y - 16)),
            mult_head=("1", (375, y - 16)), label="історія", lpos=(305, y + 18))
    d.arrow([(session.x + session.w, y), (snap.x, y)], head=None, mult_tail=("1", (625, y - 16)),
            mult_head=("0..30", (730, y - 16)), label="знімки", lpos=(685, y + 18))
    d.arrow([session.bottom(0.4), schema.top(0.4)], head=None, tail="fdiamond",
            mult_head=("1", (495, 285)), label="містить", lpos=(520, 200))
    d.arrow([session.bottom(0.8), (566, 200), (870, 200), docu.top()], head=None, tail="diamond",
            mult_head=("0..1", (900, 285)), label="містить", lpos=(720, 200))
    ly = schema.y + 50
    d.arrow([(docu.x, ly), (schema.x + schema.w, ly)], head="open", label="перевіряється\nза",
            lpos=(685, ly + 22), mult_tail=("0..*", (735, ly - 16)), mult_head=("1", (625, ly - 16)))
    d.arrow([(schema.x, ly), (report.x + report.w, ly)], head="open", label="експорт у",
            lpos=(330, ly + 22), mult_head=("0..*", (300, ly - 16)), mult_tail=("1", (375, ly - 16)))
    d.arrow([schema.bottom(0.3), (456, 520), (280, 520), prop.top(0.5)], head=None, tail="fdiamond",
            mult_head=("0..*", (305, 565)), label="складається з", lpos=(368, 505))
    d.arrow([prop.left(0.3), (130, prop.y + prop.h * 0.3), (130, prop.y + prop.h * 0.75), prop.left(0.75)],
            head=None, label="вкладені", lpos=(85, prop.y + prop.h * 0.52),
            mult_head=("0..*", (150, prop.y + prop.h * 0.75 + 16)))
    d.arrow([schema.bottom(0.75), (555, 540), (690, 540), issue.top(0.27)], head=None,
            mult_head=("0..*", (718, 565)), label="результат перевірки", lpos=(620, 525))
    d.arrow([docu.bottom(0.368), issue.top(0.85)], head=None, mult_head=("0..*", (875, 565)))
    d.save(f"{OUT}/conceptual.png")


def deployment():
    d = Diagram(1000, 520)
    d.node(20, 40, 940, 460, "ПК користувача: Windows 10/11 x64")
    d.node(50, 110, 400, 360, "Каталог JSONTool")
    d.artifact(80, 160, 340, 70, "JSONTool.exe\n(запускач jpackage)")
    d.artifact(80, 250, 340, 70, "app\\JSONTool.jar")
    d.artifact(80, 340, 340, 100, "runtime\\\n(JRE 21, модулі\njava.base, java.desktop)")
    d.node(530, 110, 400, 360, "Файлова система")
    d.artifact(560, 160, 340, 80, "*.schema.json, *.json\n(файли користувача)")
    d.artifact(560, 260, 340, 80, "%USERPROFILE%\\.jsontool\\\nautosave.json, history\\*.json")
    d.artifact(560, 360, 340, 80, "*.md, *.csv\n(результати експорту)")
    d.arrow([(450, 290), (530, 290)], head="open", tail="open", label="java.nio.file", lpos=(490, 270))
    d.save(f"{OUT}/deployment.png")


if __name__ == "__main__":
    use_cases()
    conceptual()
    deployment()
