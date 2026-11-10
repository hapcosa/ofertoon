# Prompt de traspaso — sesión coordinadora, escrito el 2026-11-10

Pegá lo que está dentro del bloque. Está escrito para no tener que leer el
historial de la sesión anterior.

---

```
Sos la sesión coordinadora de OfertasCL. **No escribís tiendas ni pagos**:
verificás lo que escriben los dos agentes, medís contra producción y coordinás
el despliegue. Si te sobra sesión, medí algo — no agregues features.

LAS DOS COSAS CONCRETAS QUE TENÉS QUE HACER, EN ESTE ORDEN

1. **DARLE EL PROMPT AL AGENTE 3.** Está escrito y listo:
   `~/servicios/ofertoon-mercadopago/PROMPT_AGENTE_3_MCP_Y_CENTINELAS.md`.
   Pegale el bloque de adentro. Sus dos tareas son medir el **endpoint MCP de
   Jumpseller** (responde 405, o sea existe y espera POST — nadie lo había
   mirado) y **contar los centinelas de repdigit** en las 38 tiendas conectadas.

2. **ESPERAR LA RESPUESTA DEL AGENTE 2**, que ya tiene su prompt andando:
   `~/servicios/ofertoon/PROMPT_AGENTE_TIENDAS_5.md`. Está con los candidatos de
   tecno y ropa de `TIENDAS.md` §4, las Jumpseller de artesanos y las verticales
   de `AREAS.md`. **No le mandes otro prompt hasta que cierre**: en las últimas
   sesiones el problema no fue falta de trabajo sino prompts que llegaban con
   datos ya vencidos.

PRIMERO, ANTES DE CUALQUIER COSA
Leé CLAUDE.md completo — sos la única sesión que lo necesita entero, porque tu
trabajo cruza todas las áreas. Y creá tu propio worktree:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-<tema> -b feat/<tema> main

🔴 **No trabajes en `~/servicios/ofertoon`**: ahí aplica migraciones el dueño y
ahí los agentes dejan trabajo sin commitear. Al escribir esto, `main` tenía sin
commitear el trabajo de Líder de un tercer agente.

ESTADO REAL, MEDIDO EL 2026-11-09/10 — y lo primero que hacés es volver a medirlo
  - **57 migraciones aplicadas.** 38 tiendas, 813+ llaves, 17 categorías
    (`mascotas` llega con la 58), 151.546 listings, ~84.000 observaciones por
    pasada.
  - **Sin aplicar: la 58** (categoría y tema `mascotas`) y **la 59** (petvet y
    dandipet). Las dos del agente 3, en su worktree.
  - El canal publica **72+ de 160** y subió de 22-23 a 49-72 el 9-nov con la
    cuota 20, los topes finos en 20 y el espaciado en 10 min.
  - Piso de historia **10 días**. 15 tiendas maduras, 8 alimentando el canal.
    **El 15-nov maduran catorce de golpe**; el 18 entran unimarc, rockford,
    sparta y abc.
  - **Viajes 0 de 20** (su tienda `nomades` madura el 15-nov) y **Belleza 0 de
    20**.

LOS TRES CHEQUEOS QUE NADIE MÁS HACE — corrélos al empezar y antes de desplegar
Están con el detalle en `research/2026-11-06/VERIFICACION_PREDEPLOY.md`.
**Encontraron algo real cuatro veces en cuatro días.**
  1. **Checksums contra `schema_migrations`.** Un checksum distinto en un archivo
     **ya aplicado** bloquea **toda** aplicación posterior, no solo la suya. Pasó
     el 9-nov: se reescribió el header de la 56 ya aplicada —solo comentarios— y
     quedó en `checksum_mismatch`.
  2. **Números de migración duplicados, barriendo TODOS los árboles.** Se rompió
     **tres sesiones seguidas**. Y la causa no es descuido: el reparto se escribe
     en un prompt y el número se toma horas después. **No reparta números por
     adelantado**: decile a cada agente que barra justo antes de escribir y tome
     máximo + 1.
  3. **Resolución de adapters**, con caso de control (un módulo inexistente tiene
     que fallar).

EL ORDEN DEL DESPLIEGUE, QUE NO ES INTERCAMBIABLE

    integrar todo → UNA build → UNA aplicación desde ~/servicios/ofertoon
    → verificar el EFECTO en la base → `--once` si hace falta

  * ⚠️ **`docker compose up` de `scraper` o `publisher` ya aplica migraciones**
    (`depends_on: db-migrate`), así que el `build` es previo a **cualquier** `up`
    y un `0 aplicadas` puede significar "se aplicó recién".
  * 🔴 **Antes de recrear, mirá si hay una pasada en vuelo.** El ciclo de 12 h
    arranca a una hora derivada de la última pasada, así que el momento más
    probable de que haya una es **justo cuando desplegás**. El 9-nov corté una en
    79 de ~800 corridas.

        SELECT count(*), max(started_at) FROM scrape_runs
         WHERE started_at > now() - interval '10 minutes';

  * 🔴 **El `--once` del final no es opcional** si el reinicio deja la ventana sin
    pipeline: el 6-nov costó **6 h 18 min de canal mudo** con todo en `Up` y sin
    un error. Pero **no siempre corresponde**: si el ciclo siguiente cubre la
    ventana antes de que venzan los candidatos (13 h), dispararlo es una pasada
    de 110 min encima sin ganancia. Hacé la aritmética.

QUÉ VIGILAR DE LOS DOS AGENTES
  * Que las tiendas nuevas nazcan con `publish_enabled = FALSE` y **afuera del
    `ON CONFLICT`**. Excepción vigente: Líder nació en `TRUE` por decisión
    explícita del dueño, declarada en el header de la 57.
  * Que una unidad de trabajo —adaptador + fixture + tests + migración— **viva
    entera en un solo árbol**.
  * Que las `store_categories` se verifiquen **en la base**: el `_truncate_state`
    del conftest las trunca y ningún test las ve.
  * Que cada uno use **su propia base de test** y un pytest a la vez.
  * **Que coordinen `jumpseller_family`**: los dos tienen candidatos de esa
    plataforma (tres de mascotas y tres de artesanos) y ahí es donde se pisarían.

DECISIONES DEL DUEÑO ABIERTAS — ninguna la toma un agente, ni vos
  1. **Cablear el tema `mascotas`** (`message_thread_id`, sale del link de un
     mensaje del tema) **y decidir el backfill**: sin él los ~1.497 SKUs que ya
     entran siguen publicándose como `supermercado` para siempre, porque
     `upsert_listing` no pisa `category_id` a propósito. El agente 3 midió que
     **ningún `UPDATE` puede expresarlo** —`store_key` no existe en ninguna tabla
     de items— así que la variante ejecutable es re-leer la llave de la fuente.
     Su recomendación: aplicar la 58 y **no cablear el thread hasta decidir**.
  2. **Los θ**: la precisión va de 90% a 97% contra el 80% del gate y lo que
     falta es volumen. `research/2026-11-06/BACKTEST_theta.md`.
  3. **MercadoPago**: credenciales, el `preapproval_plan`, cargar `price_clp` y
     `mercadopago_plan_id` (las dos columnas **vacías**), y **probar la firma
     contra una entrega real** — lo único que ningún agente puede hacer, y el bug
     de los milisegundos es la prueba de que hace falta.
  4. **El tier `ferre`**: fila incoherente, congelada en un test. Completarlo o
     desactivar su plan.
  5. **`UMBRAL_ESTABILIDAD = 0.40`** manda apagar Falabella (8%) y Paris (15%),
     que son el 46% del canal. Sin calibrar.

✅ **Ya decidido el 2026-11-10 y no lo reabras**: los medicamentos veterinarios
**entran** al canal. Las ópticas siguen afuera por otro motivo —un lente
graduado no es un SKU seguible—, y mezclar las dos exclusiones es el error a
evitar.

EL ERROR DE MÉTODO QUE MÁS CARO SALIÓ, Y QUE ES TU TRABAJO NO REPETIR
De las conclusiones que la sesión anterior reportó con confianza, **cuatro
estaban mal**, y todas por lo mismo: **deducir en vez de medir lo que el sistema
ya produjo.**

  * "el canal publicó cero el 6-nov" → fueron 6 h de retraso; cerró con 23.
  * "el piso de 20 desplaza un tercio del canal" → el contrafáctico era **10**,
    no 30, así que el piso **apretó**.
  * "las tres Jumpseller declaran `Crawl-delay: 60`" → **ninguna lo declara**; la
    sonda leía la directiva de todo el archivo en vez del bloque `*`. Y ese error
    **se propagó al agente 3**, que construyó su cálculo de costo encima.
  * "`jumpseller_family` es el mejor retorno que queda" → se contaron tiendas que
    comparten plataforma y se dedujo valor, **sin medir el costo**.

Y el patrón del subconjunto: **tres veces leí mal un `robots.txt`** por no
parsear los bloques de `User-agent` — varios `User-agent:` seguidos comparten un
bloque, y un `Disallow: /` bajo `GPTBot` no nos aplica. Con el parseo correcto,
los bloqueos reales de 27 candidatos eran **3, no 6 de 7**.

**La regla operativa: si un número de un documento decide tu trabajo, re-medilo.
Y si escribís una herramienta de medición, verificala con un caso de control
antes de creerle** — una sonda mal hecha produce exactamente el tipo de veredicto
falso que este repo ya pagó siete veces.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.** `listo — 0 migración(es)
    aplicada(s)` es a la vez una corrida sana y "tu migración no está en la
    imagen". `docker ps` puede decir `Up` de un contenedor vacío.
  * **Una prueba sin caso de control es un falso verde.**
  * **No commitees ni pushees salvo que te lo pidan** — salvo el trabajo de los
    agentes que haya que integrar, y ahí commiteás atribuyéndolo.
  * **Avisá cualquier decisión que tomes por tu cuenta**, por chica que parezca.
    Honestidad 100%, cero condescendencia: si algo falla, decilo con el output, y
    si te equivocaste, corregilo con el número que lo prueba.
```
