# CVs — aqui salen tus CVs adaptados

**Esta es la carpeta de salida.** Se llena sola.

Por cada oferta procesada vas a encontrar:

```
CVs/
└── {Empresa}/
    └── {Puesto}/
        ├── {Puesto}.md              El CV en texto (editable)
        ├── Tu_Nombre_CV.docx        ← el que mandas
        ├── Tu_Nombre_CV.pdf         ← o este
        └── Role Description.txt     La oferta original, por referencia
```

El `.docx` y el `.pdf` son los que mandas. El `.md` esta ahi por si queres ajustar algo a
mano: si lo editas, volve a correr el conversor sobre ese archivo para regenerar el Word.

```powershell
.\.venv\Scripts\python.exe Tools\Convert-CVToDocx-Formatted.py "CV\CVs\Acme\Backend Engineer\Backend Engineer.md"
```

Si editas el `.md`, respeta el esquema de secciones (`## Seccion`,
`### Puesto | Empresa | Fechas`, `**Categoria:** valores`) o el Word sale sin formato.
