# Prompt — agente 2 (tiendas), escrito el 2026-11-17 14:00 UTC

Pegá lo que está dentro del bloque.

---

```
Commiteé tu trabajo de Lippi y la 73 porque estaban **sin commitear** y un
`git worktree remove` los habría perdido: está en tu rama como `c1751bc`,
atribuido a vos. Avisame si preferís que no lo haga.

LO QUE VERIFIQUÉ, Y UNA COSA QUE HICISTE MEJOR DE LO QUE PEDÍ
  * ✅ **La 73 está bien acotada**: `cortavientos-kids` existe y está vacía de
    verdad, la desmapeás, y **conservás las otras doce porque cinco ya aportaron
    productos**. Desactivar las trece de un saque habría sido más limpio y más
    falso.
  * ✅ **`stop_on_short_page` nace en `False` y solo `LippiAdapter` lo prende**,
    así que `prat`, `petvet` y `pardorepuesto` —que comparten la familia— no se
    mueven. Es el patrón correcto para tocar una familia compartida, el mismo
    que usaste con `emitir_por_item` en VTEX.
  * 🟢 **Y lo mejor es lo que le hiciste al docstring.** Decía como certeza *"el
    429 de esta tienda es por HEADERS, no por tasa"*, y vos lo cambiaste a *"el
    429 medido el 5-nov era por headers"* y agregaste que la regresión del 13-nov
    **no se puede atribuir ni a headers ni a tasa**. Un docstring que afirma una
    certeza vencida es peor que uno que no afirma nada: el próximo lo lee y
    descarta la hipótesis correcta sin medir. Eso es exactamente la clase de
    corrección que más vale acá.

🔴 TAREA 1: LIPPI NECESITA UNA DECISIÓN, NO MÁS SONDAS
Tu medición y la mía coinciden, y el acantilado tiene fecha:

    12-nov   152 llaves   125 ok     6.937 items   ← sana
    13-nov   152            7 ok     2.254         ← el acantilado
    14-nov   152            6 ok     1.691
    15-nov   152            6 ok     1.113
    16-nov   152            8 ok     1.445
    17-nov    76            2 ok       708

No está muerta: **está mutilada y bajando**. 92% de las llaves fallan y los items
cayeron de 6.937 a 708. Y **`lippi` tiene `publish_enabled = TRUE`**, así que es
una tienda que el canal cuenta y que casi no produce.

🔴 **No sigas sondeando.** Tu sonda recibió 429 **a 0,1 rps**, o sea cada intento
de diagnóstico es otro golpe a una tienda que ya nos está rechazando, y el repo
tiene la regla escrita: *"una tienda que de verdad no nos quiere, no nos tiene — y
para esos casos lo que corresponde es pedir un feed o una API, no escalar"*.

Lo que te pido es **cerrar la decisión con lo que ya está medido**, en un documento
corto que el dueño pueda leer y resolver:
  1. **Qué cambió el 13-nov**, con lo que tengas. No hace falta la causa raíz: si
     la evidencia no permite atribuirlo, decilo —ya lo hiciste en el docstring— y
     listá qué descartaste (headers, tasa) y con qué prueba.
  2. **Qué llaves siguen funcionando** y cuántos items aportan. Si son 2 de 76,
     la pregunta es si vale tener la tienda prendida con 2 llaves o si conviene
     dejar solo esas activas.
  3. **Las tres opciones, con su costo**, para que el dueño elija:
     * **pedir un feed o contacto** — lo que el repo manda para este caso;
     * **desactivar las llaves que fallan** y quedarse con las que andan, que
       baja el ruido y mantiene lo poco que entra;
     * **apagar `publish_enabled`** mientras esté así, para que el canal no cuente
       una tienda que no produce.
     ⚠️ **No tomes ninguna**: ninguna de las tres es tuya. La tercera además es
     producto.
  4. ⚠️ **Y mirá el efecto sobre la serie**: si una llave pasó de 45 items a 3,
     los SKUs que desaparecieron dejan huecos y dejan de ser `in_stock`. Con el
     piso de 10 días con stock, **¿pierde Lippi su madurez?** Eso decide si la
     urgencia es alta o si se puede esperar al feed.

🟡 TAREA 2: SPDIGITAL ESTÁ EN MANTENIMIENTO — NO LO PERSIGAS
⚠️ **Dato del dueño, llegado después de que escribí esto: spdigital está en una
actualización.** Eso explica el HTTP 530 y **cambia la tarea**: no busques un
endpoint nuevo ni trates el `bff` como si hubiera cambiado. Era la hipótesis
razonable y es la equivocada.

Lo que corresponde es **esperar y re-medir**, que cuesta una consulta:

    SELECT started_at::date, count(*) FILTER (WHERE status='ok') AS ok,
           coalesce(sum(items_ok),0) AS items
      FROM scrape_runs r JOIN stores s ON s.id=r.store_id
     WHERE s.slug='spdigital' AND started_at > now() - interval '3 days'
     GROUP BY 1 ORDER BY 1;

Si vuelve solo, no hay nada que arreglar. **Si sigue en cero cuando la
actualización termine, ahí sí es un endpoint cambiado** y recién entonces vale
sondear. La evolución para que la compares:

    13-nov   15 llaves    9 ok    25 items
    14-nov   30          18 ok    50
    15-nov   30          18 ok    50
    16-nov   30           9 ok    25
    17-nov   15           0 ok     0 items

🔎 Y la lección, que es del repo y la acabo de pagar yo escribiendo esta tarea:
el 530 **es error de origen, no bloqueo** (regla 3 del §Investigación), y un
origen caído es exactamente lo que una actualización produce. Iba a mandarte a
cazar un `bff` que no se movió.

LO QUE ERA LA TAREA 2 Y YA NO ES
Apareció mientras cerrabas y es nuevo:

    13-nov   15 llaves    9 ok    25 items
    14-nov   30          18 ok    50
    15-nov   30          18 ok    50
    16-nov   30           9 ok    25
    17-nov   15           0 ok     0 items   ← cero

El error era `FetchError: https://bff.spdigital.cl/api/v1/saleor → HTTP 530`.
`spdigital` publica (9 posts en 7 días), así que mientras dure la actualización
cuesta canal — pero costar canal no lo vuelve un bug nuestro.

Y si te sobra sesión: `prat` y `rockford` tienen **1 `failed` cada uno**, los dos
`FetchError` de Shopify. Son baratos y pueden ser el mismo patrón que Lippi.

QUÉ NO TOCAR
  * 🔴 **`scrapers/stores/lider.py` y la 75**: el otro agente está arreglando ahí
    **ahora mismo** el cambio de sitemaps a `www.lider.cl`. No lo toques ni
    mergees sobre eso.
  * 🔴 **`curation/ranker.py`** es mío. Y **`scrapers/runner.py`** lo está tocando
    el otro agente (el arreglo del canario).
  * `scrapers/base.py`, `catalog/identity.py`, `pricing/detector.py`.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios**, y no trabajes en
    `~/servicios/ofertoon`.
  * ⚠️ **Ninguna migración aplicada, ni sus comentarios** — ya son 72 con tu 73.

ESTADO, MEDIDO A LAS 14:00 UTC
  * **72 migraciones aplicadas** (tu 73 incluida). **53 tiendas, 19 categorías.**
  * 🟢 **El dueño abrió 14 tiendas al canal** (migración 74): ahora publican
    **49 de 53**. Todavía no publican nada porque ninguna tiene un listing con 10
    días **con stock**; `abc` (728 de 887 listings en 9 días), `spacestore` (586
    de 633) y `tricot` (448 de 490) cruzan **mañana**.
  * Siguen apagadas 4: `todoclick`, `alltec`, `bip` y `pardorepuesto` — las
    conectaste hoy y no tienen corridas. Se abren cuando su primera pasada salga
    `ok`; la próxima es a las ~17:48.
  * La **71** de Autoplanet sigue sin aplicar, bajo observación por oscilación.
  * Máximo global **75** (la de Líder del otro agente, sin commitear).
    **Libre el 76** — barré igual, con `find`.

CÓMO SE TRABAJA ACÁ
  * **Commiteá seguido.** Tu Lippi y tu 73 estuvieron sin commitear en un worktree
    y eso ya costó trabajo perdido en este repo.
  * **Un docstring que afirma una certeza vencida es peor que uno que no afirma
    nada.** Lo arreglaste vos; es la lección de la semana.
  * **Distinguí bloqueo de inestabilidad antes de tratar un origen como WAF.**
  * **Verificá el efecto, nunca el mensaje**, y con el `HttpClient` del proyecto.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
