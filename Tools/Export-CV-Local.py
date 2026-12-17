"""Export one CV through the existing DOCX converter and a local PDF renderer.

Use it when Microsoft Word is not installed or its PDF export hangs. It writes the
.docx and the .pdf next to the source .md, named from "docx_output_name" in
cv-config.json, and refuses to deliver a PDF that fails validation.

Usage:
    python Export-CV-Local.py path\\to\\cv.md
    python Export-CV-Local.py path\\to\\cv.md --template path\\to\\reference.docx

The PDF is rendered in Cambria, so it needs the fonts that ship with Windows.
"""

import argparse
import html
import json
import os
from pathlib import Path
import runpy
import tempfile

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.run import Run
import pymupdf
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer, Table, TableStyle

from cv_config import CFG


def run_markup(run, text=None):
    value = run.text if text is None else text
    name = 'Cambria'
    if run.bold and run.italic:
        name += '-BoldItalic'
    elif run.bold:
        name += '-Bold'
    elif run.italic:
        name += '-Italic'
    size = run.font.size.pt if run.font.size else 11
    color = str(run.font.color.rgb) if run.font.color.rgb else '000000'
    return f'<font name="{name}" size="{size}" color="#{color}">{html.escape(value)}</font>'


def paragraph_markup(paragraph):
    segments = []
    for child in paragraph._p:
        if child.tag == qn('w:r'):
            segments.append(run_markup(Run(child, paragraph)))
        elif child.tag == qn('w:hyperlink'):
            target = paragraph.part.rels[child.get(qn('r:id'))].target_ref
            label = ''.join(run_markup(Run(element, paragraph)) for element in child.findall(qn('w:r')))
            segments.append(f'<link href="{html.escape(target, quote=True)}"><u>{label}</u></link>')
    return ''.join(segments)


class RuledParagraph(Paragraph):
    def draw(self):
        super().draw()
        self.canv.setStrokeColor(colors.HexColor('#1F3964'))
        self.canv.setLineWidth(0.6)
        self.canv.line(0, -1, self.width, -1)


def export(source, template):
    tools = Path(__file__).resolve().parent
    config = json.loads((tools / 'cv-config.json').read_text(encoding='utf-8'))
    # '**' means Markdown reached the PDF unprocessed. The rest is the user's own list.
    forbidden = ['**'] + [str(term) for term in config.get('forbidden_terms', []) if str(term).strip()]
    work = Path(tempfile.mkdtemp(prefix='cv-export-'))
    docx_path = work / CFG.docx_output_name
    pdf_path = docx_path.with_suffix('.pdf')
    converter = runpy.run_path(str(tools / 'Convert-CVToDocx-Formatted.py'))
    converter['convert'](str(source), str(template) if template else None, str(docx_path))
    document = Document(docx_path)
    document.styles['Normal'].font.name = 'Cambria'
    document.styles['Normal'].font.size = Pt(11)
    for paragraph in document.paragraphs:
        paragraph.paragraph_format.widow_control = True
        if '\t' in paragraph.text or paragraph._p.xpath('./w:pPr/w:pBdr'):
            paragraph.paragraph_format.keep_with_next = True
        for run in paragraph.runs:
            if run.text.startswith('| '):
                run.text = ' ' + run.text
    document.save(docx_path)

    # The first paragraph is the name line; the contact links must survive into the PDF.
    person = next((p.text.strip() for p in document.paragraphs if p.text.strip()), source.stem)
    expected_links = set()
    for paragraph in document.paragraphs:
        for link in paragraph._p.findall(qn('w:hyperlink')):
            expected_links.add(paragraph.part.rels[link.get(qn('r:id'))].target_ref)

    fonts = {'Cambria': 'cambria.ttc', 'Cambria-Bold': 'cambriab.ttf',
             'Cambria-Italic': 'cambriai.ttf', 'Cambria-BoldItalic': 'cambriaz.ttf'}
    font_dir = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
    for name, filename in fonts.items():
        if not (font_dir / filename).is_file():
            raise FileNotFoundError(f'Cambria font not found: {font_dir / filename}. This exporter needs the Windows fonts.')
        pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))
    pdfmetrics.registerFontFamily('Cambria', normal='Cambria', bold='Cambria-Bold', italic='Cambria-Italic', boldItalic='Cambria-BoldItalic')
    section = document.sections[0]
    page_width, page_height = section.page_width.pt, section.page_height.pt
    left, right = section.left_margin.pt, section.right_margin.pt
    top, bottom = section.top_margin.pt, section.bottom_margin.pt
    width = page_width - left - right
    story = []
    for index, paragraph in enumerate(document.paragraphs):
        markup = paragraph_markup(paragraph)
        if not markup:
            story.append(Spacer(1, 11))
            continue
        formatting = paragraph.paragraph_format
        sizes = [run.font.size.pt if run.font.size else 11 for run in paragraph.runs]
        ruled = bool(paragraph._p.xpath('./w:pPr/w:pBdr'))
        bullet = paragraph.style.name == 'List Bullet'
        style = ParagraphStyle(
            f'paragraph-{index}', fontName='Cambria', fontSize=10,
            leading=max(sizes, default=9) * 1.2,
            alignment={0: 0, 1: 1, 2: 2, 3: 4}.get(paragraph.alignment, 0),
            spaceBefore=formatting.space_before.pt if formatting.space_before else 0,
            spaceAfter=formatting.space_after.pt if formatting.space_after else 0,
            leftIndent=18 if bullet else (formatting.left_indent.pt if formatting.left_indent else 0),
            bulletIndent=0, bulletFontName='Cambria', bulletFontSize=10,
            keepWithNext=ruled or '\t' in paragraph.text,
            allowWidows=0, allowOrphans=0,
        )
        if '\t' in paragraph.text:
            head_parts, date_parts = [], []
            date_seen = False
            for run in paragraph.runs:
                if '\t' in run.text:
                    before, after = run.text.split('\t', 1)
                    if before:
                        head_parts.append(run_markup(run, before))
                    date_seen = True
                    date_parts.append(run_markup(run, after))
                else:
                    (date_parts if date_seen else head_parts).append(run_markup(run))
            date_text = paragraph.text.split('\t', 1)[1]
            date_width = pdfmetrics.stringWidth(date_text, 'Cambria-Bold', 9.5) + 10
            cell_style = ParagraphStyle(f'cell-{index}', parent=style, spaceBefore=0, spaceAfter=0, keepWithNext=False)
            date_style = ParagraphStyle(f'date-{index}', parent=cell_style, alignment=2)
            table = Table([[Paragraph(''.join(head_parts), cell_style), Paragraph(''.join(date_parts), date_style)]], colWidths=[width-date_width, date_width])
            table.setStyle(TableStyle([
                ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0),
                ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            table.spaceBefore, table.spaceAfter, table.keepWithNext = style.spaceBefore, style.spaceAfter, True
            story.append(table)
        else:
            paragraph_type = RuledParagraph if ruled else Paragraph
            story.append(paragraph_type(markup, style, bulletText='\u2022' if bullet else None))
    output = BaseDocTemplate(str(pdf_path), pagesize=(page_width, page_height), title=f'{person} - {source.stem}', author=person)
    output.addPageTemplates(PageTemplate(id='CV', frames=[Frame(left, bottom, width, page_height-top-bottom, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]))
    output.build(story)
    with pymupdf.open(pdf_path) as pdf:
        for index, page in enumerate(pdf):
            image = work / f'page-{index + 1}.png'
            page.get_pixmap(matrix=pymupdf.Matrix(1.6, 1.6)).save(image)
            print('Image:', image)
        if len(pdf) > CFG.max_pages:
            raise ValueError(f'{len(pdf)} pages (limit {CFG.max_pages}): shorten content, not fonts or margins.')
        text = '\n'.join(page.get_text() for page in pdf)
        normalized = ' '.join(text.split())
        for paragraph in document.paragraphs:
            expected = ' '.join(paragraph.text.split())
            if expected and expected not in normalized:
                raise ValueError(f'PDF text mismatch: {expected}')
        spans = [span for page in pdf for block in page.get_text('dict')['blocks'] if 'lines' in block for line in block['lines'] for span in line['spans'] if span['text'].strip()]
        if not all('Cambria' in span['font'] and span['size'] >= 8.99 for span in spans):
            raise ValueError('Unexpected PDF typography.')
        if not all(span['bbox'][0] >= left - 0.5 and span['bbox'][2] <= page_width - right + 0.5 and span['bbox'][1] >= top - 0.5 and span['bbox'][3] <= page_height - bottom + 0.5 for span in spans):
            raise ValueError('Text exceeds template margins.')
        def same(uri):
            return uri.strip().rstrip('/').lower()

        links = {same(link.get('uri', '')) for page in pdf for link in page.get_links()}
        missing = sorted(uri for uri in expected_links if same(uri) not in links)
        if missing:
            raise ValueError(f'Missing contact links: {", ".join(missing)}')
        leaked = [term for term in forbidden if term.lower() in text.lower()]
        if leaked:
            raise ValueError(f'Forbidden terms or unprocessed markup in PDF: {", ".join(leaked)}')
        print(f'PASS: {len(pdf)} page(s), complete text, Cambria, margins and {len(expected_links)} contact link(s).')
    docx_path.replace(source.parent / docx_path.name)
    pdf_path.replace(source.parent / pdf_path.name)
    print('DOCX:', source.parent / docx_path.name)
    print('PDF:', source.parent / pdf_path.name)
    print('Word pagination has not been verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='Adapted CV in Markdown.')
    parser.add_argument('--template', type=Path, default=None,
                        help='Reference .docx. Defaults to "docx_template" in cv-config.json.')
    arguments = parser.parse_args()
    template = arguments.template or (Path(CFG.docx_template) if CFG.docx_template else None)
    if template and not template.is_file():
        print(f'AVISO: plantilla .docx no encontrada: {template}. Se usara el formato por defecto.')
        template = None
    export(arguments.source.resolve(), template.resolve() if template else None)