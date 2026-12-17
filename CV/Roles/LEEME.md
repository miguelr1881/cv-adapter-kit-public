# Roles — las ofertas de trabajo

Aqui se guardan las ofertas. **Normalmente no tenes que tocar nada**: cuando pegas una oferta
en el chat, el agente la guarda aqui solo.

## Si queres agregarlas a mano

Guarda cada oferta como `.txt` (o `.md`, o `.html` si la bajaste del navegador) usando
exactamente este nombre:

```
{Puesto} - {Empresa}.txt
```

Ejemplos:

```
Senior Data Engineer - Accenture.txt
Cloud Support Engineer - HPE.txt
Technical Project Manager - HiredScore - Workday.txt
```

El nombre del archivo define las carpetas de salida en `CV/CVs/`. La **empresa** es siempre
el ultimo segmento despues del ultimo ` - `.

Cuando tengas varias, corre `/run-all-roles` y las procesa todas de una.
