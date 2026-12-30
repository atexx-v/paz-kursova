import copy
import os
import re
from typing import List, Optional, Tuple

import docx
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FONT = "Times New Roman"


def set_runs_text(paragraph, text: str) -> None:
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for run in runs[1:]:
        run.text = ""


class Builder:
    def __init__(self, template_path: str):
        self.doc = docx.Document(template_path)
        body = self.doc.element.body
        children = list(body.iterchildren())
        self.title_elements = children[:25]
        self.toc_heading = copy.deepcopy(children[25])
        self.toc_table = copy.deepcopy(children[26])
        for element in children[25:]:
            if element.tag != W + "sectPr":
                body.remove(element)
        self.figure_no = [0, 0]
        self.table_no = [0, 0]
        self.chapter = 0
        self.headings: List[Tuple[int, str]] = []
        self.counts = {"figures": 0, "tables": 0, "sources": 0}
        self._configure_page()

    def _configure_page(self) -> None:
        section = self.doc.sections[0]
        section.left_margin = Mm(30)
        section.right_margin = Mm(10)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        self._add_page_number(section)

    def _add_page_number(self, section) -> None:
        section.different_first_page_header_footer = True
        footer = section.footer
        footer.is_linked_to_previous = False
        paragraph = footer.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for text, kind in (("begin", None), (" PAGE ", "instr"), ("end", None)):
            run = paragraph.add_run()
            run.font.name = FONT
            run.font.size = Pt(14)
            if kind == "instr":
                element = OxmlElement("w:instrText")
                element.set(qn("xml:space"), "preserve")
                element.text = text
            else:
                element = OxmlElement("w:fldChar")
                element.set(qn("w:fldCharType"), text)
            run._r.append(element)

    def title_page(self, discipline: str, topic: str, group: str, student: str, supervisor_line: str, supervisor: str,
                   year: str) -> None:
        paragraphs = self.doc.paragraphs
        set_runs_text(paragraphs[7], "курсовий проєкт")
        set_runs_text(paragraphs[9], "«%s»" % discipline)
        set_runs_text(paragraphs[11], "«%s»" % topic)
        set_runs_text(paragraphs[15], "Виконав: студент гр. %s" % group)
        runs = paragraphs[15].runs
        runs[0].text = "Виконав: "
        runs[1].text = "студент гр. %s" % group
        for run in runs[2:]:
            run.text = ""
        set_runs_text(paragraphs[16], student)
        runs = paragraphs[17].runs
        runs[0].text = "Керівник: "
        runs[1].text = supervisor_line
        for run in runs[2:]:
            run.text = ""
        set_runs_text(paragraphs[18], supervisor)
        from docx.shared import Emu
        for index in (15, 16, 17, 18):
            paragraph = paragraphs[index]
            paragraph.paragraph_format.left_indent = Emu(3960495)
            paragraph.paragraph_format.first_line_indent = Emu(0)
            paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        set_runs_text(paragraphs[24], "Львів %s" % year)
        for index in (12, 13, 19, 20, 21, 22):
            element = paragraphs[index]._p
            element.getparent().remove(element)

    def _paragraph(self, text: str = "", style: Optional[str] = None):
        paragraph = self.doc.add_paragraph(style=style)
        if text:
            paragraph.add_run(text)
        return paragraph

    def heading1(self, text: str, numbered: bool = False, toc: bool = True):
        if numbered:
            self.chapter += 1
            self.figure_no = [self.chapter, 0]
            self.table_no = [self.chapter, 0]
            full = "Розділ %d. %s" % (self.chapter, text)
        else:
            full = text
        paragraph = self._paragraph(full, "Heading 1")
        if toc:
            self.headings.append((1, full))
        return paragraph

    def heading2(self, number: str, text: str):
        full = "%s. %s" % (number, text)
        paragraph = self._paragraph(full, "Heading 2")
        self.headings.append((2, full))
        return paragraph

    def text(self, text: str):
        return self._paragraph(text, "Normal")

    def bullets(self, items: List[str]) -> None:
        for item in items:
            paragraph = self._paragraph("", "Normal")
            paragraph.paragraph_format.first_line_indent = Cm(1.25)
            paragraph.add_run("– " + item)

    def code(self, lines: List[str], size: float = 10.0) -> None:
        for line in lines:
            paragraph = self._paragraph("", "Normal")
            paragraph.paragraph_format.first_line_indent = Cm(0)
            paragraph.paragraph_format.line_spacing = 1.0
            paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = paragraph.add_run(line if line else " ")
            run.font.name = FONT
            run.font.size = Pt(size)

    def formula(self, expression: str, number: str) -> None:
        paragraph = self._paragraph("", "Normal")
        paragraph.paragraph_format.first_line_indent = Cm(0)
        paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.add_run("%s          (%s)" % (expression, number))

    def figure(self, path: str, caption: str, width_cm: float = 14.0) -> None:
        self.figure_no[1] += 1
        self.counts["figures"] += 1
        picture = self._paragraph("", "Рисунок")
        picture.paragraph_format.keep_with_next = True
        picture.add_run().add_picture(path, width=Cm(width_cm))
        label = self._paragraph("Рисунок %d.%d – %s" % (self.figure_no[0], self.figure_no[1], caption), "Рисунок")
        label.paragraph_format.space_after = Pt(10)

    def figure_label(self) -> str:
        return "%d.%d" % (self.figure_no[0], self.figure_no[1] + 1)

    def table_label(self) -> str:
        return "%d.%d" % (self.table_no[0], self.table_no[1] + 1)

    def table(self, caption: str, rows: List[List[str]], widths_cm: List[float], size: float = 12.0) -> None:
        self.table_no[1] += 1
        self.counts["tables"] += 1
        label = self._paragraph("Таблиця %d.%d – %s" % (self.table_no[0], self.table_no[1], caption), "Normal")
        label.paragraph_format.first_line_indent = Cm(0)
        label.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        label.paragraph_format.keep_with_next = True
        label.paragraph_format.space_before = Pt(6)
        table = self.doc.add_table(rows=len(rows), cols=len(widths_cm))
        self._borders(table)
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                cell = table.cell(r, c)
                cell.width = Cm(widths_cm[c])
                paragraph = cell.paragraphs[0]
                paragraph.style = self.doc.styles["Normal"]
                paragraph.paragraph_format.first_line_indent = Cm(0)
                paragraph.paragraph_format.line_spacing = 1.0
                paragraph.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
                paragraph.paragraph_format.space_after = Pt(2)
                run = paragraph.add_run(str(value))
                run.font.size = Pt(size)
                run.font.name = FONT
                run.bold = (r == 0)
            self._row_props(table.rows[r], header=(r == 0))
        spacer = self._paragraph("", "Normal")
        spacer.paragraph_format.space_after = Pt(0)

    @staticmethod
    def _row_props(row, header: bool) -> None:
        properties = row._tr.get_or_add_trPr()
        properties.append(OxmlElement("w:cantSplit"))
        if header:
            properties.append(OxmlElement("w:tblHeader"))

    @staticmethod
    def _borders(table) -> None:
        properties = table._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            element = OxmlElement("w:" + side)
            element.set(qn("w:val"), "single")
            element.set(qn("w:sz"), "4")
            element.set(qn("w:space"), "0")
            element.set(qn("w:color"), "000000")
            borders.append(element)
        properties.append(borders)

    def page_break(self) -> None:
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def sources(self, entries: List[Tuple[str, List[str]]]) -> None:
        number = 0
        for group, items in entries:
            if group:
                title = self._paragraph("", "Normal")
                title.paragraph_format.first_line_indent = Cm(0)
                run = title.add_run(group)
                run.bold = True
            for item in items:
                number += 1
                self.counts["sources"] += 1
                entry = self._paragraph("%d. %s" % (number, item), "Normal")
                entry.paragraph_format.first_line_indent = Cm(1.25)

    def toc(self, entries: List[Tuple[int, str, int]]) -> None:
        heading = copy.deepcopy(self.toc_heading)
        body = self.doc.element.body
        body.insert(len(body) - 1, heading)
        table = copy.deepcopy(self.toc_table)
        rows = table.findall(W + "tr")
        level_one, level_two = copy.deepcopy(rows[0]), copy.deepcopy(rows[2])
        for row in rows:
            table.remove(row)
        for level, title, page in entries:
            row = copy.deepcopy(level_one if level == 1 else level_two)
            for cell, value in zip(row.findall(W + "tc"), (title.upper() if level == 1 else title, str(page))):
                paragraph = cell.find(W + "p")
                runs = paragraph.findall(W + "r")
                for extra in list(paragraph):
                    if extra.tag not in (W + "pPr", W + "r"):
                        paragraph.remove(extra)
                for extra in runs[1:]:
                    paragraph.remove(extra)
                runs[0].find(W + "t").text = value
                for text in runs[0].findall(W + "t")[1:]:
                    runs[0].remove(text)
            table.append(row)
        body.insert(len(body) - 1, table)

    def save(self, path: str) -> None:
        import datetime
        props = self.doc.core_properties
        props.author = "Артем Вишневський"
        props.last_modified_by = "Артем Вишневський"
        props.created = props.modified = datetime.datetime.now()
        self.doc.save(path)
