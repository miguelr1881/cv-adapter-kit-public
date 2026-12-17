# CV Adapter Kit

Agarra los CVs que ya tenes, los compara contra una oferta de trabajo concreta, y te
devuelve **un CV nuevo apuntado a esa oferta** — en Word y PDF, de una sola pagina, con tu
formato.

No inventa nada. Solo reordena, reescribe y combina lo que ya esta en tus CVs.

> **¿Primera vez?** Abri [EMPEZAR-AQUI.md](EMPEZAR-AQUI.md). Son 5 minutos y no necesitas
> saber programar.

---

## Que metes y que te da

| Metes | Te da |
|---|---|
| Tus CVs actuales (`.pdf` / `.docx`) en `Templates/` | — |
| El texto de una oferta | `CV/CVs/{Empresa}/{Puesto}/` con el CV en `.md`, tu `.docx` con formato, el `.pdf`, y la oferta guardada al lado |
| — | Un reporte: si te conviene aplicar, que CV tuyo uso de base, que le fusiono de los otros, y **que pide la oferta que no podes respaldar** |

Ese ultimo punto es el que mas sirve. En vez de entregarte un CV bonito y callarse, te dice
*"esta oferta pide Spark y Kubernetes y en ninguno de tus CVs aparecen"*.

Y si la oferta no te calza, te lo dice antes de escribir nada.

---

## Por que varios CVs

Casi todos tenemos 2 o 3 versiones del CV: una mas de backend, otra mas de datos, otra
generica. El kit las lee **todas** y para cada oferta:

1. Puntua cada una contra los requisitos de la oferta. Esto es un script determinista, no una
   corazonada del modelo.
2. Usa la que puntua mas alto como base.
3. Le suma de las otras lo relevante que a la base le falta.
4. Vuelve a puntuar el resultado y recupera cada palabra clave que podes respaldar de verdad.

Asi el CV que sale es el mas cercano posible a la oferta, con datos reales tuyos.

**Ponele todas tus versiones**, aunque esten viejas o incompletas. Entre mas material real
tenga, mejor elige.

---

## Uso diario

| Escribis | Pasa |
|---|---|
| **Pegas una oferta en el chat** | Te genera el CV para esa oferta. Es la forma mas rapida. |
| `/adapt-role` + pegas la oferta | Lo mismo, siendo explicito |
| `/run-all-roles` | Procesa todas las ofertas que tengas guardadas en `CV/Roles/` |
| `/linkedin-optimize` | Te genera el contenido de tu perfil de LinkedIn listo para pegar |
| `/empezar` | Vuelve a correr la configuracion (cambiar nombre, formato, agregar CVs) |

Cuando agregues o cambies un CV en `Templates/`, volve a correr:

```powershell
.\.venv\Scripts\python.exe Tools\Import-SourceCVs.py
```

O simplemente escribi `/empezar` y el lo hace.

---

## Estructura

```
CV-Adapter-Kit/
├── EMPEZAR-AQUI.md    Pega esto en Copilot y listo
├── Templates/         ← TUS CVs originales (.pdf / .docx)
├── CV/
│   ├── Sources/       Tus CVs convertidos a texto (automatico)
│   ├── Roles/         Las ofertas
│   ├── CVs/           ← SALIDA: tus CVs adaptados
│   └── LinkedIn/      Salida del optimizador de LinkedIn
└── Tools/             Scripts, agentes y prompts
    ├── cv-config.json ← el unico lugar con opciones configurables
    ├── agents/
    └── prompts/
```

---

## Los scripts, por si queres correrlos sueltos

| Script | Que hace |
|---|---|
| `Import-SourceCVs.py` | `.pdf`/`.docx` → texto en `CV/Sources/`. Los agentes no pueden leer binarios; por eso existe. |
| `Score-Sources.py` | Puntua tus CVs contra una oferta y lista los huecos reales. Con un segundo argumento evalua un CV especifico. Acepta `--json`. |
| `Convert-CVToDocx-Formatted.py` | `.md` → `.docx` + `.pdf` con tu plantilla, y reporta cuantas paginas salio. Sin argumentos convierte todo lo pendiente. |
| `Sync-RoleDescriptions.py` | Copia la oferta original junto al CV generado. |
| `cv_config.py` | Corrélo solo para ver que rutas esta resolviendo. Util para depurar. |

Ejemplo:

```powershell
.\.venv\Scripts\python.exe Tools\Score-Sources.py "CV\Roles\Backend Engineer - Acme.txt"
```

---

## Opciones en `Tools/cv-config.json`

| Clave | Para que |
|---|---|
| `docx_output_name` | Como se llaman tus archivos generados. Ej: `Juan_Perez_CV.docx` |
| `docx_template` | Cual `.docx` de `Templates/` se usa como molde visual. Vacio = formato limpio |
| `export_pdf` | `false` si no tenes Microsoft Word |
| `max_pages` | Cuantas paginas debe tener el CV. Por defecto `1` |

---

## Cosas que conviene saber

**Una pagina, siempre.** El agente recorta contenido hasta que quepa, y verifica el numero
real de paginas del PDF antes de decir que termino. Si necesitas dos paginas, cambia
`max_pages` en la configuracion.

**Sin acentos en el CV.** Es a proposito. Muchos sistemas de reclutamiento (ATS) rompen los
caracteres acentuados y te corrompen hasta el campo del nombre. En LinkedIn si van con
acento, porque ahi no hay ATS.

**El formato del Word depende del Markdown.** El conversor aplica tu tipografia reconociendo
patrones exactos (`## Seccion`, `### Puesto | Empresa | Fechas`, `**Categoria:** valores`).
Los agentes ya escriben asi. Si editas el `.md` a mano, respeta el esquema o el Word sale
plano.

**El nombre del archivo de oferta define las carpetas de salida.** Usa
`{Puesto} - {Empresa}.txt`.

**De los PDF a veces sale texto sucio** (palabras pegadas, cortes raros). Si tenes el CV en
`.docx`, ponelo: el kit lo prefiere automaticamente y el resultado es bastante mejor.

**Un porcentaje alto no significa que te convenga aplicar.** Lee *cuales* terminos calzaron.
Un CV puede puntuar 85% en una oferta que no te sirve y 60% en una que si.

**LinkedIn no se automatiza.** El optimizador te genera el texto para que lo pegues vos. Su
API no permite editar el perfil, y automatizar el navegador va contra su Acuerdo de Usuario y
te pueden restringir la cuenta.

---

## Privacidad

Todo corre local en tu maquina. Tus CVs no salen de tu carpeta, salvo por el texto que el
modelo de Copilot procesa como parte del chat.

Este paquete no trae CVs, nombres ni datos de nadie. Empieza vacio.
