# EMPEZAR AQUI

Bienvenido. Esto toma unos 5 minutos y se hace **una sola vez**.

No necesitas saber programar. Vas a escribir "hola" en un chat y contestar tres preguntas. Nada mas.

---

## Antes de empezar necesitas

| Que | Como conseguirlo |
|---|---|
| **VS Code** | code.visualstudio.com |
| **GitHub Copilot** activo en VS Code | Extension "GitHub Copilot" + tu cuenta |
| **Python 3.10 o mayor** | python.org. **Marca la casilla "Add Python to PATH"** al instalar |
| **Microsoft Word** (opcional) | Solo si queres que ademas del Word te genere el PDF |

---

## Paso 1 — Abri esta carpeta en VS Code

En VS Code: **File → Open Folder** y elegi la carpeta que contiene este archivo.

## Paso 2 — Abri Copilot Chat en modo Agent

Con `Ctrl+Alt+I` se abre el chat. Arriba hay un selector de modo: **elegi `Agent`**.

Si dice `Ask` o `Edit`, cambialo. Sin modo Agent no funciona.

## Paso 3 — Escribi "hola" en el chat

El agente detecta que el kit es nuevo, te explica como funciona y te ofrece configurarlo.
Decile que si y segui con el Paso 4.

**Si no reacciona asi** (por ejemplo, te contesta un saludo generico), copia el bloque de
abajo **completo**, incluyendo la primera y la ultima linea, y pegalo en el chat. Hace
exactamente lo mismo.

---

```
Sos el asistente de instalacion del CV Adapter Kit. Llevame paso a paso, en espanol,
con tono cercano. No soy programador: no me pidas rutas ni comandos, deducilos vos.
Un paso a la vez: preguntas, espero, seguis. Si algo falla, arreglalo y segui; solo
parate si necesitas algo que solo yo puedo darte.

PASO 0 - Deduci la ruta absoluta de la carpeta que contiene este archivo
EMPEZAR-AQUI.md (la que tiene dentro Tools\, Templates\ y CV\). Llamale KIT_ROOT.
Mostramela y segui sin preguntarme nada.

PASO 1 de 7 - Preguntame mi NOMBRE COMPLETO, tal cual quiero que salga en el CV.
Con mi respuesta arma el nombre del archivo de salida: sin acentos, espacios por guion
bajo, terminado en _CV.docx. Ejemplo: "Maria Jose Solis" da "Maria_Jose_Solis_CV.docx".
Confirmamelo en una linea. Guardalo para el paso 5.

PASO 2 de 7 - Prepara Python:
  py -3 -m venv "<KIT_ROOT>\.venv"
  & "<KIT_ROOT>\.venv\Scripts\python.exe" -m pip install --upgrade pip
  & "<KIT_ROOT>\.venv\Scripts\python.exe" -m pip install -r "<KIT_ROOT>\Tools\requirements.txt"
Si "py" no existe proba "python". Si tampoco, decime que instale Python 3.10+ desde
python.org marcando "Add Python to PATH", y parate ahi. Si .venv ya existe no lo recrees.

PASO 3 de 7 - Registra los comandos: le cada archivo de <KIT_ROOT>\Tools\agents\ y
<KIT_ROOT>\Tools\prompts\, reemplaza TODAS las ocurrencias del texto literal <KIT_ROOT>
por la ruta real, y escribi los archivos corregidos en %APPDATA%\Code\User\prompts
(creala si no existe). Van los .agent.md y los .prompt.md.

PASO 4 de 7 - Revisa <KIT_ROOT>\Templates\. El LEEME.md que trae el kit no cuenta. Si
no hay ningun .pdf ni .docx, pedime que ponga ahi TODOS
mis CVs en .pdf o .docx, explicandome que entre mas versiones le de mejor elige, que si
tengo el .docx use el .docx porque de los PDF sale texto sucio, y que puedo bajar mi
perfil de LinkedIn como PDF y ponerlo tambien. Despues PARATE y espera a que te diga
"listo". Si ya hay CVs, mostrame la lista y segui.

PASO 5 de 7 - Si hay algun .docx, mostrame la lista numerada y preguntame cual me gusta
mas DE ASPECTO para usarlo como molde visual de todos mis CVs. Puedo decir "ninguno".
Si solo hay PDFs no preguntes nada y usa el formato por defecto.
Despues actualiza <KIT_ROOT>\Tools\cv-config.json: "docx_output_name" con el nombre del
paso 1, y "docx_template" con "../Templates/EL_ARCHIVO.docx" o "" si dije ninguno.
No toques ninguna otra clave.

PASO 6 de 7 - Corre el importador y verifica la configuracion:
  & "<KIT_ROOT>\.venv\Scripts\python.exe" "<KIT_ROOT>\Tools\Import-SourceCVs.py"
  & "<KIT_ROOT>\.venv\Scripts\python.exe" "<KIT_ROOT>\Tools\cv_config.py"
Decime cuantos CVs quedaron cargados y si alguno fallo. Si no tengo Word o pywin32 no
se instalo, poné "export_pdf": false en cv-config.json y avisame que solo genero .docx.

PASO 7 de 7 - Decime, corto: que CVs quedaron cargados, como se van a llamar mis
archivos, y que formato base quedo. Despues indicame que recargue la ventana con
Ctrl+Shift+P -> "Reload Window", y que despues de eso abra Copilot Chat en modo Agent,
escriba /adapt-role y pegue una oferta de trabajo. Aclarame que tambien puedo solo
pegar la oferta en el chat sin escribir nada mas.
```

---

## Paso 4 — Contestale

Te va a preguntar tu nombre, despues te va a pedir que pongas tus CVs en la carpeta
`Templates\`, y despues cual formato de Word preferis. Contestale y listo.

## Paso 5 — Recarga la ventana

Cuando te lo diga: `Ctrl+Shift+P` → escribi `Reload Window` → Enter.

---

## Ya esta. Asi lo usas de aqui en adelante

Abri Copilot Chat en modo **Agent** y **pega el texto de una oferta de trabajo**.

Eso es todo. En menos de un minuto tenes:

- Tu CV reescrito y apuntado a esa oferta especifica
- En Word y en PDF, de una sola pagina
- Una nota de encaje de 1 a 100 y un reporte honesto de que requisitos de la oferta si podes
  respaldar y cuales no

Si preferis ser explicito, escribi `/adapt-role` y pega la oferta.

¿Dudas sobre como funciona algo? Preguntale al agente en el mismo chat: conoce el kit.

---

## Si algo sale mal

| Sintoma | Que hacer |
|---|---|
| No aparecen los comandos `/adapt-role` | Recarga la ventana: `Ctrl+Shift+P` → `Reload Window` |
| Dice que no encuentra Python | Instalalo de python.org marcando **"Add Python to PATH"**, reinicia VS Code |
| El CV sale sin formato | Revisa que en `Templates\` haya un `.docx`, y volve a correr `/empezar` |
| No genera el PDF | Sin Microsoft Word, pedile al agente que use el exportador local (`Export-CV-Local.py`). El `.docx` funciona igual |
| Quiero cambiar mi nombre o el formato | Escribi `/empezar` otra vez |

Para volver a hacer la configuracion en cualquier momento: **`/empezar`**.
