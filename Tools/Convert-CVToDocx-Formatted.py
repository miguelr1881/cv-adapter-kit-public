#!/usr/bin/env python3
"""
Convert-CVToDocx-Formatted.py
Converts adapted CV .md files to .docx with formatting that exactly matches
the original template (typography, colors, sizes, alignment).

Usage:
    python Convert-CVToDocx-Formatted.py                    # converts all *.md under CVs\\
    python Convert-CVToDocx-Formatted.py path\\to\\cv.md   # converts a single file

Also exports each .docx to .pdf using Word (set "export_pdf": false in
cv-config.json to disable) and reports the page count so you can tell at a
glance whether the CV still fits on one page.
"""

import os
import re
import glob
import sys
from docx import Document
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from cv_config import CFG

# ── Configuration (from cv-config.json) ───────────────────────────────────
TEMPLATE = CFG.docx_template
CVS_ROOT = CFG.output_dir
OUT_NAME = CFG.docx_output_name
EXPORT_PDF = CFG.export_pdf
MAX_PAGES = CFG.max_pages

# Word COM constants
_WD_FORMAT_PDF = 17
_WD_STAT_PAGES = 2

# ── Colors (exact values from template) ───────────────────────────────────────
BLUE  = RGBColor(0x1F, 0x39, 0x64)   # names, section headers, bold labels
GRAY  = RGBColor(0x44, 0x44, 0x44)   # tagline, secondary / secondary text
BLACK = RGBColor(0x00, 0x00, 0x00)   # body text, bullet points


# ══ XML helpers ════════════════════════════════════════════════════════════════

def _spacing(pPr, before=None, after=None, line=None):
    el = OxmlElement('w:spacing')
    if before is not None: el.set(qn('w:before'), str(before))
    if after  is not None: el.set(qn('w:after'),  str(after))
    if line   is not None:
        el.set(qn('w:line'),     str(line))
        el.set(qn('w:lineRule'), 'auto')
    pPr.append(el)


def _indent(pPr, left):
    el = OxmlElement('w:ind')
    el.set(qn('w:left'), str(left))
    pPr.append(el)


def _align(pPr, val):
    el = OxmlElement('w:jc')
    el.set(qn('w:val'), val)
    pPr.append(el)


def _run(para, text, bold=False, italic=False, color=None, pt=None):
    """Add a single run with formatting."""
    if not text:
        return
    r = para.add_run(text)
    if bold:   r.font.bold      = True
    if italic: r.font.italic    = True
    if color:  r.font.color.rgb = color
    if pt:     r.font.size      = Pt(pt)
    return r


def _runs_inline(para, text, color=BLACK, pt=None, bold_color=None):
    """
    Parse **bold** and *italic* inline markdown markers and add as runs.
    Bold inherits bold_color (defaults to same as color).
    """
    bold_color = bold_color if bold_color is not None else color
    parts = re.split(r'(\*\*[^*]+\*\*|\*[^*]+\*)', text)
    for part in parts:
        if not part:
            continue
        if part.startswith('**') and part.endswith('**'):
            _run(para, part[2:-2], bold=True,   color=bold_color, pt=pt)
        elif part.startswith('*') and part.endswith('*'):
            _run(para, part[1:-1], italic=True, color=GRAY,       pt=pt)
        else:
            _run(para, part,                    color=color,      pt=pt)


# ══ Paragraph builders (one per template paragraph type) ══════════════════════

def p_name(doc, text):
    """Name — 18pt, bold, dark-blue, centered, after=40"""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=40)
    _align(pPr, 'center')
    _run(p, text, bold=True, color=BLUE, pt=18)


def p_tagline(doc, text):
    """Role tagline — default size, gray, centered, after=40"""
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text).strip()
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=40)
    _align(pPr, 'center')
    _run(p, text, color=GRAY)


def p_contact(doc, text):
    """Contact line — 9pt, gray, centered, after=40"""
    # Strip markdown hyperlinks: [label](url) → label
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text).strip()
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=40)
    _align(pPr, 'center')
    _run(p, text, color=GRAY, pt=9)


def p_empty(doc):
    """Empty separator paragraph."""
    doc.add_paragraph()


def p_section(doc, text):
    """Section header — bold, dark-blue, before=120/after=40/line=240"""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, before=120, after=40, line=240)
    _run(p, text.upper(), bold=True, color=BLUE)


def p_body(doc, text):
    """Body paragraph — 10pt, black, justified, after=60; supports **inline bold**"""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=60)
    _align(pPr, 'both')
    # Paragraph-level rPr sz so size cascades (matches template para[5])
    pRpr = OxmlElement('w:rPr')
    for tag, val in [('w:sz', '20'), ('w:szCs', '20')]:
        el = OxmlElement(tag)
        el.set(qn('w:val'), val)
        pRpr.append(el)
    pPr.append(pRpr)
    _runs_inline(p, text, color=BLACK, pt=10)


def p_subsection(doc, text):
    """
    Job title / Project name line.
    Format: bold-blue 10.5pt  +  gray 10pt (everything after first ' | ')
    Matches template para[19] and para[28].
    """
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text).strip()
    parts = text.split(' | ', 1)
    bold_txt = parts[0].strip()
    gray_txt = (' | ' + parts[1].strip()) if len(parts) > 1 else ''
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, before=60, after=20)
    _run(p, bold_txt, bold=True, color=BLUE, pt=10.5)
    if gray_txt:
        _run(p, gray_txt, color=GRAY, pt=10)


def p_skill(doc, text):
    """
    Skill line: **Category:** values
    → indented 216 twips, bold-blue label 10pt + black values 10pt.
    Matches template para[11-16].
    """
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=20)
    _indent(pPr, 216)
    m = re.match(r'\*\*(.+?)\*\*:?\s*(.*)', text)
    if m:
        label  = m.group(1).rstrip(':') + ': '
        values = m.group(2).strip()
        _run(p, label,  bold=True, color=BLUE,  pt=10)
        _run(p, values,            color=BLACK, pt=10)
    else:
        _run(p, text, color=BLACK, pt=10)


def p_bullet(doc, text):
    """
    Bullet point — List Bullet style, 10pt, black, justified, after=20.
    Supports **inline bold** (renders as bold-black).
    Matches template para[20-25] and para[29-31].
    """
    text = re.sub(r'^[-*•]\s+', '', text).strip()
    p = doc.add_paragraph(style='List Bullet')
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=20)
    _align(pPr, 'both')
    _runs_inline(p, text, color=BLACK, pt=10, bold_color=BLACK)


def p_edu_degree(doc, text):
    """
    Education degree line: **Degree** | Institution | Date
    Same format as p_subsection.  Matches template para[8].
    """
    m = re.match(r'\*\*(.+?)\*\*(.*)', text.strip())
    if m:
        bold_txt = m.group(1).strip()
        gray_txt = m.group(2).strip()
        p = doc.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        _spacing(pPr, before=60, after=20)
        _run(p, bold_txt, bold=True, color=BLUE, pt=10.5)
        if gray_txt:
            _run(p, gray_txt, color=GRAY, pt=10)
    else:
        p_body(doc, text)


def p_coursework(doc, text):
    """*Coursework line* → italic, gray, 9pt"""
    text = re.sub(r'^\*(.+)\*$', r'\1', text.strip())
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=20)
    _run(p, text, italic=True, color=GRAY, pt=9)


# ══ Markdown → Document ════════════════════════════════════════════════════════

def convert(md_path, template_path, out_path):
    """Parse a markdown CV and write a .docx matching the template exactly."""
    with open(md_path, encoding='utf-8') as f:
        lines = f.read().splitlines()

    # Start from the template — inherits all styles, page layout, themes, List Bullet def
    doc = Document(template_path)

    # Clear body content while preserving section properties (page size/margins)
    body = doc.element.body
    for child in list(body):
        if child.tag != qn('w:sectPr'):
            body.remove(child)

    state   = 'header'   # 'header' → 'body'
    section = None
    i = 0

    while i < len(lines):
        s = lines[i].strip()
        i += 1

        # Skip blank lines and horizontal rules everywhere
        if not s or s == '---':
            continue

        # ── Header phase: Name → Tagline → Contact ──────────────────────────
        if state == 'header':
            if s.startswith('# '):
                p_name(doc, s[2:].strip())
                # Grab tagline (next **bold** line) and contact line
                tagline = contact = None
                while i < len(lines):
                    nxt = lines[i].strip()
                    i += 1
                    if not nxt or nxt == '---':
                        continue
                    if tagline is None and nxt.startswith('**') and not nxt.startswith('## '):
                        tagline = nxt
                    elif contact is None:
                        contact = nxt
                        break
                if tagline: p_tagline(doc, tagline)
                if contact: p_contact(doc, contact)
                p_empty(doc)
                state = 'body'
            continue

        # ── Body phase ───────────────────────────────────────────────────────

        # Section header: ## Section Title
        if s.startswith('## '):
            section = s[3:].strip().upper()
            p_section(doc, section)

        # Sub-section: ### Job Title | Company | Date
        elif s.startswith('### '):
            p_subsection(doc, s[4:].strip())

        # Bullet point
        elif s.startswith('- ') or s.startswith('* '):
            p_bullet(doc, s)

        # Skills section: **Category:** values
        elif section in ('TECHNICAL SKILLS', 'SKILLS') and s.startswith('**'):
            p_skill(doc, s)

        # Education section
        elif section == 'EDUCATION':
            if s.startswith('**'):
                p_edu_degree(doc, s)
            elif s.startswith('*'):
                p_coursework(doc, s)
            else:
                p_body(doc, s)

        # Regular body text (Professional Summary, etc.)
        else:
            p_body(doc, s)

    doc.save(out_path)


# ══ PDF export ═════════════════════════════════════════════════════════════════════

def export_pdfs(docx_paths):
    """
    Export each .docx to .pdf next to it, using the installed Word.
    Opens Word once for the whole batch. Returns {docx_path: page_count}.
    Never raises: if Word or pywin32 is missing, warns and returns {}.
    """
    if not docx_paths:
        return {}

    try:
        import pythoncom
        import win32com.client as win32
    except ImportError:
        print('\nPDF omitido: falta pywin32. Instalalo con:  pip install pywin32')
        return {}

    pages = {}
    pythoncom.CoInitialize()
    word = None
    try:
        word = win32.Dispatch('Word.Application')
        word.Visible = False
        word.DisplayAlerts = False

        for dp in docx_paths:
            pdf_path = os.path.splitext(dp)[0] + '.pdf'
            doc = None
            try:
                doc = word.Documents.Open(os.path.abspath(dp), ReadOnly=True)
                doc.SaveAs(os.path.abspath(pdf_path), FileFormat=_WD_FORMAT_PDF)
                pages[dp] = int(doc.ComputeStatistics(_WD_STAT_PAGES))
            except Exception as e:
                print(f'  ERROR PDF ({os.path.basename(dp)}): {e}')
            finally:
                if doc is not None:
                    try:
                        doc.Close(False)
                    except Exception:
                        pass
    except Exception as e:
        print(f'\nPDF omitido: no se pudo abrir Word ({e})')
    finally:
        if word is not None:
            try:
                word.Quit()
            except Exception:
                pass
        pythoncom.CoUninitialize()

    return pages


def _report_pages(pages):
    """Print page counts and flag anything over the configured budget."""
    if not pages:
        return
    over = []
    print()
    for dp, n in pages.items():
        label = os.path.basename(os.path.dirname(dp))
        flag = '' if n <= MAX_PAGES else f'  <-- se pasa de {MAX_PAGES} pagina(s), recorta contenido'
        print(f'  PDF: {label} -> {n} pagina(s){flag}')
        if n > MAX_PAGES:
            over.append(label)
    if over:
        print(f'\nAVISO: {len(over)} CV(s) exceden {MAX_PAGES} pagina(s): ' + ', '.join(over))


# ══ Entry point ════════════════════════════════════════════════════════════════

def main():
    # An empty or missing template is not fatal: python-docx falls back to its
    # default document when handed None.
    template = TEMPLATE if TEMPLATE and os.path.isfile(TEMPLATE) else None
    if TEMPLATE and template is None:
        print(f'AVISO: plantilla .docx no encontrada: {TEMPLATE}')
        print('Se usara el formato por defecto. Corrige "docx_template" en cv-config.json.')

    # Single-file mode
    if len(sys.argv) > 1:
        md_file = os.path.abspath(sys.argv[1])
        out = os.path.join(os.path.dirname(md_file), OUT_NAME)
        print(f'Converting: {md_file}')
        convert(md_file, template, out)
        print('Done.')
        if EXPORT_PDF:
            _report_pages(export_pdfs([out]))
        return 0

    # Batch mode: all *.md files under CVs root (skip Role Description.md)
    pattern  = os.path.join(CVS_ROOT, '**', '*.md')
    md_files = sorted(
        f for f in glob.glob(pattern, recursive=True)
        if os.path.basename(f) != 'Role Description.md'
    )
    if not md_files:
        print(f'No .md files found under: {CVS_ROOT}')
        return 0

    ok = fail = 0
    generated = []
    for md in md_files:
        rel = os.path.relpath(md, CVS_ROOT)
        out = os.path.join(os.path.dirname(md), OUT_NAME)
        print(f'Converting: {rel}')
        try:
            convert(md, template, out)
            generated.append(out)
            ok += 1
        except Exception as e:
            print(f'  ERROR: {e}')
            import traceback; traceback.print_exc()
            fail += 1

    print(f'\nDone. {ok} converted, {fail} failed.')

    if EXPORT_PDF:
        _report_pages(export_pdfs(generated))

    return 0


if __name__ == '__main__':
    sys.exit(main())
