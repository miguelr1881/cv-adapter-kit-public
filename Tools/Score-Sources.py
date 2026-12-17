#!/usr/bin/env python3
r"""
Score-Sources.py
Puntua cada CV de CV\Sources\ contra una oferta y dice cual es el mejor punto de
partida, que palabras clave cubre cada uno y cuales no cubre ninguno.

Sirve para que la eleccion del CV base sea objetiva y reproducible, en vez de
"a ojo". Las palabras que no cubre NINGUN CV son tus huecos reales frente a la
oferta: no se deben inventar, se reportan.

Uso:
    python Score-Sources.py "..\..\CV\Roles\Senior Data Engineer - Empresa Ejemplo.txt"
    python Score-Sources.py <ruta_oferta> --json

    # Evaluar un CV YA GENERADO contra la oferta (segundo argumento):
    python Score-Sources.py <ruta_oferta> <ruta_cv.md>
"""

import json
import os
import re
import sys
from collections import Counter

from cv_config import CFG, is_kit_doc

# Palabras vacias ES/EN + ruido tipico de ofertas de empleo.
STOPWORDS = set("""
a al algo algunas algunos ante antes como con contra cual cuando de del desde donde dos el
ella ellas ellos en entre era erais eran es esa esas ese eso esos esta estas este esto estos
ha hace hacer han hasta la las le les lo los mas me mi mis mucho muy nada ni no nos nosotros
o os otra otro para pero poco por porque que quien se sea ser si sin sobre solo son su sus
tambien te tener tiene todo todos tu tus un una uno unos y ya
about above after all also an and any are as at be because been being between both but by
can could did do does doing during each few for from further had has have having he her here
hers him his how i if in into is it its itself just me more most my no nor not of off on once
only or other our ours out over own same she should so some such than that the their them
then there these they this those through to too under until up very was we were what when
where which while who whom why will with you your yours
ability able across additional applicants apply background based benefits candidate
candidates career company culture description detail details diverse employer employment
environment equal experience experiences following full gender good great group help hire
identity including inclusive job join knowledge level like look looking make management many
member metrics minimum must need needs new offer offers opportunity orientation others
part people performance plus position posting preferred professional proven provide qualified
race required requirement requirements responsibilities responsibility role roles salary
seeking sexual skill skills status strong support team teams time understanding using
various veteran well within work working world year years
acerca ademas anos años aporta buscamos capacidad colaborar competencias conocimiento
conocimientos deseable deseables empresa equipo equipos experiencia funciones garantizando
imprescindible incorporacion interesados jornada laboral nivel nosotros ofertamos ofrecemos
oportunidad perfil persona plaza puesto requisitos responsabilidades rol salario sobre
solicitud sueldo tareas titulacion trabajo ubicacion vacante valorable
construir implementar mantener disenar desarrollar garantizar asegurar realizar gestionar
controles dominio informacion información practicas prácticas operaciones ejemplo
disponibilidad conversacional excelente solida sólida adicionales
""".split())

# Terminos que casi siempre son senal real en una oferta tecnica.
BOOST = set("""
python sql java javascript typescript c c++ c# bash powershell linux windows git github
gitlab docker kubernetes terraform ansible jenkins azure aws gcp cloud databricks spark
hadoop kafka airflow etl elt pipeline pipelines warehouse lakehouse snowflake redshift
bigquery postgres postgresql mysql mongodb nosql pandas numpy scikit-learn tensorflow
pytorch ml ai llm nlp analytics dashboard dashboards powerbi tableau statistics statistical
dataproc dataflow pubsub firestore bigtable looker
doe minitab spc automation scripting api apis rest json xml yaml ci/cd devops agile scrum
kanban jira confluence validation verification testing qa quality reliability manufacturing
semiconductor asic fpga rtl verilog vhdl systemverilog uvm silicon debug firmware embedded
iso fda gmp gdp capa rca root-cause troubleshooting compliance regulated documentation
solidworks cad plc scada instrumentation mechatronics thermal electrical
""".split())

# Los CVs estan en ingles y las ofertas locales suelen venir en espanol.
# Sin esto, 'datos' y 'data' cuentan como cosas distintas y el match se hunde.
SYNONYMS = {
    'datos': 'data', 'dato': 'data', 'analitica': 'analytics',
    'analítica': 'analytics', 'nube': 'cloud', 'calidad': 'quality',
    'ingenieria': 'engineering', 'ingeniería': 'engineering',
    'ingeniero': 'engineer', 'automatizacion': 'automation',
    'automatización': 'automation', 'programacion': 'programming',
    'programación': 'programming', 'pruebas': 'testing', 'prueba': 'testing',
    'validacion': 'validation', 'validación': 'validation',
    'verificacion': 'verification', 'verificación': 'verification',
    'fabricacion': 'manufacturing', 'fabricación': 'manufacturing',
    'manufactura': 'manufacturing', 'produccion': 'manufacturing',
    'producción': 'manufacturing', 'procesos': 'process', 'proceso': 'process',
    'mejora': 'improvement', 'optimizacion': 'optimization',
    'optimización': 'optimization', 'estadistica': 'statistics',
    'estadística': 'statistics', 'estadistico': 'statistical',
    'informes': 'reporting', 'reportes': 'reporting', 'reporteria': 'reporting',
    'tableros': 'dashboard', 'panel': 'dashboard', 'paneles': 'dashboard',
    'disenar': 'design', 'diseñar': 'design', 'diseno': 'design',
    'diseño': 'design', 'desarrollo': 'development', 'desarrollar': 'development',
    'mantenimiento': 'maintenance', 'monitoreo': 'monitoring',
    'orquestacion': 'orchestration', 'orquestación': 'orchestration',
    'modelado': 'modeling', 'modelar': 'modeling', 'ingles': 'english',
    'inglés': 'english', 'semiconductores': 'semiconductor',
    'confiabilidad': 'reliability', 'fiabilidad': 'reliability',
    'escala': 'scale', 'nivel': 'level', 'avanzado': 'advanced',
}

# Ruido personal/geografico: aparece en todo CV y no aporta senal de match.
NOISE = set("""
costa rica san jose josé heredia cartago alajuela adrián adrian dittel retana gmail com
linkedin github http https www
""".split())


def read_text(path):
    with open(path, encoding='utf-8', errors='replace') as f:
        text = f.read()
    if path.lower().endswith(('.html', '.htm')):
        text = re.sub(r'(?is)<(script|style).*?</\1>', '', text)
        text = re.sub(r'(?s)<[^>]+>', ' ', text)
    return text


# Terminos de varias palabras: sin esto, un CV que dice "Google Cloud" no hace
# match con una oferta que pide "GCP", y se reporta como hueco siendo falso.
PHRASES = [
    (r'google cloud platform', 'gcp google cloud'),
    (r'google cloud', 'gcp google cloud'),
    (r'amazon web services', 'aws'),
    (r'microsoft azure', 'azure'),
    (r'power\s*bi', 'powerbi'),
    (r'machine learning', 'ml machinelearning'),
    (r'design of experiments', 'doe'),
    (r'root[\s-]?cause', 'rootcause'),
    (r'ci[\s]*/[\s]*cd', 'ci/cd'),
    (r'etl[\s]*/[\s]*elt', 'etl elt'),
    (r'data (pipeline|pipelines)', 'pipelines datapipeline'),
    (r'continuous (integration|delivery|deployment)', 'ci/cd'),
]


def _normalize_phrases(text):
    for pattern, repl in PHRASES:
        text = re.sub(pattern, repl, text)
    return text


def tokenize(text):
    text = _normalize_phrases(text.lower())
    # Conserva puntos, +, # y / dentro de terminos: c++, ci/cd, scikit-learn, .net
    raw = re.findall(r'[a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f1][a-z\u00e1\u00e9\u00ed\u00f3\u00fa\u00f10-9+#./-]*', text)
    out = []
    for t in raw:
        t = t.strip('.-/')
        t = SYNONYMS.get(t, t)
        if len(t) < 2 or t in STOPWORDS or t in NOISE:
            continue
        out.append(t)
    return out


def role_keywords(text, top=60):
    """Palabras clave de la oferta, ponderadas: frecuencia + boost tecnico."""
    tokens = tokenize(text)
    freq = Counter(tokens)
    scored = {}
    for term, n in freq.items():
        weight = n * (3.0 if term in BOOST else 1.0)
        if len(term) <= 3 and term not in BOOST:
            weight *= 0.4
        scored[term] = weight
    return dict(sorted(scored.items(), key=lambda kv: -kv[1])[:top])


def score_cv(cv_tokens, keywords):
    present = set(cv_tokens)
    hit = {k: w for k, w in keywords.items() if k in present}
    missing = sorted(k for k in keywords if k not in present)
    total = sum(keywords.values()) or 1.0
    return sum(hit.values()) / total * 100.0, hit, missing


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    as_json = '--json' in sys.argv

    if not args:
        print(__doc__)
        return 2

    role_path = os.path.abspath(args[0])
    if not os.path.isfile(role_path):
        print(f'ERROR: oferta no encontrada: {role_path}')
        return 1

    if not os.path.isdir(CFG.sources_dir):
        print(f'ERROR: carpeta de CVs no encontrada: {CFG.sources_dir}')
        print('Ejecuta Import-SourceCVs.py primero.')
        return 1

    keywords = role_keywords(read_text(role_path))

    # ── Modo evaluacion: puntuar UN CV concreto (normalmente el ya generado) ──
    if len(args) > 1:
        cv_path = os.path.abspath(args[1])
        if not os.path.isfile(cv_path):
            print(f'ERROR: CV no encontrado: {cv_path}')
            return 1

        tokens = set(tokenize(read_text(cv_path)))
        pct, hit, missing = score_cv(tokens, keywords)
        hits_sorted = sorted(hit, key=lambda k: -keywords[k])

        if as_json:
            print(json.dumps({'role': os.path.basename(role_path),
                              'cv': os.path.basename(cv_path),
                              'score': round(pct, 1),
                              'hits': hits_sorted,
                              'missing': missing},
                             ensure_ascii=False, indent=2))
            return 0

        print(f'Oferta: {os.path.basename(role_path)}')
        print(f'CV:     {os.path.basename(cv_path)}')
        print(f'\nMatch contra la oferta: {pct:.1f}%')
        print(f'Cubre {len(hit)} de {len(keywords)} palabras clave\n')
        print('CUBRE:')
        print('  ' + ', '.join(hits_sorted))
        print('\nNO CUBRE:')
        print('  ' + ', '.join(missing))
        return 0

    sources = [f for f in sorted(os.listdir(CFG.sources_dir))
               if f.lower().endswith(('.md', '.txt')) and not is_kit_doc(f)]
    if not sources:
        print(f'ERROR: no hay CVs en {CFG.sources_dir}. Ejecuta Import-SourceCVs.py.')
        return 1

    results = []
    covered_by_any = set()
    tokens_by_cv = {name: set(tokenize(read_text(os.path.join(CFG.sources_dir, name))))
                    for name in sources}

    # Un termino que TODOS los CVs tienen no sirve para elegir entre ellos.
    # Se pondera a la baja para que el ranking refleje diferencias reales.
    # Con un solo CV no hay nada que comparar, asi que no se rebaja nada.
    n_docs = len(sources)
    doc_freq = Counter()
    for toks in tokens_by_cv.values():
        doc_freq.update(k for k in keywords if k in toks)
    disc_weights = {
        k: w * (0.25 if n_docs > 1 and doc_freq.get(k, 0) == n_docs else 1.0)
        for k, w in keywords.items()
    }

    for name in sources:
        tokens = tokens_by_cv[name]
        pct, hit, missing = score_cv(tokens, keywords)
        disc_pct, _, _ = score_cv(tokens, disc_weights)
        covered_by_any |= set(hit)
        results.append({'cv': name, 'score': round(disc_pct, 1),
                        'raw_score': round(pct, 1),
                        'hits': sorted(hit, key=lambda k: -keywords[k]),
                        'missing': missing})

    results.sort(key=lambda r: -r['score'])
    gaps = sorted(k for k in keywords if k not in covered_by_any)

    if as_json:
        print(json.dumps({'role': os.path.basename(role_path),
                          'ranking': results, 'gaps': gaps},
                         ensure_ascii=False, indent=2))
        return 0

    print(f'Oferta: {os.path.basename(role_path)}')
    print(f'Palabras clave detectadas: {len(keywords)}\n')
    print(f'{"CV":42} {"Match":>8} {"Bruto":>8}')
    print('-' * 60)
    for r in results:
        print(f'{r["cv"]:42} {r["score"]:7.1f}% {r["raw_score"]:7.1f}%')

    best = results[0]
    print(f'\nMejor base: {best["cv"]} ({best["score"]}%)')
    print(f'  Cubre: {", ".join(best["hits"][:18])}')

    # Que aporta cada otro CV que la base no tiene
    base_hits = set(best['hits'])
    print('\nAporte de los demas (terminos que la base NO cubre):')
    for r in results[1:]:
        extra = [h for h in r['hits'] if h not in base_hits]
        if extra:
            print(f'  {r["cv"]}: {", ".join(extra[:12])}')

    if gaps:
        print(f'\nHUECOS REALES ({len(gaps)}) - no aparecen en NINGUN CV, no inventar:')
        print(f'  {", ".join(gaps)}')

    return 0


if __name__ == '__main__':
    sys.exit(main())
