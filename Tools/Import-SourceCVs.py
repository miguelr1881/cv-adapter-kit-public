#!/usr/bin/env python3
r"""
Import-SourceCVs.py
Convierte tus CVs originales (.pdf / .docx / .doc) a Markdown en CV\Sources\,
que es lo unico que el agente CV Adapter puede leer.

Los .pdf y .docx son binarios: el agente NO puede abrirlos. Este script extrae
el texto una sola vez y deja un .md por cada CV.

Si un mismo CV existe en .docx y .pdf, se prefiere el .docx (texto mas limpio,
conserva negritas y vinetas).

Uso:
    python Import-SourceCVs.py            # convierte lo que falte o este desactualizado
    python Import-SourceCVs.py --force    # regenera todo
"""

import os
import re
import sys

from cv_config import CFG

PREFERRED_ORDER = ['.docx', '.doc', '.pdf']


def _dehyphenate(text):
    """'semicon-\nductor' -> 'semiconductor'"""
    return re.sub(r'(\w)[-\u2010\u2011]\n(\w)', r'\1\2', text)


def _rejoin_wrapped_lines(text):
    """
    Los PDF cortan los parrafos a lo ancho de la columna. Une una linea con la
    siguiente cuando es claramente continuacion: la actual no termina en signo
    de cierre y la siguiente empieza en minuscula.
    """
    out = []
    for line in text.split('\n'):
        stripped = line.strip()
        if (out and out[-1] and stripped
                and not re.search(r'[.:;!?)\]]$', out[-1])
                and not out[-1].endswith('-')
                and re.match(r'^[a-záéíóúñ(]', stripped)
                and not out[-1].startswith('#')):
            out[-1] = f'{out[-1]} {stripped}'
        else:
            out.append(stripped)
    return '\n'.join(out)


def _fix_lost_spaces(text):
    """
    pdfminer suele conservar los espacios, pero algunos PDF pierden el espacio
    en el limite minuscula->mayuscula ('EngineerAt Intel'). Solo se corrige ese
    caso, que es inequivoco; nunca se parten palabras en minuscula.
    """
    return re.sub(r'(?<=[a-záéíóúñ])(?=[A-ZÁÉÍÓÚÑ][a-záéíóúñ])', ' ', text)


def _clean(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    text = text.replace('\u00a0', ' ').replace('\u2022', '-')
    text = re.sub(r'[ \t]+\n', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def from_docx(path):
    from docx import Document
    doc = Document(path)
    lines = []
    for p in doc.paragraphs:
        t = p.text.strip()
        if not t:
            lines.append('')
            continue
        style = (p.style.name or '').lower()
        if 'heading' in style:
            lines.append(f'## {t}')
        elif 'list' in style:
            lines.append(f'- {t}')
        else:
            lines.append(t)
    for table in doc.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text.strip()]
            if cells:
                lines.append(' | '.join(cells))
    return _clean('\n'.join(lines))


def from_pdf(path):
    """
    pdfminer.six conserva mucho mejor los espacios entre palabras que pypdf,
    que en CVs con kerning ajustado produce 'Corporationwith' o 'dataanalytics'.
    pypdf queda como respaldo si pdfminer falla.
    """
    text = ''
    try:
        from pdfminer.high_level import extract_text
        from pdfminer.layout import LAParams
        text = extract_text(path, laparams=LAParams(char_margin=1.5, word_margin=0.1))
    except Exception as e:
        print(f'    (pdfminer fallo: {e}; usando pypdf)')

    if not text.strip():
        from pypdf import PdfReader
        reader = PdfReader(path)
        text = '\n'.join(page.extract_text() or '' for page in reader.pages)
        text = _fix_lost_spaces(text)

    text = _dehyphenate(text)
    text = _clean(text)
    text = _rejoin_wrapped_lines(text)
    # Normaliza vinetas sueltas al estilo Markdown
    text = re.sub(r'^[\u2013\u2014\u25cf\u25aa\u00b7*\u2022]\s+', '- ', text, flags=re.M)
    return _clean(text)


EXTRACTORS = {'.docx': from_docx, '.doc': from_docx, '.pdf': from_pdf}


def pick_best_variants(folder):
    """Agrupa por nombre base y devuelve {stem: (ruta_elegida, [descartadas])}."""
    groups = {}
    for name in sorted(os.listdir(folder)):
        full = os.path.join(folder, name)
        if not os.path.isfile(full):
            continue
        stem, ext = os.path.splitext(name)
        ext = ext.lower()
        if ext not in EXTRACTORS:
            continue
        groups.setdefault(stem, []).append((ext, full))

    picked = {}
    for stem, variants in groups.items():
        variants.sort(key=lambda v: PREFERRED_ORDER.index(v[0]))
        chosen = variants[0][1]
        others = [p for _, p in variants[1:]]
        picked[stem] = (chosen, others)
    return picked


def main():
    force = '--force' in sys.argv

    if not os.path.isdir(CFG.import_dir):
        print(f'ERROR: carpeta de importacion no encontrada: {CFG.import_dir}')
        print('Ajusta "import_dir" en cv-config.json.')
        return 1

    os.makedirs(CFG.sources_dir, exist_ok=True)

    picked = pick_best_variants(CFG.import_dir)
    if not picked:
        print(f'No hay .pdf/.docx en: {CFG.import_dir}')
        return 0

    ok = skipped = failed = 0
    for stem, (src, others) in sorted(picked.items()):
        dest = os.path.join(CFG.sources_dir, f'{stem}.md')
        ext = os.path.splitext(src)[1].lower()

        if others:
            alt = ', '.join(os.path.basename(o) for o in others)
            note = f'  (se prefirio {ext} sobre: {alt})'
        else:
            note = ''

        if not force and os.path.isfile(dest) and \
                os.path.getmtime(dest) >= os.path.getmtime(src):
            print(f'  SKIP (al dia): {stem}.md')
            skipped += 1
            continue

        try:
            body = EXTRACTORS[ext](src)
        except Exception as e:
            print(f'  ERROR: {stem}{ext} -> {e}')
            failed += 1
            continue

        if not body.strip():
            print(f'  ERROR: {stem}{ext} -> sin texto extraible (PDF escaneado?)')
            failed += 1
            continue

        header = (
            f'<!-- Generado automaticamente desde {os.path.basename(src)} '
            f'por Import-SourceCVs.py. Revisa el formato antes de usarlo. -->\n\n'
        )
        with open(dest, 'w', encoding='utf-8') as f:
            f.write(header + body + '\n')

        words = len(body.split())
        print(f'  OK: {stem}.md  ({words} palabras){note}')
        ok += 1

    print(f'\nDone. {ok} convertidos, {skipped} al dia, {failed} fallidos.')
    print(f'Salida: {CFG.sources_dir}')
    if failed:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
