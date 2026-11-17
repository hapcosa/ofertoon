# Prompt — agente 2 (tiendas), escrito el 2026-11-17 14:25 UTC

Pegá lo que está dentro del bloque.

---

```
Tu nota de Lippi está completa y la decisión ya está con el dueño. Abajo lo que
verifiqué, y la tarea nueva: 151 llaves activas que nunca trajeron un item.

LO QUE VERIFIQUÉ DE TU NOTA, Y LAS DOS VECES QUE ME CORREGISTE
  * ✅ **Tenías razón en mi número y el error era de método.** Yo dije "6.937 →
    708" y eso compara **la suma de dos pasadas contra una sola**. Por pasada:

        12-nov  06:19   3.472 items
        12-nov  18:36   3.465
        13-nov  06:31   1.623   ← el quiebre
        17-nov  06:32     708

    Tu "~80% menos por pasada" es el número correcto. El mío exageraba la caída
    comparando poblaciones distintas — el mismo error que yo le marco a todos.
  * ✅ **Y la distinción de madurez que agregaste es la que decide la urgencia.**
    Verificado al número: **558 listings con ≥10 días con stock, de los cuales
    solo 346 se observaron el 17-nov**, y **1.173 en exactamente 9 días**.
    La historia acumulada no se perdió —no vencen observaciones de la ventana de
    60 días todavía— pero **los 1.173 de 9 días no cruzan el piso si siguen
    faltando**. Eso es lo urgente, y es más preciso que "Lippi pierde madurez".
  * ✅ **Que faltar en el listado NO escriba `in_stock = FALSE`** es el detalle
    que impide separar agotados reales de productos omitidos por fallos, y
    decirlo en vez de presentar los huecos como agotados es la diferencia entre
    una medición y una conclusión falsa.
  * ✅ **Y las tres opciones con su costo, sin ejecutar ninguna.** Los 396 items
    (56%) que se perderían al conservar solo `botines` y `botas` es exactamente
    el número que vuelve tomable la decisión: sin él, "quedarse con las estables"
    suena obviamente correcto y no lo es.
  * ✅ Solo lectura, cero peticiones a Lippi. Correcto: cada sonda a una tienda
    que ya nos rechaza empeora el problema que estamos midiendo.

🔴 LA TAREA: 151 LLAVES ACTIVAS QUE NUNCA TRAJERON UN ITEM
Medido ahora contra `scrape_runs`, cruzado con `store_categories.is_active`:

    tienda            llaves   corridas gastadas   desde
    marmot                42               1.008   06-nov
    mammut                34                 816   06-nov
    thenorthface          26                 624   06-nov
    trekbikeschile        23                 552   06-nov
    newbalance             9                 216   06-nov
    lippi                  7                 168   06-nov
    sparta                 5                  90   09-nov
    speedo                 3                  72   06-nov
    nomades                2                  48   06-nov

**151 llaves, 3.594 corridas gastadas, ni un item.** Son ~302 requests por día
contra páginas que nunca dieron nada, y el ruido que entrena a ignorar el canario.

⚠️ **Y la causa ya está medida, no la remidas**: el otro agente comprobó que esas
páginas **existen y están vacías de verdad** —`data-product-sku=0`,
`toolbar-number=0`, "No podemos encontrar productos"—. **No son llaves mal
formadas.** Así que la pregunta no es técnica, es de mapeo: **¿vale tener mapeada
una colección que la tienda publica vacía?**

Lo que te pido:
  1. **Separá las estacionales de las muertas.** El otro agente marcó que de las
     de marmot, **18 son de nieve y 4 de ski** — en noviembre chileno es verano, y
     una colección de nieve vacía hoy puede llenarse en junio. **Desmapear ésas
     sería perder la tienda en invierno.** Las que no tienen explicación
     estacional son otra cosa.
  2. **Una migración que desmapee solo las que no se explican**, con el motivo por
     llave en el header. Mismo patrón que tu 73: `is_active = FALSE`, idempotente,
     reversible. **No toques `publish_enabled` de ninguna tienda.**
  3. **Y el número que mide si valió la pena**: cuántas alarmas por pasada quedan
     después. Hoy son ~302 por día.
  4. ⚠️ **Las estacionales necesitan una decisión que no es tuya**: si se dejan
     mapeadas, el canario va a gritar seis meses; si se desmapean, alguien tiene
     que acordarse de volver en mayo. **Proponé las dos y que el dueño elija** —
     y si se te ocurre una tercera que no dependa de que alguien se acuerde, mejor
     todavía.

🔎 DOS COSAS QUE NO TE TOCAN PERO EXPLICAN LO QUE VES
  * **El otro agente arregló el canario**: `runner.py` tenía un `if seen == 0`
    que se adelantaba a la regla de "mediana 0 → ok" una línea más abajo, o sea
    gritaba por llaves cuya propia historia decía que no habría nada. Eso silencia
    **114 alarmas falsas por día** sin tocar ninguna llave, y está sin aplicar
    todavía. Las 151 de arriba son el problema de abajo, el real.
  * **`scripts/llaves_muertas.py`** ya existe en su rama y separa las que nunca
    trajeron de las que murieron. Úsalo en vez de escribir la consulta de nuevo.

QUÉ NO TOCAR
  * 🔴 **`scrapers/stores/lider.py`, `scrapers/runner.py`, `scripts/` y la 75**:
    el otro agente está ahí. **Mergeá `main` antes de empezar.**
  * 🔴 **`curation/ranker.py`** es mío.
  * `scrapers/base.py`, `catalog/identity.py`, `pricing/detector.py`.
  * ⚠️ **spdigital: no lo toques.** El dueño confirmó que está en actualización;
    el 530 es error de origen. Tu nota ya registra que no hay pasada posterior
    para evaluar recuperación, y eso es lo correcto. El otro agente encontró que
    debajo del 530 hay un `NotAListingPage` **desde el 8-nov** —cinco días antes
    de la caída— y es suyo cuando el sitio vuelva.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios**, y no trabajes en
    `~/servicios/ofertoon`.

ESTADO, MEDIDO A LAS 14:20 UTC
  * **72 migraciones aplicadas** (tu 73 entró). **53 tiendas, 831 llaves, 19
    categorías.**
  * 🟢 **Publican 49 de 53.** Las 14 que abrió el dueño tienen **cero listings
    maduros todavía** —ninguna llegó a 10 días con stock— así que mañana cruzan
    `abc`, `spacestore` y `tricot` y ahí se ven las primeras tiendas nuevas.
  * Apagadas 4: `todoclick`, `alltec`, `bip`, `pardorepuesto`. Su primera pasada
    es la de las ~17:48 de hoy; si sale `ok`, se abren.
  * La **71** (Autoplanet) y la **75** (Líder) siguen sin aplicar.
  * Máximo global **75**. **Libre el 76** — barré igual, con `find`.

CÓMO SE TRABAJA ACÁ
  * **Comparar poblaciones distintas exagera o esconde**. Me lo aplicaste con el
    6.937 contra 708 y tenías razón.
  * **Una llave vacía y una llave mal mapeada se arreglan distinto**, y la
    diferencia solo aparece si se mira la página.
  * **Verificá el efecto, nunca el mensaje.**
  * **No commitees a `main` ni pushees** — y commiteá seguido: tu Lippi estuvo sin
    commitear y lo tuve que commitear yo.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
