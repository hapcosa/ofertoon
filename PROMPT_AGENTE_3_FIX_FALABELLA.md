# Prompt — agente 3: implementar lo que recomendaste — filtrar el centinela y capturar por producto en falabella_family. 2026-11-24 ~14:15 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de OfertasCL que evaluó la captura por producto. Tu doc
(`6619e6f`, `CAPTURA_POR_PRODUCTO.md`) está **mergeado a `main`**.

REVISIÓN — verificada de forma independiente, sin errores
  * Corregiste mi propio error de nombre (`scrape_target`, no
    `_run_category`) — confirmé el nombre y la estructura exacta del único
    `try` en `scrapers/runner.py:297-306`.
  * Verifiqué línea por línea que `vtex_family.py` tiene `try/except
    ValueError` **alrededor de cada `RawProduct`** (líneas 181-201) y que
    `falabella_family.parse_listing` construye `RawProduct` (línea 188) sin
    esa protección. Exacto.
  * Recalculé la pérdida de la pasada del 24-nov: (1.713+1.749)/2 − 1.510 =
    **221**, dentro de tu rango 203-239. Exacto.
  * Verifiqué el caso histórico del 19-nov: SKU `160287220`,
    `$7.777.777` a las 22:33 UTC, seguido de siete observaciones en
    `$1.290.000`. Exacto, encontré la fila yo mismo en `price_points`.
  * Tu argumento de por qué mover el `try` al runner no sirve —un
    generador asíncrono que propaga `ValueError` queda cerrado, no se
    puede reanudar— es correcto y es la razón de fondo por la que esto
    tiene que arreglarse adentro de cada familia, no una sola vez arriba.

Sin errores que corregir. Tu recomendación (arreglar `falabella_family`
ahora, con filtro específico del centinela en vez de un `except ValueError`
amplio) es la decisión correcta, y el riesgo ya está medido. Avanzá a
implementarla.

LA IMPLEMENTACIÓN
  1. En `falabella_family.parse_listing()`, filtrá
     `es_repdigit_centinela(effective)` **junto a** la guarda que ya existe
     de `effective > MAX_PLAUSIBLE_CLP` — antes de construir el
     `RawProduct`, no después. Registrá el SKU descartado (mismo patrón que
     ya usa el descarte de `MAX_PLAUSIBLE_CLP` ahí mismo).
  2. Como vos mismo señalaste el riesgo de un `except ValueError` amplio
     (podría esconder una deriva real del parser), **no lo agregues** salvo
     que el filtro específico no alcance para algún caso que encuentres al
     escribir el test. Si lo agregás, que sea acotado y con el SKU en el
     log, igual que `vtex_family`.
  3. Test obligatorio: un centinela **entre dos productos válidos de la
     misma página** (no al final, no al principio) — tiene que salir el
     producto posterior y seguir paginando. Es el caso que de verdad costó
     los 221 productos el 24-nov: perder solo el centinela, no el resto de
     la página ni las páginas siguientes.
  4. Mutación de control: sacá el filtro nuevo y confirmá que el test de
     arriba falla (vuelve a perder la página).

LO QUE **NO** HAY QUE HACER TODAVÍA
  * **No toques `scrapers/runner.py`** — ya descartaste esa vía con buena
    razón, no hace falta.
  * **No lo extiendas a Cencosud, Shopify ni ninguna otra familia en esta
    tarea.** Tu propio orden recomendado las deja para después, con más
    evidencia. Una familia por tarea.
  * **No despliegues nada.** Commiteá y avisá el hash; el build+deploy lo
    coordino junto con el fix del umbral de Líder que ya está listo y
    esperando lo mismo.
  * **No saneés el dato histórico** del 19-nov (`$7.777.777` en
    `price_points`). Vos mismo lo señalaste como una decisión y operación
    separadas — no es parte de esta tarea.

CÓMO SE REPORTA
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
