---
mode: agent
description: Pega una oferta de trabajo y genera el CV adaptado (.md + .docx + .pdf) en un solo paso.
---

Voy a pegarte una oferta de trabajo. Genera mi CV adaptado para ella de principio a fin,
sin pedirme confirmaciones intermedias.

**Oferta:**
${input:oferta:Pega aqui el texto de la oferta, o la ruta a un archivo .txt/.md/.html}

Haz esto:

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

Al terminar, dime en pocas lineas:
- **Si me conviene aplicar o no**, y por que
- Que CV usaste de base y con que porcentaje quedo el final
- Que fusionaste de los otros
- Que requisitos de la oferta **no** puedo cubrir con mi experiencia real
- Las rutas del `.md`, el `.docx` y el `.pdf`

No inventes nada que no este en mis CVs de origen.
