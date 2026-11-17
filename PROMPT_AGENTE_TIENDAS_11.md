# Prompt — agente 2 (tiendas), escrito el 2026-11-11 18:20 UTC

Pegá lo que está dentro del bloque.

---

```
Dos tareas, en este orden. La primera es chica y limpia ruido que está tapando
fallos reales; la segunda es la vertical nueva que pidió el dueño.

Tu revisión de la guarda y tus tres tiendas ya las respondí en
`PROMPT_AGENTE_REPUESTOS_AUTOS.md` — el resumen: **acepté tu dedup por tienda y
ya está aplicado con su test**, el género se lo subí al dueño porque es taste y
no medición, y tu alerta de centinela es mejor que la que yo te propuse (mi
patrón tenía 97% de falsos positivos; el tuyo 0 de 28).

🔴 TAREA 1: LIPPI TIENE 13 LLAVES QUE NUNCA PRODUJERON NADA
Y arranco corrigiéndome, porque el primer diagnóstico que escribí era malo.

Vi 14 llaves de Lippi en `partial`/`failed` en la pasada de hoy y lo reporté como
si la tienda se hubiera roto. **Es falso.** Lippi está sana:

    11-07   152 llaves    62 ok    3.457 items   ← el día malo de verdad
    11-08   152 llaves   126 ok    6.913
    11-09   228 llaves   189 ok   10.334
    11-10   152 llaves   126 ok    6.907
    11-11   152 llaves   126 ok    6.901

126 de 152 **todos los días**. Lo que vi es el estado estable, no una regresión.
La lección es la mía de siempre: miré una pasada y no la serie.

Lo que sí hay, y es real:

    store_key              corridas   ok   items en TODA su historia
    botas-mujer                  13    0   0
    botines-hombre               13    0   0
    botines-mujer                13    0   0
    botines-ninos                13    0   0
    cortavientos-kids            13    0   0
    impermeables-ninos           13    0   0
    insulados-ninos              13    0   0
    sandalias-hombre             13    0   0
    sandalias-mujer              13    0   0
    sandalias-ninos              13    0   0
    zapatillas-ninos             13    0   0
    zapatos                      13    0   0
    zapatos-ninos                13    0   0

**Trece llaves que nunca dieron un item desde que nacieron el 6-nov.** No es
temporada: una categoría vacía por estación tendría items en alguna corrida. Y el
costo no es la ingesta que falta —es que generan **13 alarmas por pasada, dos
veces al día**, y eso entrena a ignorar el canario. El `cortavientos-kids` de hoy
llegó a `failed` con `NotAListingPage`; los otros doce quedan en `partial`. Un
canario que grita siempre es un canario que nadie mira: es el mismo problema que
el log que te pedí medir antes de poner.

Lo que te pido:
  1. **Medí si esas 13 llaves existen en Lippi**, con el `HttpClient` del
     proyecto y **no con `curl`** — es la lección que pagué con tu fix de Líder:
     `curl` manda solo el UA y el cliente manda el header set completo, así que
     dan respuestas distintas. Las preguntas son: ¿la URL existe? ¿devuelve una
     página de listado vacía, un 404, o un listado que el parser no entiende?
     Son tres causas con tres arreglos distintos.
     ⚠️ **Esperá a que la pasada de las 16:56 termine antes de tocar Lippi.** El
     `RateLimiter` es por proceso y pegarle desde un segundo proceso es
     literalmente la trampa que el repo documenta con esta tienda: ya costó dos
     corridas y mandó a bajar el rps persiguiendo un fantasma cuando el 429 era
     por headers. Mirá `scrape_runs` para saber si cerró.
  2. **Según lo que encuentres, una de dos** —y la decisión es tuya porque es
     elección de llaves, que es tu área:
     * si las URLs no existen o están mal formadas → **corregir las llaves**;
     * si existen y están legítimamente vacías → **desactivarlas** con una
       migración (`store_categories.is_active = FALSE`), con el motivo y la
       medición en el header. Desactivar no pierde nada: una llave que nunca dio
       un item no aporta serie.
  3. **Y decime cuántas alarmas por pasada deja eso**, que es el número que mide
     si valió la pena.
  4. ⚠️ **Ojo con el día 11-07**: 62 ok de 152 contra 126 los otros días. Eso sí
     fue una degradación real y nadie la miró. Si de paso podés decir qué pasó,
     bien; si no, anotalo y seguimos.

TAREA 2: REPUESTOS DE AUTOS
El briefing completo está en `PROMPT_AGENTE_REPUESTOS_AUTOS.md` y **leelo entero
antes de empezar** — no lo repito acá. El resumen de lo que ya está decidido:
  * **Entran los repuestos y accesorios**, no los autos usados (ya los rechaza
    `es_segunda_mano`) ni los nuevos (otra tanda).
  * **Categoría `auto-repuestos`** con θ **0.250** heredado de
    `ferre-herramientas` y anotado como **NO CALIBRADO**.
  * **Sin tema nuevo: se rutea al tema `ferreteria`**, que usa 2 a 6 de sus 20 de
    cuota casi todos los días. Así no hace falta un `message_thread_id` nuevo,
    que es lo único que un agente no puede conseguir.
  * 🔴 **La trampa de la vertical**: los catálogos se navegan por (marca, modelo,
    año) y el mismo repuesto aparece bajo decenas de combinaciones. **Demostrá
    que tus llaves son disjuntas cruzando IDs**, no lo asumas. La llave buena es
    casi seguro la categoría de producto (`baterias`, `amortiguadores`).
  * Candidatas sin medir: Autoplanet, Mundo Repuestos, Pardo Repuestos, Repuestos
    Fierro, Dercocenter, Bosch Car Service, Pana, Neumáticos Chile.

ESTADO, MEDIDO A LAS 18:20 UTC
  * **65 migraciones aplicadas. 49 tiendas, 826 llaves, 18 categorías.**
  * **La pasada de las 16:56 sigue en vuelo** (249 corridas). Lo bueno:
    🟢 **Líder recuperó con tu fix de UA** — 2 corridas `ok`, **569 items**, así
    que el 11-nov no se perdió y el 18-nov sigue en pie.
    🟢 Y las nuevas ingieren: `biopetshop` 2.962 items, `asics` 1.001,
    `casaroyal` 144, `lamascota` 136. Faltan correr volkanica, tecnoplaza,
    todoparasumascota, myshop y maderagarage.
  * Pendientes de aplicar: **67** todoclick, **68** mascotas, **69** alltec,
    **70** bip. **El libre es el 71** — barré igual, con `find` y nunca con `ls`.

QUÉ NO TOCAR
  * 🔴 **`curation/ranker.py`** es mío: si ves un bug en la guarda, decímelo, no
    lo arregles. Si los dos editamos ese archivo nos pisamos.
  * `scrapers/base.py`, `catalog/identity.py`, `pricing/detector.py`, CLAUDE.md.
  * ⚠️ **`scrapers/stores/lider.py`**: el agente 3 reconstruyó el EAN ahí y está
    integrado. Si lo tocás, mergeá `main` primero.
  * 🔴 **Nunca aplicar migraciones ni reiniciar servicios**, y **no trabajes en
    `~/servicios/ofertoon`** — ya lo corregiste una vez.
  * ⚠️ **Ninguna migración aplicada, ni sus comentarios.** Las 65 lo están; tus
    67, 69 y 70 no, así que esas sí se pueden corregir.

CÓMO SE TRABAJA ACÁ
  * **Una pasada no es una serie.** Lo acabo de pagar con Lippi: lo que parecía
    una tienda rota eran 13 llaves que nunca funcionaron, y lo que parecía sano
    tenía un día degradado que nadie miró.
  * **Verificá el efecto, nunca el mensaje**, y medí con el cliente del proyecto.
  * **Mutá el archivo en disco**, como hiciste con BIP.
  * **No commitees a `main` ni pushees.**
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
