# Preparacion — guias de estudio para entrevistas

Aqui se guardan las guias de preparacion, una carpeta por empresa. **Es opcional**: solo se
usa si le pedis al agente que te ayude a preparar una entrevista.

## Como se usa

Despues de generar tu CV para una oferta, escribi en el chat algo como:

```
Preparame una guia de entrevista para el puesto de {Puesto} en {Empresa}
```

El agente escribe la guia en Markdown y genera el PDF con portada, indice y marcadores:

```
CV/Preparacion/{Empresa}/Guia-Entrevista.md
CV/Preparacion/{Empresa}/Guia-Entrevista.pdf
```

## Si queres generar el PDF a mano

```powershell
.\.venv\Scripts\python.exe Tools\Build-Interview-Guide.py "CV\Preparacion\Acme\Guia-Entrevista.md" --company "Acme" --role "Backend Engineer"
```

Con `--summary` sale un resumen compacto, sin portada ni indice. Con `--name "Tu Nombre"`
aparece tu nombre en la portada y en el pie de pagina.

## Importante

Es material de estudio propio, armado a partir de la oferta y de tu experiencia. **No son
preguntas reales del proceso de seleccion de la empresa.**
