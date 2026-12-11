"""Оформление отчётов по ГОСТ 7.32-2017 (python-docx), общие функции для Lab_7...Lab_10.

Те же правила, что в Lab_6/make_report.py: TNR 14, интервал 1,5, отступ 1,25,
поля 30/15/20/20 мм, нумерация страниц внизу по центру, титульный лист без номера.
"""
import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

C, R, L = WD_ALIGN_PARAGRAPH.CENTER, WD_ALIGN_PARAGRAPH.RIGHT, WD_ALIGN_PARAGRAPH.LEFT
STUDENT = "Абдисаламов А."
GROUP = "__________"
TEACHER = "____________________"
YEAR = "2026"

TOOLS_TEXT = [
    "Работа выполнялась в операционной системе Ubuntu Linux. Пакет WinAVR, "
    "указанный в методических указаниях, предназначен для Windows, поэтому "
    "использованы его функциональные аналоги:",
    "– avr-gcc 7.3.0, binutils-avr, avr-libc – компилятор языка С и библиотеки "
    "для микроконтроллеров AVR (аналог компилятора WinAVR);",
    "– GNU Make и Makefile из лабораторной работы №1 (аналог пункта меню "
    "«Tools – Make all» программы Programmers Notepad);",
    "– SimulIDE 1.1.0 – программа моделирования схем с микроконтроллерами "
    "(используется вместо Proteus ISIS, который не работает в Linux; "
    "методические указания допускают оба варианта).",
    "Функция задержки подключается из заголовка <util/delay.h>: заголовок "
    "<avr/delay.h> из методических указаний в avr-libc устарел и является "
    "его псевдонимом. Тактовая частота микроконтроллера в Makefile (F_CPU) и "
    "в свойствах модели ATmega8 в SimulIDE одинакова – 1 МГц, поэтому "
    "задержки в модели соответствуют реальному времени.",
]


class Report:
    def __init__(self, lab_no, topic):
        self.lab_no, self.topic, self.fig = lab_no, topic, 0
        d = self.doc = Document()
        st = d.styles["Normal"]
        st.font.name, st.font.size = "Times New Roman", Pt(14)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        pf = st.paragraph_format
        pf.line_spacing, pf.first_line_indent = 1.5, Cm(1.25)
        pf.space_before = pf.space_after = Pt(0)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        s = d.sections[0]
        s.page_height, s.page_width = Cm(29.7), Cm(21.0)
        s.left_margin, s.right_margin = Cm(3), Cm(1.5)
        s.top_margin = s.bottom_margin = Cm(2)
        self._title()

    # --- примитивы ---
    def para(self, text="", align=None, bold=False, indent=True, size=None, after=0):
        p = self.doc.add_paragraph()
        if align is not None:
            p.alignment = align
        if not indent:
            p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(after)
        if text:
            r = p.add_run(text)
            r.bold = bold
            if size:
                r.font.size = Pt(size)
        return p

    def heading(self, text):
        p = self.para(text.upper(), C, bold=True, indent=False, after=12)
        p.paragraph_format.keep_with_next = True

    def sub(self, text):
        p = self.para(text, L, bold=True, after=6)
        p.paragraph_format.keep_with_next = True

    def items(self, lines):
        for t in lines:
            self.para(f"– {t}")

    def steps(self, lines):
        for i, t in enumerate(lines, 1):
            self.para(f"{i}) {t}")

    def next_fig(self):
        return self.fig + 1

    def figure(self, path, caption, width_cm=15.5):
        self.fig += 1
        p = self.para(align=C, indent=False)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(path), width=Cm(width_cm))
        self.para(f"Рисунок {self.fig} – {caption}", C, indent=False, after=12)
        return self.fig

    def code(self, text):
        for line in text.rstrip("\n").split("\n"):
            p = self.para(indent=False)
            p.alignment = L
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(line.replace("\t", "    ") if line else " ")
            r.font.name, r.font.size = "Courier New", Pt(11)
        self.para()

    def table(self, rows, widths=None):
        t = self.doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cell = t.cell(i, j)
                cell.text = str(val)
                pp = cell.paragraphs[0]
                pp.paragraph_format.first_line_indent = Cm(0)
                pp.paragraph_format.line_spacing = 1.0
                pp.alignment = C
                for r in pp.runs:
                    r.font.size = Pt(12)
                    r.bold = i == 0
        self.para()

    # --- типовые блоки ---
    def tools(self):
        self.heading("2 Используемые программные средства")
        for t in TOOLS_TEXT:
            self.para(t)
        self.para()

    def build(self, task_dir, label="Программа"):
        """Текст программы + результат компиляции из build.log."""
        src = (task_dir / "main.c").read_text(encoding="utf-8")
        self.code(src)
        log = (task_dir / "build.log").read_text(encoding="utf-8")
        prog = re.search(r"Program:\s+(\d+) bytes \(([\d.]+)% Full\)", log)
        code = re.search(r"Process Exit Code: (\d+)", log)
        assert prog and code, f"нет результата сборки в {task_dir}/build.log"
        self.para(f"{label} скомпилирована командой make (аналог «Tools – Make all»). "
                  f"Размер программы – {prog.group(1)} байт ({prog.group(2).replace('.', ',')} % "
                  f"памяти программ), код завершения Process Exit Code: {code.group(1)} – "
                  "компиляция прошла без ошибок. Отчёт компилятора:")
        lines = [ln for ln in log.splitlines() if ln.strip() and not ln.startswith("(")]
        self.code("\n".join(lines))

    def _title(self):
        p = self.para
        p("МИНИСТЕРСТВО НАУКИ И ВЫСШЕГО ОБРАЗОВАНИЯ", C, indent=False)
        p("Наименование учебного заведения", C, indent=False)
        p("Кафедра ______________________________", C, indent=False)
        for _ in range(6):
            p(indent=False)
        p("ОТЧЁТ", C, bold=True, indent=False, size=16)
        p(f"по лабораторной работе № {self.lab_no}", C, indent=False)
        p(f"«{self.topic}»", C, indent=False)
        p("по дисциплине «Микроконтроллеры и ПЛИС»", C, indent=False)
        p("Вариант 1", C, indent=False)
        for _ in range(4):
            p(indent=False)
        p(f"Выполнил: студент гр. {GROUP}", R, indent=False)
        p(STUDENT, R, indent=False)
        p(indent=False)
        p("Проверил:", R, indent=False)
        p(TEACHER, R, indent=False)
        for _ in range(6):
            p(indent=False)
        p(YEAR, C, indent=False)
        body = self.doc.add_section(WD_SECTION.NEW_PAGE)
        body.footer.is_linked_to_previous = False
        fp = body.footer.paragraphs[0]
        fp.alignment = C
        fp.paragraph_format.first_line_indent = Cm(0)
        run = fp.add_run()
        for tag, txt in (("begin", None), (None, "PAGE"), ("end", None)):
            if tag:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tag)
            else:
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = txt
            run._r.append(el)
        run.font.size = Pt(12)

    def save(self, path):
        self.doc.save(path)
        print(f"saved {path} ({self.fig} figures)")


def shot(task_dir, name):
    p = Path(task_dir) / "screenshots" / name
    assert p.exists(), f"нет скриншота {p}"
    return p
