# Prompt — agente 2, Líder: vía 2 — caché con If-Modified-Since. 2026-11-24 ~14:30 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de Líder en OfertasCL, en `ofertoon-lider4`
(`feat/lider-descubrimiento`). El dueño eligió implementar la **vía 2**
(caché con `If-Modified-Since`) y no la 3 por ahora.

    cd ~/servicios/ofertoon-lider4
    git fetch /home/donaldchavez/servicios/ofertoon main
    git merge --ff-only FETCH_HEAD

QUÉ HAY QUE LOGRAR
`_load_urls()` hoy pide el `siteindex.xml` y, siempre, los 1.031
`productSitemap*.xml` completos — a 1 rps, eso es al menos ~17,2 min solo de
espera entre requests, antes de descubrir una sola ficha. El `Last-Modified`
del índice y de una muestra de sitemaps no cambió entre el 17 y el 19-nov:
si el índice sigue igual, lo razonable es asumir que los 1.031 sitemaps
tampoco cambiaron y **reusar la lista de URLs de la última vez**, sin volver
a pedir ninguno.

  1. Pedí `INDEX_URL` con el header `If-Modified-Since` puesto al
     `Last-Modified` que guardaste la última vez que lo recorriste completo.
  2. Si la tienda contesta **304**: no pidas ningún `productSitemap*.xml`.
     Reusá el snapshot de URLs por llave que ya tenés guardado de la pasada
     anterior exitosa.
  3. Si contesta **200** (cambió, o es la primera vez): recorré los 1.031
     sitemaps como hoy, y al terminar guardá el `Last-Modified` nuevo y el
     snapshot de URLs por llave para la próxima vez.

**Buena noticia que ya verifiqué, para que no pierdas tiempo**: esto **no
necesita tocar `scrapers/http.py`**. `FetchError` ya trae `status_code`
poblado (`http.py:159-170`), `304` no está en `SUCCESS_STATUS` (`{200,
206}`) ni en `RETRYABLE_STATUS`, así que `HttpClient.get_text` ya lo lanza
como `FetchError(status_code=304)` sin reintentos de por medio — exactamente
el mismo patrón que ya usás para distinguir un 404 (`except FetchError as
exc: if exc.status_code == 404: ...`). Capturalo igual, dentro de
`scrapers/stores/lider.py`.

ESTADO PERSISTENTE
Necesitás guardar, por llave: el `Last-Modified` del índice (es uno solo,
compartido por todas las llaves, no por llave) y el snapshot completo de
URLs de cada llave activa. Ya hay precedente de guardar arrays de URLs en
una tabla (`lider_probe_state.probe_urls`, migración 77) — podés extender
esa idea con una tabla nueva o una columna, lo que te parezca más simple.
Pensá el caso borde: si el índice cambia (200) para una llave que se agregó
recién (como `cereales`/`pastas-y-salsas`, sin snapshot previo todavía), no
hay nada que reusar — tiene que recorrer completo igual que hoy, sin
romperse.

**Qué pasa si el snapshot queda desactualizado y se usa por error**: pensalo
y dejalo escrito en tu research doc antes de codear. Un 304 que vos confiás
pero que en realidad escondía un cambio real te deja sirviendo URLs viejas
—algunas pueden dar 404 real en vez de muro, que ya es un caso que el
código maneja—. No es catastrófico, pero merece una frase de por qué el
riesgo es aceptable.

Fixture y test: un caso con `304` (reusa snapshot, no pide sitemaps) y uno
con `200` (recorre todo y actualiza el snapshot) — el camino feliz solo no
prueba la guarda.

CÓMO SE REPORTA, VERIFICACIÓN
  * Medí el ahorro real en tu entorno de test, no solo lo citado en el
    costeo original (eran minutos estimados de la pasada real, no una
    promesa).
  * **No despliegues nada.** Commiteá y avisá el hash — lo junto con el fix
    del umbral (`a03447a`) y el de `falabella_family` (en curso con otro
    agente) para un solo build+deploy.

LO QUE **NO** HAY QUE HACER
  * **No toques `scrapers/http.py`** — no hace falta, ya está confirmado.
  * **No implementes la vía 3.** El dueño la dejó para después.
  * **No reabras las vías 1, 4 ni 5** — 4 y 5 ya están hechas; 1 es
    no-acción.
  * **No toques** `scrapers/runner.py`, `scrapers/stores/shopify_family.py`,
    `scrapers/stores/falabella_family.py`, `scrapers/base.py`,
    `curation/ranker.py`.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Barré el número justo antes, nunca con `ls`:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

Honestidad 100%, cero condescendencia. Español, directo, sin preámbulos.
```
