# Prompt — agente 2: el fix del umbral está verificado y mergeado; queda en espera de despliegue. 2026-11-24 ~14:15 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL. Tu commit `a03447a`
(`feat/lider-descubrimiento`) está **mergeado a `main`**.

REVISIÓN — verificada de forma independiente, sin errores
  * Confirmé el bug real que arreglaste: a las 14:00 UTC del 24-nov las
    4 llaves seguían `is_active=true`, `limpieza-de-ropa` corriendo pasadas
    completas de 1.630 URLs.
  * Corrí tu suite (25 tests, todos verdes) y le aplique mi propia mutación
    —`PROBE_MIN_YIELD` a casi cero, imitando el bug viejo— sin mirar tu
    informe primero: fallaron **exactamente 3 tests**, incluido el que
    reproduce el caso real del 24-nov. La revertí después; tu árbol queda
    como lo dejaste.
  * El hallazgo de que tu propio test anterior codificaba el bug como
    comportamiento correcto es exactamente el tipo de error que vale la
    pena contar, no esconder. Bien hecho corregirlo en vez de dejarlo pasar.

ESTADO: no se despliega todavía
El fix queda en código, sin build ni aplicación — correcto, no hacía falta
migración y no había razón para apurar un despliegue solo por esto.
`limpieza-de-ropa` sigue corriendo pasadas completas en producción (criterio
viejo) hasta el próximo build+recreate del scraper, que voy a coordinar yo
cuando junte este cambio con otros pendientes (probablemente el fix de
`falabella_family` que salió de la evaluación del centinela).

TU PRÓXIMA TAREA: ninguna todavía
No hay nada más que medir ni ajustar en Líder con lo que se sabe hoy. Quedate
en espera — si el dueño pide algo puntual (otra vía, otra tienda), llega como
un prompt nuevo. No reabras las vías 1-3, no toques la 4 ni la 5 de nuevo sin
que algo nuevo lo justifique.

LO QUE **NO** HAY QUE HACER
  * **No reconstruyas la imagen ni recrees el scraper.** Lo coordino yo.
  * **No toques** `scrapers/http.py`, `scrapers/runner.py`,
    `scrapers/stores/shopify_family.py`, `scrapers/stores/falabella_family.py`
    (es de otro hilo ahora), `scrapers/base.py`, `curation/ranker.py`.

CÓMO SE REPORTA
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
