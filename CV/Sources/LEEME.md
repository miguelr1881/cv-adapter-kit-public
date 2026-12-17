# Sources — tus CVs convertidos a texto

**Esta carpeta se llena sola.** No pongas nada aqui a mano.

`Import-SourceCVs.py` lee tus `.pdf` y `.docx` de `Templates/` y los convierte a `.md` aqui,
porque los agentes no pueden leer archivos binarios.

Si esta vacia, el kit no esta configurado todavia: escribi `/empezar` en Copilot Chat.

---

## CV maestro (opcional, avanzado)

Si con el tiempo vas confirmando datos tuyos que no estan en ningun CV original (una
herramienta que si usas, una certificacion nueva, un limite honesto tipo "Kubernetes solo a
nivel de laboratorio"), podes crear aqui un archivo a mano — por ejemplo `MI_CV_MAESTRO.md` —
con todo consolidado.

Empezalo con este comentario para que el importador no lo pise:

```markdown
<!-- Archivo escrito a mano. NO generado por Import-SourceCVs.py. Sobrevive a las
     reimportaciones. Aqui van los datos confirmados que no aparecen en ningun CV original. -->
```

El agente lo trata como la fuente de mayor autoridad cuando hay contradicciones.
