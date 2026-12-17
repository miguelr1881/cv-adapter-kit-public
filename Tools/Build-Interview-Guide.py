"""Build an interview study guide PDF from a Markdown file.

Write the guide as Markdown (## chapters, ### sections, > model answers, tables and
fenced code) and this script produces a PDF next to it with a cover, a table of
contents, bookmarks and page headers.

Usage:
    python Build-Interview-Guide.py "CV\\Preparacion\\Acme\\Guia-Entrevista.md" --company "Acme" --role "Backend Engineer"
    python Build-Interview-Guide.py "CV\\Preparacion\\Acme\\Resumen.md" --company "Acme" --summary

Options: --name (who it is for), --header, --date, --all-spanish, --summary and
--check-examples (compiles/runs the fenced code; needs PyYAML, pytest and, for C
blocks, ziglang). Uses the Calibri and Consolas fonts that ship with Windows.
"""

import argparse
import datetime
import html
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import markdown
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageBreak, PageTemplate, Paragraph,
    Preformatted, Spacer, Table, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


INK = colors.HexColor("#202B30")
TEAL = colors.HexColor("#116D72")
MUTED = colors.HexColor("#5D686D")
PALE = colors.HexColor("#EEF4F4")


def register_fonts():
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for name, filename in (
        ("Guide", "calibri.ttf"), ("GuideBold", "calibrib.ttf"),
        ("GuideItalic", "calibrii.ttf"), ("GuideBoldItalic", "calibriz.ttf"),
        ("GuideMono", "consola.ttf"),
    ):
        pdfmetrics.registerFont(TTFont(name, str(fonts / filename)))
    pdfmetrics.registerFontFamily(
        "Guide", normal="Guide", bold="GuideBold",
        italic="GuideItalic", boldItalic="GuideBoldItalic",
    )


def styles():
    body = ParagraphStyle(
        "Body", fontName="Guide", fontSize=10.5, leading=14.5,
        textColor=INK, spaceAfter=7, allowWidows=0, allowOrphans=0,
    )
    return {
        "body": body,
        "h2": ParagraphStyle("Chapter", parent=body, fontName="GuideBold",
                             fontSize=21, leading=25, textColor=TEAL,
                             spaceAfter=16, keepWithNext=True),
        "h3": ParagraphStyle("Section", parent=body, fontName="GuideBold",
                             fontSize=13, leading=17, spaceBefore=13,
                             spaceAfter=7, keepWithNext=True),
        "h4": ParagraphStyle("Subsection", parent=body, fontName="GuideBold",
                             fontSize=11, leading=15, spaceBefore=9,
                             keepWithNext=True),
        "quote": ParagraphStyle("Answer", parent=body, leftIndent=12,
                                rightIndent=8, borderColor=TEAL,
                                borderWidth=0.5, borderPadding=8,
                                backColor=PALE, spaceBefore=6,
                                spaceAfter=12),
        "list": ParagraphStyle("List", parent=body, leftIndent=13,
                               firstLineIndent=-10, spaceAfter=5),
        "code": ParagraphStyle("Code", fontName="GuideMono", fontSize=8,
                               leading=10.5, backColor=PALE,
                               borderPadding=7, spaceBefore=7,
                               spaceAfter=10),
        "cell": ParagraphStyle("Cell", parent=body, fontSize=9,
                               leading=12, spaceAfter=0),
    }


def inline(element):
    result = html.escape(element.text or "")
    for child in element:
        content = inline(child)
        if child.tag == "strong":
            result += f"<b>{content}</b>"
        elif child.tag == "em":
            result += f"<i>{content}</i>"
        elif child.tag == "code":
            result += f'<font name="GuideMono" size="9">{content}</font>'
        elif child.tag == "a":
            href = html.escape(child.attrib["href"], quote=True)
            result += f'<a href="{href}" color="#116D72">{content}</a>'
        elif child.tag == "br":
            result += "<br/>"
        else:
            result += content
        result += html.escape(child.tail or "")
    return result


class GuideDocument(BaseDocTemplate):
    def __init__(self, filename, company, header="", date="", candidate=""):
        self.company = company
        self.header = header
        self.date = date
        self.candidate = candidate
        super().__init__(
            str(filename), pagesize=A4, leftMargin=48, rightMargin=48,
            topMargin=52, bottomMargin=48,
            title=f"{company} | Guía de preparación para entrevista",
            author=f"Preparado para {candidate}" if candidate else "",
        )
        self.addPageTemplates(PageTemplate(
            id="guide", frames=Frame(48, 48, self.width, self.height,
                                     leftPadding=0, rightPadding=0,
                                     topPadding=0, bottomPadding=0),
            onPage=self.decorate,
        ))

    def decorate(self, canvas, document):
        canvas.saveState()
        canvas.setFillColor(MUTED)
        canvas.setFont("Guide", 8)
        if document.page > 1:
            running = " / ".join(part for part in (self.company, self.header) if part)
            canvas.drawString(48, A4[1] - 30, running)
            canvas.setStrokeColor(colors.HexColor("#CAD8D9"))
            canvas.line(48, A4[1] - 37, A4[0] - 48, A4[1] - 37)
        footer = " | ".join(part for part in (self.candidate, "Práctica personal", self.date) if part)
        canvas.drawString(48, 26, footer)
        canvas.drawRightString(A4[0] - 48, 26, str(document.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and hasattr(flowable, "chapter_key"):
            title = flowable.getPlainText()
            self.canv.bookmarkPage(flowable.chapter_key)
            self.canv.addOutlineEntry(title, flowable.chapter_key, level=0)
            self.notify("TOCEntry", (0, title, self.page, flowable.chapter_key))


def render_blocks(elements, sheet, width):
    blocks = []
    for element in elements:
        tag = element.tag
        if tag == "h1":
            continue
        if tag in ("h2", "h3", "h4"):
            if tag == "h2":
                blocks.append(PageBreak())
            heading = Paragraph(inline(element), sheet[tag])
            if tag == "h2":
                heading.chapter_key = element.attrib["id"]
            blocks.append(heading)
        elif tag == "p":
            blocks.append(Paragraph(inline(element), sheet["body"]))
        elif tag == "blockquote":
            for paragraph in element:
                blocks.append(Paragraph(inline(paragraph), sheet["quote"]))
        elif tag in ("ul", "ol"):
            for index, item in enumerate(element, 1):
                prefix = f"{index}." if tag == "ol" else "-"
                blocks.append(Paragraph(f"{prefix} {inline(item)}", sheet["list"]))
        elif tag == "pre":
            code = "".join(element.itertext()).rstrip()
            for line in code.splitlines():
                if pdfmetrics.stringWidth(line, "GuideMono", 8) > width - 16:
                    raise ValueError(f"Code line too wide: {line}")
            blocks.append(Preformatted(code, sheet["code"]))
        elif tag == "table":
            rows = []
            for row in element.findall(".//tr"):
                rows.append([Paragraph(inline(cell), sheet["cell"]) for cell in row])
            table = Table(rows, colWidths=[width / len(rows[0])] * len(rows[0]),
                          repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), PALE),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 0.7, TEAL),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#D8E0E0")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]))
            blocks.extend([table, Spacer(1, 10)])
        else:
            raise ValueError(f"Unsupported Markdown block: {tag}")
    return blocks


def check_examples(root):
    python_count = 0
    yaml_count = 0
    c_count = 0
    with tempfile.TemporaryDirectory(prefix="interview-guide-") as temporary:
        folder = Path(temporary)
        for code in root.findall(".//pre/code"):
            language = code.attrib.get("class", "")
            text = code.text or ""
            if language == "language-python":
                python_count += 1
                compile(text, f"example-{python_count}", "exec")
                (folder / f"test_example_{python_count}.py").write_text(text, encoding="utf-8")
            elif language == "language-yaml":
                import yaml

                yaml.safe_load(text)
                yaml_count += 1
            elif language == "language-c":
                c_count += 1
                source_path = folder / f"example_{c_count}.c"
                executable = folder / f"example_{c_count}.exe"
                source_path.write_text(text, encoding="utf-8")
                subprocess.run([
                    sys.executable, "-m", "ziglang", "cc", "-std=c17",
                    "-Wall", "-Wextra", "-Werror", "-pedantic", "-O1", "-UNDEBUG",
                    str(source_path), "-o", str(executable),
                ], check=True, timeout=180)
                subprocess.run([str(executable)], check=True, timeout=10)
        if python_count:
            subprocess.run([sys.executable, "-m", "pytest", "-q", str(folder)],
                           check=True, timeout=90)
    print(f"Validated {python_count} Python, {yaml_count} YAML, {c_count} C blocks.")


def main():
    parser = argparse.ArgumentParser(description="Build an interview study guide PDF from Markdown.")
    parser.add_argument("source", type=Path, help="Guide written in Markdown.")
    parser.add_argument("--company", required=True, help="Company the guide prepares for.")
    parser.add_argument("--role", default="", help="Role title shown on the cover. <br/> is allowed.")
    parser.add_argument("--name", default="", help="Who the guide is for. Shown on the cover and footer.")
    parser.add_argument("--header", default="", help="Short text for the running page header.")
    parser.add_argument("--date", default=datetime.date.today().isoformat())
    parser.add_argument("--check-examples", action="store_true")
    parser.add_argument("--all-spanish", action="store_true")
    parser.add_argument("--summary", action="store_true",
                        help="Build a compact summary without cover or contents.")
    args = parser.parse_args()
    source = args.source.read_text(encoding="utf-8")
    root = ET.fromstring("<root>" + markdown.markdown(
        source, extensions=["fenced_code", "tables", "toc"], output_format="xhtml",
    ) + "</root>")
    if args.check_examples:
        check_examples(root)
    register_fonts()
    sheet = styles()
    document = GuideDocument(args.source.with_suffix(".pdf"), args.company,
                             args.header, args.date, args.name)
    if args.summary:
        document.title = f"{args.company} | Resumen de conceptos"
        story = render_blocks(root, sheet, document.width)
        if story and isinstance(story[0], PageBreak):
            story.pop(0)
        document.multiBuild(story)
        print(f"PDF: {args.source.with_suffix('.pdf')}")
        return
    cover_title = ParagraphStyle("CoverTitle", parent=sheet["h2"], fontSize=42, leading=46)
    story = [
        Spacer(1, 85), Paragraph(html.escape(args.company), cover_title),
        Paragraph("Guía de preparación<br/>para entrevista", sheet["h2"]),
        Spacer(1, 12),
    ]
    if args.role:
        story.append(Paragraph(args.role, sheet["h3"]))
    if args.name:
        story.extend([Spacer(1, 28), Paragraph(html.escape(args.name), sheet["h3"])])
    story.extend([
        Spacer(1, 12),
        Paragraph(("Teoría, preguntas y respuestas en español.<br/>"
                   "Fundamentos desde cero, ejercicios resueltos y simulacros."
                   if args.all_spanish else
                   "Teoría en español. Respuestas modelo en inglés.<br/>"
                   "Ejercicios resueltos, casos prácticos y simulacros."), sheet["body"]),
        Spacer(1, 35),
        Paragraph("Material independiente de preparación. No es un documento de "
                  f"{html.escape(args.company)} ni contiene preguntas confirmadas "
                  "de su proceso de selección.", sheet["quote"]),
        PageBreak(), Paragraph("Índice", sheet["h2"]),
    ])
    contents = TableOfContents()
    contents.levelStyles = [ParagraphStyle(
        "Contents", parent=sheet["body"], fontSize=10.5, leading=15,
        spaceBefore=6, rightIndent=20,
    )]
    story.append(contents)
    story.extend(render_blocks(root, sheet, document.width))
    document.multiBuild(story)
    print(f"PDF: {args.source.with_suffix('.pdf')}")


if __name__ == "__main__":
    main()