---
mode: agent
description: Pega una oferta de trabajo y genera el CV adaptado (.md + .docx + .pdf) en un solo paso.
---

Voy a pegarte una oferta de trabajo. Genera mi CV adaptado para ella de principio a fin,
sin pedirme confirmaciones intermedias.

**Oferta:**
${input:oferta:Pega aqui el texto de la oferta, o la ruta a un archivo .txt/.md/.html}

Haz esto:

0. Lee `<KIT_ROOT>\.github\copilot-instructions.md` y la guia
   `<KIT_ROOT>\Tools\agents\cv-adapter.agent.md`.
   Da siempre un veredicto de encaje con nota razonada de 1 a 100 y desglose por requisitos.
   Si hay un formato aprobado (`docx_template` en `cv-config.json`), conservalo; el contenido
   lo manda esta oferta.
1. Deduce la **empresa** y el **titulo del puesto** del texto. Si alguno no esta claro,
   preguntame solo eso.
2. Guarda la oferta en bruto en:
   `<KIT_ROOT>\CV\Roles\{Role Title} - {Company}.txt`
3. Carga **todos** mis CVs de `<KIT_ROOT>\CV\Sources\`, puntua cada uno con
   `Score-Sources.py` contra los requisitos, usa el mejor como base y fusiona lo relevante
   de los demas.
4. Escribe el CV adaptado en:
   `<KIT_ROOT>\CV\CVs\{Company}\{Role Title}\{Role Title}.md`
5. Vuelve a puntuar el CV generado contra la oferta y recupera cada palabra clave que puedas
   respaldar honestamente. Reescribe el `.md` con esas mejoras.
6. Genera el `.docx` y el `.pdf` ejecutando el conversor sobre ese archivo. Si el PDF sale
   con mas de una pagina, recorta contenido y vuelve a generarlo.

Al terminar, entrega un review con suficiente profundidad para decidir:
- **Nota de encaje del perfil: X/100**, con puntos por dimension y evidencia concreta.
- **Si me conviene aplicar o no**, fortalezas y razones.
- Requisitos con evidencia directa, transferible o no confirmada; brechas centrales frente a ventajas opcionales.
- Que datos valiosos conservaste, que omitiste y por que, segun esta oferta.
- Base utilizada y **cobertura lexica** del script, separada de la nota de encaje; ninguna de las dos es probabilidad de contratacion.
- Rutas del `.md`, `.docx`, `.pdf` y `Match Report.txt`, validacion de una pagina, revision visual y siguiente paso.

No sustituyas el review por un porcentaje de palabras clave ni lo omitas por problemas de exportacion.

No inventes nada que no este en mis CVs de origen.
