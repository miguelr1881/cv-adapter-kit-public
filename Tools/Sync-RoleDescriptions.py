#!/usr/bin/env python3
r"""
Sync-RoleDescriptions.py
Copia cada descripcion de puesto desde Roles\ hacia la carpeta de salida del CV
adaptado, como 'Role Description.md', para tener la oferta original al lado del CV.

Las rutas salen de cv-config.json.

Uso:
    python Sync-RoleDescriptions.py
"""

import os
import re
import sys

from cv_config import CFG


def split_company_role(filename):
    """'Senior Data Engineer - Accenture.txt' -> ('Accenture', 'Senior Data Engineer')"""
    stem = os.path.splitext(filename)[0]
    parts = stem.split(' - ')
    if len(parts) < 2:
        return None, stem
    return parts[-1].strip(), ' - '.join(parts[:-1]).strip()


def read_role_text(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    if path.lower().endswith(('.html', '.htm')):
        text = re.sub(r'(?is)<(script|style).*?</\1>', '', text)
        text = re.sub(r'(?s)<[^>]+>', '', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def main():
    if not os.path.isdir(CFG.roles_dir):
        print(f'ERROR: carpeta de roles no encontrada: {CFG.roles_dir}')
        return 1

    role_files = sorted(
        f for f in os.listdir(CFG.roles_dir)
        if os.path.isfile(os.path.join(CFG.roles_dir, f))
    )
    if not role_files:
        print(f'No hay archivos de roles en: {CFG.roles_dir}')
        return 0

    written = skipped = 0
    for name in role_files:
        company, role = split_company_role(name)
        if not company:
            print(f'  SKIP (nombre sin " - "): {name}')
            skipped += 1
            continue

        dest_dir = os.path.join(CFG.output_dir, company, role)
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, 'Role Description.md')

        body = read_role_text(os.path.join(CFG.roles_dir, name))
        with open(dest, 'w', encoding='utf-8') as f:
            f.write(f'# {role}\n\n**{company}**\n\n---\n\n{body}\n')

        print(f'  OK: {company}\\{role}')
        written += 1

    print(f'\nDone. {written} escritos, {skipped} omitidos.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
