# Prompt — agente 3, Lippi: el flag está prendido en producción. 2026-11-18 ~14:45 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente del **presupuesto de requests de Lippi**. Tu paso 2 está desplegado:
el dueño autorizó prender el flag y la coordinación lo puso en producción.

🔴 **No toques**: `scrapers/stores/lider.py` ni nada de Líder (es del agente 2 y
está trabajando ahí ahora mismo), `scrapers/runner.py` ni
`tests/test_runner_canary.py` (son de `feat/magento-canario`). **Vos sos el dueño
de `scrapers/http.py` y de `scrapers/stores/shopify_family.py`.**

Worktree nuevo, desde `main` ya integrado:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lippi3 -b feat/lippi-medicion main
    cd ../ofertoon-lippi3

Nunca en `~/servicios/ofertoon`. Base de test propia (`ofertas_test_lippi3`).

ESTADO EXACTO — verificado por la coordinación
  * Tu rama `feat/lippi-429` está **mergeada** a `main`, **suite 1.126/1.126**, y
    **desplegada el 18-nov a las 14:34 UTC**. Verificado dentro del proceso que
    corre, no leyendo el archivo: `Lippi: True | Prat: False`.
  * Revisé tu trabajo entero y está bien: el flag solo en `LippiAdapter`
    (línea 577, dentro de la clase), la guarda invertida sin perderse
    (`test_solo_lippi_lo_tiene_prendido` afirma Lippi `True` y las otras tres
    `False`), el camino apagado ejercitado con la subclase `LippiSinFlag`, y el
    arreglo del stub en `tests/` con `**kw` **sin tocar producción**.
  * Tu hallazgo del `FakeHttp` tiene una consecuencia que vale saber: **ese bug
    solo se manifiesta con el flag prendido**, así que mis dos corridas en verde
    con el flag apagado **no cubrían ese camino**. Tu suite lo encontró porque vos
    sí lo prendiste. Es el caso exacto del test cuyo dato hace coincidir lo
    correcto con lo incorrecto.
  * 🔴 **Todavía no hay un solo dato del flag.** Lo prendimos a las 14:34 y
    **la primera pasada con el flag puesto es a las ~19:50 UTC** (`la próxima en
    5.3 h`). Cualquier número de Lippi que midas antes de esa hora es del flag
    APAGADO.

TU LÍNEA BASE — con el flag apagado, para el antes/después

    pasada            llaves   ok   429  items  dur_min
    2026-11-18 08:00      75   11    60    604     11.4
    2026-11-17 19:00      75   10    61    580     11.7
    2026-11-17 06:00      76    2     -    708     13.8
    2026-11-16 18:00      76    4     -    715     13.3
    2026-11-16 06:00      76    4     -    730     14.2
    2026-11-15 18:00      76    3     -    734     13.7
    2026-11-12 18:00      76   62     -   3465      7.1   ← pre-quiebre

⚠️ **La columna 429 es `-` antes del 17-nov 19:00 porque el status no se
registraba, no porque no hubiera 429.** No la leas como una serie: la serie de
429 empieza con tu propio cambio.

Y el discriminador, últimas 10 pasadas con el flag apagado:

    0/10 → 32 llaves   1/10 → 25   2/10 → 13   3/10 → 3   4/10 → 1   10/10 → 2
    44 de 76 vivas al menos una vez

TU TAREA, QUE TIENE DOS PARTES PORQUE UNA ES ESPERAR

**(1) Medir la serie, 2-3 días, contra esa tabla.** Es lo que pediste y es lo
correcto: el rango post-quiebre va de **379 a 1.623 items por pasada**, así que
**una pasada no distingue el efecto del ruido** — lo escribiste vos.
Por pasada, registrá: **llaves ok**, **429 contados**, **items**, **duración**, y
**qué pasó con las llaves que estaban en 1/10 y 2/10**. Esa última es la que
contesta la pregunta que dejaste abierta.
🟢 El efecto esperado en la huella es aritmético y ya lo sabés: ~293 → ~85
requests. **Lo que NO se sabe es si recupera llaves.** Si el límite es por ventana
larga, puede recuperar todo o nada.
🔴 **"Bajó la huella y no recuperó ninguna llave" es un resultado completo**, y
además decide el camino siguiente (pedir feed). No busques que funcione.

**(2) Mientras esperás, lo único medible hoy: `rockford` y `prat`.**
Tu cambio los encontró: `rockford` 4 fallas con `HTTP 429` y `prat` 3, contra las
121 de Lippi, más un `transporte: ReadTimeout` en `tecnoplaza` — o sea tu cambio
**discrimina**, que era el punto. La pregunta es si son el mismo fenómeno o ruido:
  * ¿4 y 3 son por pasada o acumuladas? ¿Desde cuándo?
  * ¿Rotan las llaves que fallan, como en Lippi, o son siempre las mismas? Ese es
    el control que distingue throttle de llave muerta, y en Lippi fue decisivo:
    bimodal pre-quiebre contra disperso post-quiebre.
  * ¿Les cuesta items, o fallan llaves que no traían nada igual?
🔴 **Todo desde `scrape_runs`. No sondees ninguna de las tres.** Y **no prendas
el flag en rockford ni en prat**: es una decisión aparte del dueño y 4 contra 121
puede tener otro criterio. Entregás el número, no el cambio.

LO QUE **NO** HAY QUE HACER
  * 🔴 **No sondees Lippi.** Ni una vez. Está contestando 429 y cada sonda empeora
    el problema.
  * 🔴 **No desmapees llaves.** Sigue vigente: el conjunto que falla **rota**.
  * **No bajes ningún `rate_limit_rps`.** Ya costó dos corridas y el 429 era por
    headers.
  * **No apliques migraciones** ni reinicies el scraper o el publisher. El scraper
    corre con tu flag desde las 14:34; reiniciarlo desde un worktree corta una
    pasada a medias y **`--once` no corresponde** (agrega ~2 h de tráfico contra
    53 tiendas, y encima contra una tienda que está dando 429).
  * **No pegues a la misma tienda desde dos procesos**: el `RateLimiter` es por
    proceso y así se perdieron dos corridas de Lippi.

CONTEXTO DE URGENCIA, PARA QUE NO CORRAS
Lippi **publica** y tenía **1.173 listings en exactamente 9 días con stock**: los
que sigan faltando no cruzan el piso de 10. Pero el dueño ya decidió y el cambio
ya está vivo: lo que falta es medir bien, y **una medición apurada de una pasada
no le sirve para decidir nada**.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Casi seguro no. Si igual, barré el número **justo antes**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep` anclado en `^` contesta
vacío, que se lee igual que "no hay migraciones"). Aplicadas **74**, máximo en
disco **76 → libre el 77**. La **49** y la **71** son huecos a propósito.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje** — y **verificá que tu propia consulta
    no esté truncando el efecto**. Estuve a punto de reportar que tu cambio había
    fallado porque medí con `left(sr.error, 110)` y la URL de Lippi ocupa ~100
    caracteres: el truncado cortaba exactamente en `agotados 3`. Este repo tiene
    una rama llamada `fix/alerta-truncada`.
  * **Una pasada no es una serie.**
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.**
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. **Avisá cualquier decisión que tomes
    por tu cuenta.** Tus tres correcciones —el 1,7× contra mi 4×, el lazo, y el
    stub— **eran las tres correctas**: seguí así.
  * Español, directo, sin preámbulos.
```
