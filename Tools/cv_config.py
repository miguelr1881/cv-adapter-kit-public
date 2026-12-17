"""
cv_config.py
Carga cv-config.json y resuelve todas las rutas a absolutas.

Uso:
    from cv_config import CFG
    CFG.cv_root, CFG.original_cv, CFG.roles_dir, CFG.output_dir,
    CFG.docx_template, CFG.docx_output_name, CFG.export_pdf, CFG.max_pages
"""

import json
import os
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_CONFIG_PATH = os.path.join(_HERE, 'cv-config.json')

_DEFAULTS = {
    'cv_root': '../../CV',
    'import_dir': '../../Templates',
    'sources_dir': 'Sources',
    'original_cv': 'my-cv.md',
    'roles_dir': 'Roles',
    'output_dir': 'CVs',
    'docx_template': 'Templates/cv-template.docx',
    'docx_output_name': 'CV.docx',
    'export_pdf': True,
    'max_pages': 1,
}


def _expand(path):
    return os.path.expandvars(os.path.expanduser(path))


def _resolve(path, base):
    path = _expand(path)
    if not os.path.isabs(path):
        path = os.path.join(base, path)
    return os.path.normpath(path)


def load(config_path=_CONFIG_PATH):
    data = dict(_DEFAULTS)
    if os.path.isfile(config_path):
        with open(config_path, encoding='utf-8') as f:
            data.update({k: v for k, v in json.load(f).items()
                         if not k.startswith('_')})

    base = os.path.dirname(os.path.abspath(config_path))
    cv_root = _resolve(data['cv_root'], base)

    return SimpleNamespace(
        cv_root=cv_root,
        import_dir=_resolve(data['import_dir'], cv_root),
        sources_dir=_resolve(data['sources_dir'], cv_root),
        original_cv=_resolve(data['original_cv'], cv_root),
        roles_dir=_resolve(data['roles_dir'], cv_root),
        output_dir=_resolve(data['output_dir'], cv_root),
        # Empty means "no template" -> the converter falls back to Word's default format.
        docx_template=(_resolve(data['docx_template'], cv_root)
                       if data['docx_template'] else ''),
        docx_output_name=data['docx_output_name'],
        export_pdf=bool(data['export_pdf']),
        max_pages=int(data['max_pages']),
    )


CFG = load()


# Every folder of the kit ships a LEEME.md. It is documentation, never a CV.
_KIT_DOCS = ('leeme.md', 'readme.md')


def is_kit_doc(path):
    return os.path.basename(path).lower() in _KIT_DOCS


if __name__ == '__main__':
    for k, v in vars(CFG).items():
        print(f'{k:20} = {v}')
