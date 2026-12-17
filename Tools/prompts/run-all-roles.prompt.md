---
mode: agent
description: Procesa todas las ofertas guardadas en CV/Roles y genera un CV para cada una.
---

Lee primero `<KIT_ROOT>\.github\copilot-instructions.md` y
`<KIT_ROOT>\Tools\agents\cv-adapter.agent.md`.
Si hay un formato aprobado (`docx_template` en `cv-config.json`), conservalo y adapta el
contenido a cada oferta.
Para CADA puesto, entrega nota de encaje 1-100 con desglose, evidencia, brechas y veredicto;
guarda el review en `Match Report.txt` junto al CV. No lo sustituyas por el scorer lexico.

Carga **todos** mis CVs de origen con `list_dir` + `read_file` desde:
`<KIT_ROOT>\CV\Sources\`

Todos son mios: tratalos como un solo conjunto de hechos verificados. Si dos se contradicen
en un dato duro (fechas, titulos, metricas), para y preguntame antes de escribir nada.

Luego lista todas las ofertas con `list_dir` desde:
`<KIT_ROOT>\CV\Roles\`

Adapta mi CV para **todas** las ofertas que encuentres ahi, procesandolas una por una.
Para cada oferta: puntua cada CV de origen contra los requisitos con `Score-Sources.py`, usa
el que mas puntee como base, y fusiona lo relevante de los demas.

Deriva `{Company}` y `{Role Title}` del nombre del archivo (separando por ` - `, donde el
ultimo segmento es la empresa) y guarda el CV adaptado en:
`<KIT_ROOT>\CV\CVs\{Company}\{Role Title}\{Role Title}.md`

Para cada CV generado, vuelve a puntuarlo contra su oferta y recupera las palabras clave que
pueda respaldar honestamente antes de pasar al siguiente.

Cuando termines con todas:

1. Convierte todos los `.md` a Word y PDF en una sola pasada, corriendo el conversor sin
   argumentos:
   `& "<KIT_ROOT>\.venv\Scripts\python.exe" "<KIT_ROOT>\Tools\Convert-CVToDocx-Formatted.py"`
2. Si alguno salio con mas de una pagina, recortalo y vuelve a generarlo.
3. Muestrame la tabla resumen:
   Puesto | Empresa | Encaje /100 | Veredicto | Cobertura lexica % | CV base | Que fusiono | Brechas
4. Incluye el review razonado de cada puesto y la validacion visual de los PDF. No solo la tabla.
