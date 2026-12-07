"""Повне збирання записки: docx, розриви таблиць з «Продовження таблиці», розкладка рисунків, зміст і PDF.

Запуск з кореня репозиторію:  python docs/report/make_report.py

Цикл повторює збирання, доки Word не покаже, що:
- кожна таблиця, яка не вміщується на сторінку, розрізана і має напис «Продовження таблиці»;
- перед жодним рисунком посеред розділу немає порожнього низу сторінки (рисунок тоді
  переноситься на один абзац тексту нижче, а текст заповнює сторінку).
"""
import json
import os
import re
import subprocess
import sys

import pymupdf as fitz

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "..", "..", "KP_JSON_Tool_Solianyk_IA-44.docx")
PDF = DOCX[:-5] + ".pdf"
SPLITS = os.path.join(HERE, "table_splits.json")
SHIFTS = os.path.join(HERE, "figure_shifts.json")
LOG = os.path.join(HERE, "table_log.json")
MIN_FILL = 0.85
MAX_SHIFT = 4


def ps(script, *args):
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                          os.path.join(HERE, script), *args], capture_output=True, text=True, check=True)
    return out.stdout


def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)


def build():
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_report.py")], check=True,
                   capture_output=True)
    with open(LOG, encoding="utf-8") as f:
        return json.load(f)


def new_table_split(log, splits):
    breaks = [line.split() for line in ps("table_breaks.ps1", "-Docx", DOCX).splitlines() if line.strip()]
    # таблиця Word №1 — календарний план шаблону, далі таблиці записки в порядку журналу
    for (_, row), (key, start) in zip(breaks[1:], log["tables"]):
        row = int(row)
        cut = start + row - 2  # row 1 — шапка
        if row and cut > start and cut not in splits.get(key, []):
            splits.setdefault(key, []).append(cut)
            return key
    return None


def first_gap(log, shifts):
    """Перший рисунок, перед яким попередня сторінка заповнена менше ніж на MIN_FILL
    і який ще можна відкласти (рисунки, що досягли MAX_SHIFT, пропускаємо)."""
    d = fitz.open(PDF)
    for i in range(len(d) - 1):
        page, nxt = d[i], d[i + 1]
        h = page.rect.height
        blocks = [b for b in page.get_text("blocks") if b[4].strip() and b[3] < h - 40]
        bottom = max([b[3] for b in blocks] + [x["bbox"][3] for x in page.get_image_info()] + [0]) / h
        if bottom >= MIN_FILL:
            continue
        imgs = sorted(x["bbox"][1] for x in nxt.get_image_info())
        texts = sorted(b[1] for b in nxt.get_text("blocks") if b[4].strip() and b[1] > 60)
        if not imgs or (texts and texts[0] < imgs[0]):
            continue  # наступна сторінка починається текстом: це кінець розділу або таблиця
        m = re.search(r"Рисунок (\d+\.\d+) –", nxt.get_text())
        if m and m[1] in log["figs"] and shifts.get(log["figs"][m[1]], 0) < MAX_SHIFT:
            return log["figs"][m[1]], i + 1
    return None, None


splits, shifts = {}, {}
save(SPLITS, splits)
save(SHIFTS, shifts)
for attempt in range(40):
    log = build()
    key = new_table_split(log, splits)
    if key:
        print("розрив таблиці", key, splits[key])
        save(SPLITS, splits)
        continue
    ps("to_pdf.ps1", "-Docx", DOCX)
    fig, page = first_gap(log, shifts)
    if not fig:
        break
    shifts[fig] = shifts.get(fig, 0) + 1
    print(f"рисунок {fig}: порожній низ на с. {page}, переносимо на {shifts[fig]} абз.")
    # таблиці після цього рисунка розкладуться інакше: їхні розриви шукаємо знову
    order = [tuple(o) for o in log["order"]]
    pos = order.index(("fig", fig))
    for kind, k in order[pos:]:
        if kind == "tab":
            splits.pop(k, None)
    save(SPLITS, splits)
    save(SHIFTS, shifts)
# після останнього перенесення рисунків таблиці могли лягти інакше: перевіряємо розриви ще раз
while True:
    log = build()
    key = new_table_split(log, splits)
    if not key:
        break
    print("розрив таблиці", key, splits[key])
    save(SPLITS, splits)
print("розриви таблиць:", splits)
print("перенесені рисунки:", shifts)
print(ps("to_pdf.ps1", "-Docx", DOCX).strip())
