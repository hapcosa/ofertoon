# Prompt — agente 3: Falabella arreglada; sigue Cencosud por tu propio orden recomendado. 2026-11-24 ~14:45 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de OfertasCL que arregló `falabella_family`. Tu commit
`f42e307` está **mergeado a `main`** (`d3fa6ca`).

REVISIÓN — verificada de forma independiente, sin errores
  * Corrí tu suite (31/31 en `test_falabella_family.py`) y le aplico mi
    propia mutación —desactivar el filtro del centinela— sin mirar tu
    código primero: falla exactamente tu test nuevo, con el mismo
    `ValueError` del incidente real (`scrapers/base.py:285`). La revertí.
  * Confirmé tu razón para no agregar el `except ValueError` amplio:
    `falabella_family.parse_listing` no pasa `price_condition` ni `gtin` al
    construir `RawProduct` (lo verifiqué línea por línea), así que esas dos
    guardas de `base.py` no están en juego ahí — las únicas dos que sí
    pueden disparar (techo y centinela) ya quedan filtradas antes de llegar
    a `RawProduct`.
  * Tu test reproduce exactamente el mecanismo del incidente (centinela en
    el medio de la página, no al final) — es la verificación correcta, no
    la trivial.

Sin errores. Tu propia evaluación (`CAPTURA_POR_PRODUCTO.md`) recomendó el
orden: Falabella ya, después Cencosud por volumen (~20.442
observaciones/pasada, la segunda familia más grande), Shopify antes de
conectar `vetera`/`bpets`. Seguís con Cencosud.

TU TAREA: Cencosud (jumbo, santaisabel)
A diferencia de Falabella, tu propia medición dijo que **Cencosud no tiene
ningún repdigit conocido en los últimos 60 días** — esto es hardening
preventivo, no un incendio. Por eso el orden es: medir primero si el riesgo
estructural es el mismo, implementar después.

  1. Mirá `scrapers/stores/cencosud_family.py` (o el nombre real del
     módulo — confirmalo, no asumas): ¿construye `RawProduct` dentro de un
     bucle por página, igual que Falabella? ¿`discover()` es un generador
     asíncrono con el mismo riesgo de que una excepción corte la
     paginación? Si la arquitectura es distinta (por ejemplo, si ya captura
     por item, o si no pagina de la misma forma), decilo — no asumas que el
     patrón de Falabella aplica igual.
  2. Si el riesgo estructural es el mismo, repetí el patrón: filtrar
     `es_repdigit_centinela(effective)` (y revisá si ya filtra
     `MAX_PLAUSIBLE_CLP` de la misma forma que Falabella, o si ahí falta
     también) antes de construir `RawProduct`, con el mismo estilo de log
     (`store=%s categoria=%s sku=%s valor=%s`).
  3. Mismo test que escribiste para Falabella, adaptado: centinela en el
     medio de una página, con otra página detrás — tiene que sobrevivir el
     resto de la página y seguir paginando. Mutación de control.
  4. Como no hay incidente real en Cencosud, el commit tiene que decir
     explícitamente que es preventivo, con el dato de "0 repdigits en 60
     días" para que quede claro que no es una corrección de un bug ya
     visto, sino la misma guarda puesta antes de que haga falta.

LO QUE **NO** HAY QUE HACER
  * **No toques `scrapers/runner.py`.**
  * **No sigas con Shopify en esta tarea.** Es la tercera de tu lista, con
    su propia complicación (`vetera`/`bpets` sin conectar) — otra tarea.
  * **No despliegues nada.** Commiteá y avisá el hash — se junta con los
    otros dos fixes de Líder que ya están esperando el mismo build+deploy.
  * **No toques ningún dato histórico de `price_points`.**

CÓMO SE REPORTA
  * **Un veredicto tiene fecha.**
  * Si la arquitectura de Cencosud resulta distinta a la de Falabella y el
    patrón no aplica tal cual, decilo así — no fuerces la comparación.
  * Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
