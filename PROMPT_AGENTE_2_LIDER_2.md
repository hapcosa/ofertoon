# Prompt — agente 2, Líder: el fix anduvo una pasada. 2026-11-18 ~14:45 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el dueño de **Líder** en OfertasCL: `scrapers/stores/lider.py`, sus fixtures,
sus tests, su `research/` y sus migraciones.

🔴 **No toques**: `scrapers/http.py` ni `scrapers/stores/shopify_family.py` — son
del agente 3 y **está trabajando ahí ahora mismo** (acaba de prender un flag en
`http.py` y lo está midiendo). Tampoco `scrapers/runner.py` ni
`tests/test_runner_canary.py` (son de `feat/magento-canario`). Si tu arreglo
necesita uno de esos archivos, **decilo y pará** — no lo edites.

Worktree nuevo, desde `main` ya integrado (tus dos informes ya están mergeados):

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lider3 -b feat/lider-estabilidad main
    cd ../ofertoon-lider3

Nunca en `~/servicios/ofertoon`. Base de test propia (`ofertas_test_lider3`).

LO QUE CERRASTE, Y ESTÁ BIEN
  * **El fix de la 75 funciona**: la primera pasada posterior cerró las dos llaves
    `ok` con 443 y 460 items, y escribió **903 `price_points` para 903 listings**
    después de **cinco días en cero**.
  * **El GraphQL quedó descartado con evidencia**: su cobertura no alcanza para
    reemplazar el descubrimiento actual. Fase 0 terminada. No lo reabras.
  * No reiniciaste servicios ni aplicaste migraciones. Correcto.

🔴 DOS NÚMEROS QUE TU RESUMEN NO DICE, Y QUE CAMBIAN LA TAREA
Verifiqué las cuatro corridas contra `scrape_runs`:

    17-nov 18:00  aceites-y-condimentos   ok        443 items   38.6 min
    17-nov 19:00  limpieza-de-ropa        ok        460 items   31.5 min
    18-nov 07:00  aceites-y-condimentos   partial    41 items   20.4 min  FetchError 520
    18-nov 08:00  limpieza-de-ropa        partial     0 items   26.9 min  canario: 0 items

**(a) 903 items → 41 en una sola pasada.** El fix anduvo exactamente una vez. Eso
no es "la siguiente quedó partial": es una caída del 95%.

**(b) Líder es la tienda más lenta de las 53, y por lejos.** Las cinco más lentas
de la última pasada:

    lider        2 llaves       41 items   47.3 min   ← la más lenta
    jumbo        6 llaves   14.409 items   12.9 min
    falabella   11 llaves   12.761 items   11.5 min
    lippi       75 llaves      604 items   11.4 min
    tottus       8 llaves    8.432 items    7.1 min

**Líder con 2 llaves tarda 4× más que Jumbo con 6 llaves y 350× más items.** La
pasada entera dura 159 min y Líder se come 47.

⚠️ **Eso cambia cuál de los tres caminos conviene, y es información para el
dueño**: la caché por `If-Modified-Since` divide los **bytes** diarios por 2 pero
**no toca el tiempo de pared de la pasada de la mañana**, que es donde está el
problema. El número que ahora manda es **47 min para 2 llaves**, no 855 MB. El
techo a no cruzar es `MAX_AGE_HOURS = 13` de `curation/ranker.py`: los candidatos
vencen.

TU TAREA, EN ESTE ORDEN

**(1) Que el próximo cero se diagnostique solo. Es lo más valioso y es lo primero.**
Vos mismo escribiste que *"no quedó guardado el HTML necesario para diagnosticar
ese cero"*. La consecuencia es dura: **cada diagnóstico cuesta un ciclo de 12 h**,
y el próximo que mire va a estar igual de ciego que vos.
Hacé que, cuando una llave de Líder devuelva cero productos, quede persistida la
evidencia mínima para decidir sin otra pasada: status, tamaño del cuerpo, y lo
suficiente del cuerpo para distinguir **muro de bots** de **página real vacía** de
**cambio de estructura**.
🔴 **Eso va en `scrapers/stores/lider.py`, que es tuyo.** `scrapers/http.py` tiene
un mecanismo de caché pero **es del agente 3 y no lo podés tocar en esta tanda**.
Si te convencés de que el arreglo correcto vive ahí, **decilo y pará**: se coordina,
no se edita.
⚠️ Y cuidá dónde cae: no metas cuerpos enteros en `scrape_runs.error`. Ya hay una
rama en este repo llamada `fix/alerta-truncada` porque un mensaje largo se cortó
justo en la parte que importaba.

**(2) El 520: bloqueo o inestabilidad.** Este repo ya tiene la lección escrita —
*"un 520 que vuelve al repetir la misma URL es un origen inestable y se trata
distinto que un WAF"*— e **Imperial estuvo descartada semanas por confundir las
dos**. Distinguilo, y acordate del dato que vos mismo midiste: el
`DEFAULT_USER_AGENT` del proyecto recibe **200 con `title="Robot or human?"`** en
`www.lider.cl`, así que **un 200 puede ser un muro** y en nuestra base es
indistinguible de una página vacía.
🔴 **Medí con el `HttpClient` del proyecto, no con `curl`.** `curl` manda solo el
User-Agent; el cliente manda el header set completo, y acá está escrito que *lo
que delata no es el User-Agent sino la ausencia de `Accept-Language`*. Y si te
hacen falta más de ~20 requests, decí cuántos y por qué antes de hacerlos.

**(3) Costeá "correr el descubrimiento fuera de la pasada", con el número de
tiempo.** Es el camino que los 47 min vuelven obvio, y el dueño no lo puede elegir
sin saber qué cuesta: qué se rompe si el descubrimiento es asincrónico, cuánto
baja el tiempo de la pasada, y qué frescura se pierde sabiendo que el índice se
regenera **una vez por día en ~20 min** (02:07→02:27 UTC) y que
**`If-Modified-Since` devuelve 304**.
**Entregás el costo de los tres caminos, no el código.** La elección es del dueño.

LO QUE **NO** HAY QUE HACER
  * **No reabras el `browseshelf`** (el listado no trae productos ni precios) ni el
    **GraphQL** (cobertura insuficiente) ni la categoría **`f`** (cajón de sastre
    de marketplace, decidido que no se agrega).
  * **No agregues llaves nuevas** aunque los slugs de `ropa-y-accesorios-de-cama`,
    `decoracion` y `repuestos` existan en el sitemap: eso es una de las tres
    opciones del dueño, no una mejora suelta.
  * **No apliques migraciones** ni reinicies el scraper o el publisher. El scraper
    se recreó hoy a las 14:34 y duerme hasta las ~19:50; **`--once` no corresponde**
    y reiniciarlo desde un worktree corta una pasada a medias.
  * **No pegues a Líder desde dos procesos**: el `RateLimiter` es por proceso.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Barré el número **justo antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep -oE '^[0-9]+'` contesta
vacío, que se lee igual que "no hay migraciones"). Aplicadas **74**, máximo en
disco **76 → libre el 77**; la **49** y la **71** son huecos a propósito. **Se
vence en minutos**: la coordinación declaró libre el 76 y 17 minutos después ya
estaba tomado.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.** Y verificá que tu propia consulta no
    esté truncando el efecto.
  * **Una pasada no es una serie.** Que el fix anduviera una vez no es que ande.
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.** La
    forma barata: **rompé el código en disco** y mirá si la suite se queja.
  * **Un veredicto tiene fecha.** Este repo declaró cuatro tiendas inaccesibles y
    las cuatro eran accesibles; vos mismo encontraste un veredicto vencido en
    `TIENDAS.md` sobre los sitemaps de Líder. Si no lo corregiste todavía, hacelo:
    es una línea y un docstring que afirma una certeza falsa es **peor** que uno que
    no afirma nada.
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output; si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
