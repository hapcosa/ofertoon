# Prompt — agente 3, presupuesto de requests de Lippi. Escrito el 2026-11-17 15:25 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente del **presupuesto de requests de Lippi** en OfertasCL. Cerraste bien
tu tanda de Líder —el camino `browseshelf` quedó descartado con evidencia y con
solo 4 requests— y **Líder pasó a otro agente**: no la toques más,
`scrapers/stores/lider.py` ya no es tuyo.

🔴 **No toques**: `scrapers/stores/lider.py` (es del agente 2 ahora),
`scrapers/runner.py` ni `tests/test_runner_canary.py` (son de
`feat/magento-canario`), ni migraciones que desactiven `store_categories`. Vas a
tocar **`scrapers/http.py`, que es infraestructura compartida por las 53
tiendas**: leé abajo cómo, porque el cómo no es negociable.

Trabajás en tu worktree nuevo, desde `main` ya integrado:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lippi -b feat/lippi-presupuesto main
    cd ../ofertoon-lippi

Nunca en `~/servicios/ofertoon`. Commiteá seguido.

PRIMERO: leé de `CLAUDE.md` las §Reglas y §Pasos 1, y de `TRAMPAS.md` las secciones
**A, B, C, D**. No leas los archivos enteros. Y leé
`research/2026-11-17/LIPPI_decision.md`, que es el estado previo.

EL DIAGNÓSTICO, MEDIDO POR LA COORDINACIÓN EL 17-NOV — partí de acá
El traspaso decía que Lippi "perdió llaves". **Es falso, y el control lo prueba.**

El quiebre es **una sola pasada**: `11-12 18:00` cerró con **62 de 76** llaves ok
y 3.465 items; `11-13 06:00` cerró con **4 de 76** y 1.623.

En cuántas de las 9 pasadas posteriores cada llave trajo items:

    post-quiebre: 0/9 → 34 llaves · 1/9 → 24 · 2/9 → 13 · 3-4/9 → 3 · 9/9 → 2
    pre-quiebre : 0/9 → 13 llaves · 9/9 → 63            (bimodal perfecta)

Pre-quiebre es **bimodal**: 63 sanas y 13 que nunca funcionaron. Post-quiebre está
**disperso**, y **42 de las 76 llaves trajeron items al menos una vez**. Una
colección borrada falla **siempre**; esto falla **por pedido**. Las llaves están
vivas: nos están limitando.

**Y hay un lazo que se retroalimenta.** `scrapers/http.py:138` tiene **429 dentro
de `RETRYABLE_STATUS`** y `:186` tiene **`max_retries = 3`** → 4 intentos por URL
que falla. Con ~71 llaves fallando, la pasada le manda a Lippi
**≈ 71×4 + 5 ≈ 290 requests**, contra ~70 cuando estaba sana: **la pasada rota le
pega ~4× más que la pasada buena**. Duración medida 13,2-14,2 min por pasada,
consistente con eso. El throttle genera reintentos y los reintentos sostienen el
throttle.

Contexto de por qué importa: Lippi **tiene `publish_enabled = TRUE`** y
**1.173 de sus listings están en exactamente 9 días con stock** — con el piso en
10, si siguen faltando no cruzan nunca. Las dos únicas llaves estables son
`botines` (294 items/pasada) y `botas` (18).

TU TAREA
**Bajar la huella de requests sobre Lippi sin perder una sola llave, y medirlo.**

En este orden:

**(1) Confirmá que es 429 y no otra cosa.** El error persistido dice
`FetchError: ...products.json?limit=250&page=1: agotados 3 reintentos` y **no
guarda el status**. Hoy la evidencia de 429 viene de una sonda de otro agente a
0,1 rps, no de producción. Hacé que el status quede registrado —o medilo de otra
forma— **antes** de diseñar el arreglo. Si resulta que no es 429 sino timeouts, el
arreglo es otro y el informe lo dice.
🔴 **No sondees Lippi a mano para averiguarlo.** Cada sonda empeora el problema:
ya recibió 429 a 0,1 rps. Lo que necesitás sale de la pasada que ya corre.

**(2) Implementá el cambio detrás de un flag de clase con default `False`.**
Ese es **el patrón obligatorio de este repo para tocar una familia compartida**:
una constante de clase que **solo Lippi prende**, de modo que las otras 52 tiendas
no cambien de comportamiento. `vtex_family` y `shopify_family` ya se tocaron así y
salió bien.
El cambio candidato es **no reintentar 429** (o back-off duro con tope) para la
tienda que lo prenda. Baja la huella ~4× sin desmapear nada.

**(3) Probá el antes/después sobre los fixtures.** Exigencia explícita: comparar
la salida del cliente viejo contra el nuevo y **demostrar que las tiendas sanas no
se mueven**. Un test que solo ejercita Lippi no alcanza: necesitás el caso de
control de una tienda con el flag apagado.
La forma barata de saber si tu test existe: **rompé el código en disco** y mirá si
la suite se queja. Si no se queja, el test no existe.

**(4) Medí y reportá el número**, no la intención: requests por pasada antes y
después, y qué pasa con las llaves que hoy están en 1/9 y 2/9.

LO QUE **NO** HAY QUE HACER
  * 🔴 **No desmapees llaves de Lippi.** "Desmapear las que fallan" **no es una
    acción coherente**: el conjunto que falla **rota en cada pasada**, y 40 llaves
    están vivas y hambreadas. Desmapearlas congelaría una pérdida reversible. La
    migración 76 del otro agente conservó las 7 llaves de Lippi a propósito y hace
    bien.
  * **No prendas el flag en producción.** Lo escribís con default `False` y el
    dueño decide. Un cambio de este tipo **es una decisión de producto**: se mide,
    se reporta y la toma él.
  * **No bajes el `rate_limit_rps` de Lippi persiguiendo el síntoma.** Ya pasó:
    perseguir un 429 bajando el rps hizo perder dos corridas, y **el 429 era por
    headers**.
  * **No apliques migraciones** ni reinicies el scraper o el publisher. El scraper
    ya corre con la imagen nueva y despierta solo; **`--once` no corresponde**.
  * **No pegues a la misma tienda desde dos procesos**: el `RateLimiter` es por
    proceso, así que dos agentes a 0,33 rps pegan a 0,66 y la tienda contesta 429.
    **Ya se perdieron dos corridas de Lippi exactamente así.**

SI VAS A ESCRIBIR UNA MIGRACIÓN
Probablemente no te haga falta: esto es código, no datos. Si igual la necesitás,
barré el número **justo antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep` anclado en `^` contesta
vacío, que se lee igual que "no hay migraciones"). Máximo aplicado **76 → libre el
77**; la **49** y la **71** son huecos a propósito. **El número se vence en
minutos.**

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.** Un
    test cuyo dato hace coincidir lo correcto con lo incorrecto documenta una
    intención y no verifica nada.
  * **Una pasada no es una serie.** El diagnóstico de arriba salió de 18 pasadas,
    no de una; si vas a afirmar que algo cambió, mostrá la serie.
  * **Un veredicto tiene fecha.**
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output; si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
