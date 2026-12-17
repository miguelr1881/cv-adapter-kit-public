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
from docx.shared import Pt, RGBColor, Inches
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from cv_config import CFG, is_kit_doc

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


def _bottom_border(pPr, color='1F3964', size=6):
    """Harvard-style horizontal rule under a section header."""
    borders = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), str(size))
    bottom.set(qn('w:space'), '2')
    bottom.set(qn('w:color'), color)
    borders.append(bottom)
    pPr.append(borders)


def _right_tab(pPr, twips):
    """Right-aligned tab stop at the page's right margin, for Harvard date columns."""
    tabs = OxmlElement('w:tabs')
    tab = OxmlElement('w:tab')
    tab.set(qn('w:val'), 'right')
    tab.set(qn('w:pos'), str(twips))
    tabs.append(tab)
    pPr.append(tabs)


def _content_width_twips(doc):
    sec = doc.sections[0]
    return int(sec.page_width.twips - sec.left_margin.twips - sec.right_margin.twips)


_DATE_RE = re.compile(
    r'^\s*(?:'
    r'(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*\d{4}'
    r'|\d{4}'
    r'|Present|Expected.*|In progress.*'
    r')'
    r'(?:\s*[-\u2013\u2014]\s*(?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s*\d{4}|\d{4}|Present|Expected \d{4}))?\s*$',
    re.IGNORECASE)


def _split_trailing_date(text):
    """'Title | Company | Jan 2020 - Present' -> ('Title | Company', 'Jan 2020 - Present')"""
    parts = [p.strip() for p in text.split(' | ')]
    if len(parts) > 1 and _DATE_RE.match(parts[-1]):
        return ' | '.join(parts[:-1]), parts[-1]
    return text.strip(), ''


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


def _hyperlink(para, text, url, color=BLUE, pt=None):
    """
    Add a real clickable hyperlink run. python-docx has no API for this, so the
    relationship and the w:hyperlink wrapper are built by hand.
    """
    r_id = para.part.relate_to(
        url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), r_id)

    run = OxmlElement('w:r')
    rPr = OxmlElement('w:rPr')

    c = OxmlElement('w:color')
    c.set(qn('w:val'), str(color))
    rPr.append(c)

    u = OxmlElement('w:u')
    u.set(qn('w:val'), 'single')
    rPr.append(u)

    if pt:
        half_points = str(int(pt * 2))
        for tag in ('w:sz', 'w:szCs'):
            sz = OxmlElement(tag)
            sz.set(qn('w:val'), half_points)
            rPr.append(sz)

    run.append(rPr)
    t = OxmlElement('w:t')
    t.set(qn('xml:space'), 'preserve')
    t.text = text
    run.append(t)
    link.append(run)
    para._p.append(link)


def _url_for(token):
    """Infer the target URL for a contact-line token, or None if it is not a link."""
    token = token.strip()
    if not token:
        return None
    if re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', token):
        return f'mailto:{token}'
    if re.match(r'^(https?://|www\.)', token, re.IGNORECASE):
        return token if token.lower().startswith('http') else f'https://{token}'
    if re.match(r'^(linkedin\.com|github\.com)/', token, re.IGNORECASE):
        return f'https://{token}'
    return None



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
    """
    Contact line — 9pt, gray, centered, after=40.
    Email, LinkedIn and any URL become real clickable hyperlinks.
    """
    # Explicit markdown links: [label](url)
    explicit = {}
    def _stash(m):
        key = f'\x00{len(explicit)}\x00'
        explicit[key] = (m.group(1), m.group(2))
        return key
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', _stash, text).strip()

    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, after=40)
    _align(pPr, 'center')

    tokens = text.split('|')
    for idx, token in enumerate(tokens):
        if idx:
            _run(p, ' | ', color=GRAY, pt=9)
        token = token.strip()
        if token in explicit:
            label, url = explicit[token]
            _hyperlink(p, label, url, pt=9)
            continue
        url = _url_for(token)
        if url:
            _hyperlink(p, token, url, pt=9)
        else:
            _run(p, token, color=GRAY, pt=9)


def p_empty(doc):
    """Empty separator paragraph."""
    doc.add_paragraph()


def p_section(doc, text):
    """Section header — bold, dark-blue, letter-spaced, with a Harvard-style rule under it."""
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, before=140, after=60, line=240)
    _bottom_border(pPr)
    r = _run(p, text.upper(), bold=True, color=BLUE)
    # Slight letter spacing reads as small-caps section titles do on the Harvard sheet.
    rPr = r._element.get_or_add_rPr()
    sp = OxmlElement('w:spacing')
    sp.set(qn('w:val'), '16')
    rPr.append(sp)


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
    Job title / Project name line, Harvard style.
    Format: bold-blue title + gray employer, with the date pushed to the right margin.
    """
    text = re.sub(r'\*\*(.+?)\*\*', r'\1', text).strip()
    head, date = _split_trailing_date(text)
    parts = head.split(' | ', 1)
    bold_txt = parts[0].strip()
    gray_txt = (' | ' + parts[1].strip()) if len(parts) > 1 else ''
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr()
    _spacing(pPr, before=80, after=20)
    if date:
        _right_tab(pPr, _content_width_twips(doc))
    _run(p, bold_txt, bold=True, color=BLUE, pt=10.5)
    if gray_txt:
        _run(p, gray_txt, color=GRAY, pt=10)
    if date:
        _run(p, '\t' + date, bold=True, color=GRAY, pt=9.5)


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
    Same Harvard treatment as p_subsection: date pinned to the right margin.
    """
    m = re.match(r'\*\*(.+?)\*\*(.*)', text.strip())
    if m:
        bold_txt = m.group(1).strip()
        rest, date = _split_trailing_date(m.group(2).strip())
        p = doc.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        _spacing(pPr, before=80, after=20)
        if date:
            _right_tab(pPr, _content_width_twips(doc))
        _run(p, bold_txt, bold=True, color=BLUE, pt=10.5)
        if rest:
            _run(p, rest, color=GRAY, pt=10)
        if date:
            _run(p, '\t' + date, bold=True, color=GRAY, pt=9.5)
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

    # Without a user template, Word's defaults (1.25" side margins) waste a third of
    # the width and push a one-page CV onto two. Use compact CV margins instead.
    if template_path is None:
        for sec in doc.sections:
            sec.top_margin = sec.bottom_margin = Inches(0.5)
            sec.left_margin = sec.right_margin = Inches(0.6)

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

    # Batch mode: all *.md files under CVs root, except the copy of the posting
    # (Role Description.md) and the kit's own documentation (LEEME.md)
    pattern  = os.path.join(CVS_ROOT, '**', '*.md')
    md_files = sorted(
        f for f in glob.glob(pattern, recursive=True)
        if os.path.basename(f) != 'Role Description.md' and not is_kit_doc(f)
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
