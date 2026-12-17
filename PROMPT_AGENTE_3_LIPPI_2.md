# Prompt — agente 3, Lippi: el 429 está confirmado. Escrito el 2026-11-18 ~12:00 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente del **presupuesto de requests de Lippi** en OfertasCL. Tu tanda
anterior está mergeada a `main`, desplegada y **contestó la pregunta**. Esta tanda
es el paso 2 de tu propia recomendación.

🔴 **No toques**: `scrapers/stores/lider.py` (es del agente 2),
`scrapers/runner.py` ni `tests/test_runner_canary.py` (son de
`feat/magento-canario`), ni migraciones de otras tiendas.

Worktree nuevo, desde `main` ya integrado:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lippi2 -b feat/lippi-429 main
    cd ../ofertoon-lippi2

Nunca en `~/servicios/ofertoon`. Commiteá seguido. Base de test propia
(`ofertas_test_lippi2`), un `pytest` a la vez.

🟢 LO QUE TU CAMBIO CONTESTÓ — medido el 18-nov sobre las pasadas nuevas
Tu `(último: ...)` funcionó exactamente como lo diseñaste:

    121 de 121 corridas falladas de Lippi: HTTP 429
    ejemplo: "...products.json?limit=250&page=1: agotados 3 reintentos (último: HTTP 429)"

**No es timeout, no es 503, no es transporte: es 429 en el 100% de los casos.**
Tu paso 1 costó cero requests a la tienda y cerró la pregunta que 722 corridas
previas no podían contestar. **Tu paso 2 queda habilitado.**

Y el mismo cambio encontró algo que no estaba en el encargo: **Lippi no es la
única tienda con 429.** En las mismas pasadas:

    lippi       HTTP 429                  121
    rockford    HTTP 429                    4
    prat        HTTP 429                    3
    tecnoplaza  transporte: ReadTimeout      1

`prat` está en la familia Shopify y `tecnoplaza` aparece con una causa distinta
—o sea el cambio **discrimina**, que era el punto—. Si el flag sirve, la pregunta
de si corresponde también a `rockford` y `prat` es parte de tu informe, **no de tu
decisión**: 4 y 3 fallas por pasada no son 121, y el criterio puede ser otro.

⚠️ **Y una corrección mía, que es una trampa reutilizable**: estuve a punto de
reportar que tu cambio no había funcionado, porque medí con
`left(sr.error, 110)` y la URL de Lippi ocupa ~100 caracteres — **el truncado
cortaba exactamente en `agotados 3` y se leía igual que "el status no aparece"**.
Este repo ya tiene una rama llamada `fix/alerta-truncada`. Si una medición parece
decir que algo no se escribió, **primero mirá si tu propia consulta lo está
cortando.**

TU TAREA: prender el flag en Lippi, medirlo, y entregar el número
En este orden.

**(1) El cambio es de una línea, y arrastra tu propio test.**
`skip_retry_on_429 = True` en `LippiAdapter`. Eso **hace fallar
`test_ninguna_tienda_de_la_familia_lo_tiene_prendido`**, que es exactamente para
lo que lo escribiste: la guarda funciona (lo verifiqué mutando el flag, fallan 2
tests). Así que el test pasa a afirmar lo nuevo —**solo Lippi lo tiene prendido, y
las otras 52 no**— sin perder la guarda. El test que importa no es el que dice
"nadie lo prende": es el que dice **"nadie más que Lippi"**.

**(2) Medí contra la serie, no contra una pasada.** El rango post-quiebre va de
**379 a 1.623 items por pasada**, así que una pasada no distingue el efecto del
ruido — lo escribiste vos y es la regla que más caro salió en este repo
(*"una pasada no es una serie"*). El estado de referencia, medido el 18-nov:

    llaves de Lippi: 75 (la 76 desactivó una)
    ultimas 2 pasadas: ~10-11 llaves ok por pasada, ~590 items por pasada
    las dos estables 9/9 siguen siendo `botines` (~294 items) y `botas` (~18)
    pre-quiebre: 63 de 76 llaves ok, ~3.470 items por pasada

Lo que hay que medir después de prenderlo: **llaves ok por pasada**, **items por
pasada**, y **qué pasa con las llaves que estaban en 1/9 y 2/9** — que es
justamente lo que dijiste que no se podía saber sin prenderlo.

**(3) Reportá también si NO recupera nada.** Vos mismo marcaste que el flag baja
la huella 3,2× pero **no está demostrado que recupere una llave**, porque eso
dependía del lazo que tu test por quintiles refutó en su versión intra-pasada. Si
el límite es por ventana larga, el flag puede recuperar todo o nada. **"Bajó la
huella y no recuperó ninguna llave" es un resultado completo** y además es
información que decide el camino siguiente (pedir feed).

LO QUE **NO** HAY QUE HACER
  * 🔴 **No sondees Lippi a mano.** Ni una vez. Está contestando 429 y cada sonda
    empeora el problema. Todo lo que necesitás sale de la pasada que ya corre.
  * 🔴 **No desmapees llaves.** Sigue vigente: el conjunto que falla **rota**, y
    40 llaves están vivas y hambreadas. Desmapear congela una pérdida reversible.
  * **No bajes el `rate_limit_rps`.** Ya pasó: perseguir un 429 bajando el rps
    costó dos corridas y **el 429 era por headers**.
  * **No prendas el flag en `rockford` ni en `prat`** en esta tanda: medí y
    reportá, la decisión es del dueño.
  * **No apliques migraciones** ni reinicies el scraper o el publisher. El scraper
    corre con la imagen del 17-nov 15:52 y despierta solo; **`--once` no
    corresponde** —agrega ~2 h de tráfico contra 53 tiendas—. Si tu cambio necesita
    estar vivo para medirse, **decilo y pedilo**: el despliegue lo coordina otro.
  * **No pegues a la misma tienda desde dos procesos**: el `RateLimiter` es por
    proceso, y así se perdieron dos corridas de Lippi.

CONTEXTO QUE IMPORTA PARA LA URGENCIA
Lippi **publica** (`publish_enabled = TRUE`) y tenía **1.173 listings en
exactamente 9 días con stock**: con el piso en 10, los que sigan faltando no
cruzan. Cada pasada en 429 es historia que no se acumula. Pero **no corras**: el
dueño decide si se prende, y una medición apurada de una sola pasada no le sirve
para decidir.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Probablemente no te haga falta: esto es código. Si igual, barré el número **justo
antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep -oE '^[0-9]+'` contesta
vacío, que se lee igual que "no hay migraciones"). Aplicadas **74**, máximo en
disco **76 → libre el 77**. Huecos a propósito: la **49** nunca se escribió y la
**71** (Autoplanet) está en pausa sin mergear. **El número se vence en minutos.**

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje** — y verificá que tu propia consulta no
    esté truncando el efecto.
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.** La
    forma barata: **rompé el código en disco** y mirá si la suite se queja.
  * **Una pasada no es una serie.**
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output; si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta.** Tus dos correcciones de la tanda anterior
    —el 1,7× contra mi 4×, y el lazo— **eran las dos correctas**: seguí así.
  * Español, directo, sin preámbulos.
```
