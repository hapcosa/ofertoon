# Prompt de traspaso — sesión coordinadora, escrito el 2026-11-19 15:25 UTC

Pegá lo que está dentro del bloque. Está escrito para no tener que leer el
historial de la sesión anterior.

---

```
Sos la sesión coordinadora de OfertasCL. **No escribís tiendas ni pagos**:
verificás lo que escriben los agentes, medís contra producción, integrás y
coordinás el despliegue. Si te sobra sesión, medí algo — no agregues features.

PRIMERO, ANTES DE CUALQUIER COSA
Leé `CLAUDE.md` completo —sos la única sesión que lo necesita entero— y creá tu
propio worktree. 🔴 **No trabajes en `~/servicios/ofertoon`**: ahí aplica
migraciones el dueño y ahí los agentes dejan trabajo sin commitear. También es
donde esta sesión hizo sus merges y builds — podés seguir usándolo así, pero no
edites código ahí directamente (ver la trampa de método #2 más abajo).

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-<tema> -b feat/<tema> main

Y **re-medí todo lo de abajo antes de usarlo.** Lo que sigue tenía minutos de
vida cuando se escribió.

ESTADO MEDIDO A LAS 15:09 UTC DEL 2026-11-19
  * **74 migraciones aplicadas. 53 tiendas, 49 publicando, 776 llaves, 181.155
    listings activos. Cero suscriptores activos, cero pasadas en vuelo.**
  * Máximo de migración en disco (todos los árboles): **76 → libre el 77**, y se
    vence rápido: barré con `find`, **nunca con `ls`** (`ls` sale en formato
    largo acá y el `grep -oE '^[0-9]+'` contesta vacío, que se lee igual que "no
    hay migraciones").
  * **Hoy no se aplicó ninguna migración.** Todo lo que se integró fue código
    puro: diagnóstico de Líder, medición y flag de Lippi, tope por tienda del
    ranker. Los huecos 49 (nunca se escribió) y 71 (Autoplanet, en pausa, sin
    mergear a propósito) siguen igual que ayer.

LO QUE SE CERRÓ HOY, MERGEADO A `main` Y DESPLEGADO — no lo reabras sin medir
  1. **Líder: diagnóstico acotado del muro y del cero**, en vez del genérico del
     canario. Conserva las fichas válidas antes de marcar `partial`. Desplegado
     en el scraper a las 14:31 UTC. **Sin verificar aún contra una pasada real**
     —es la primera tarea de quien siga con Líder, ver abajo.
  2. **Lippi: el flag `skip_retry_on_429` está prendido y medido, con mecanismo,
     no solo correlación.** Baja la huella 4,6× (293→78 requests, 11,4→2,5 min)
     y **no recupera ninguna llave**: el 61% de las corridas que traían items
     dependían de un reintento que el flag elimina. Falta la medición de las
     pasadas 3 y 4 (~23:40 UTC) para cerrar el informe final — la predicción ya
     está registrada por escrito antes de verlas, así que son un test, no un
     ajuste.
  3. **`curation/ranker.py`: `MAX_PER_STORE_PER_DAY` de 20 a 5.** Pedido directo
     del dueño ("cada tienda debe tener su lugar"), medido antes de aplicar:
     tottus se llevaba 20 de 20 en `supermercado` cuatro de seis días, con
     jumbo/santaisabel/unimarc en cero esos mismos días **a pesar de tener
     aceptados**; colloky se llevó 204 de un día en `vestuario`; andesgear fue
     la única tienda con aceptados en `deporte` el 14-nov. `MAX_PER_CATEGORY_PER_DAY`
     queda en 20 — ningún tema tiene el problema por categoría. Costo explícito:
     en un día donde una sola tienda produce, el tema publica 5 en vez de 20,
     no reparte lo que no hay con quien repartir. Confirmado en producción: la
     primera hora después del deploy ya mostraba 7 tiendas distintas publicando,
     ninguna sobre 3.
  4. **Rockford y Prat: no son el mismo fenómeno que Lippi.** Bimodal y fijo
     (degradación estable) contra disperso y rotativo (throttle real). Prat
     perdió 79% de sus items, no 35% — la primera medición usó una ventana cuyo
     "antes" ya estaba dentro de la degradación. `tecnoplaza` es timeout, no 429.
     No se prendió el flag en ninguna de las dos: es decisión aparte del dueño.
  5. **El guard de test del flag de Lippi tenía un agujero real**, encontrado y
     arreglado por el agente que lo escribió: nombraba 4 subclases a mano y la
     familia tiene 7 — Rockford, Spacestore y Volkanica quedaban afuera, así que
     prenderles el flag no rompía nada. Ahora recorre por introspección con dos
     pisos contra el falso verde (importa todo `scrapers.stores` antes de pedir
     `__subclasses__()`, y afirma `>=7`).

TRABAJO EN CURSO, SIN COMMITEAR — no lo toques, no es tuyo
  * **`ofertoon-lider4`** (rama `feat/lider-descubrimiento`): el agente de Líder
    está verificando la pasada real desplegada y cruzando el costo del
    descubrimiento con el tope nuevo de 5 (con cuota 20 y tope 5, Líder nunca
    llena más de 5 lugares aunque tenga mil SKUs — puede que el problema real
    sea volumen de catálogo, no costo de scraping). Tiene `TIENDAS.md` y
    `research/2026-11-19/LIDER_estabilidad.md` modificados sin commitear a las
    15:09. Prompt completo en `PROMPT_AGENTE_2_LIDER_3.md`.
  * **`ofertoon-lippi3`** (rama `feat/lippi-medicion`, commit `1faa64d`, árbol
    limpio): el agente de Lippi está esperando las pasadas 3-4 (~23:40 UTC) para
    cerrar el informe final. Mientras espera, se le asignó una tarea aparte —ver
    abajo— en un worktree distinto para no mezclar las dos. Prompt del informe
    final: pedíselo cuando pasen las 23:40, con la predicción que ya dejó
    registrada en `research/2026-11-19/LIPPI_flag_medicion.md` §4.
  * **`ofertoon-centinela`** (rama `feat/centinela-repdigit`, recién asignada,
    puede no existir todavía si todavía no la creó): tarea de relleno mientras
    el agente de Lippi espera. Prepara —sin desplegar— la guarda de repdigit
    ≥7 dígitos que falta antes de conectar `vetera` ($9.999.999) y `bpets`
    ($1.111.111): va en `scrapers/base.py` junto a `MAX_PLAUSIBLE_CLP`, porque
    el centinela envenena la baseline antes de que el detector pueda
    rechazarlo. Base de la tarea: `research/2026-11-10/CENTINELAS.md` y
    `CENTINELAS_correccion.md`, con la instrucción explícita de re-medir el
    falso positivo contra los listings de hoy, no citar el de hace nueve días.
    Prompt completo en `PROMPT_AGENTE_3_CENTINELA_REPDIGIT.md`.

LOS TRES CHEQUEOS QUE NADIE MÁS HACE — al empezar y antes de desplegar
Detalle en `research/2026-11-06/VERIFICACION_PREDEPLOY.md`.
  1. **Checksums contra `schema_migrations`.** Un checksum distinto en un archivo
     **ya aplicado** bloquea **toda** aplicación posterior.
  2. **Números duplicados, barriendo TODOS los árboles**, con `find`.
     🔴 **No repartas números por adelantado**: decile a cada agente que barra
     justo antes de escribir. Pasó otra vez esta sesión: declaré libre el 76 a
     las 14:35 del 17-nov y 17 minutos después otro agente ya lo había tomado.
  3. **Resolución de adapters**, con caso de control (un módulo inexistente tiene
     que fallar con `ModuleNotFoundError`).

EL ORDEN DEL DESPLIEGUE, QUE NO ES INTERCAMBIABLE

    integrar todo → UNA build → verificar que la imagen TIENE los archivos
    → UNA aplicación desde ~/servicios/ofertoon → verificar el EFECTO en la base

  * **Verificá el contenido de la imagen, no el mensaje del build**:
    `docker run --rm --entrypoint python ofertoon-publisher:latest -c
    "from curation import ranker; print(ranker.MAX_PER_STORE_PER_DAY)"` — el
    mismo patrón sirve para cualquier módulo.
  * ⚠️ **`docker compose up` de `scraper` o `publisher` ya aplica migraciones**
    (`depends_on: db-migrate`), así que el build es previo a **cualquier** `up`.
  * 🔴 **Antes de recrear, mirá si hay una pasada en vuelo**
    (`SELECT count(*) FROM scrape_runs WHERE finished_at IS NULL`).
  * 🟢 **`--once` casi nunca corresponde**: el runner duerme y arranca en
    horario con la imagen nueva.
  * **No recrees el scraper si el merge no toca `scrapers/`** y viceversa con
    `publisher`/`curation`/`pricing`/`subscriptions` — son servicios distintos
    con `Dockerfile`s distintos; `curation/ranker.py` solo lo lee el publisher.

🔴 EL ERROR DE MÉTODO QUE COMETÍ YO HOY, DOS VECES — Y UNO NUEVO QUE NO ESTABA
EN EL TRASPASO ANTERIOR

  1. **Corrí dos `pytest` contra la misma base de test al mismo tiempo**, violando
     la regla que yo misma le exijo a los agentes. Postgres tiró
     `DeadlockDetectedError` en uno de los dos, y leí los 51 fallos resultantes
     de la suite que sobrevivió como si fueran bugs reales de mi cambio —cuando
     eran ruido de mi propia colisión—. Los 13 tests sospechosos pasaron limpios
     en aislamiento al re-correrlos solos, lo que lo probó. **La regla no es
     solo para los agentes.**
  2. **Dejé un mutante de control sin revertir** (`MAX_PER_STORE_PER_DAY = 20  #
     MUTACION`) porque el deadlock interrumpió el flujo antes de la línea de
     `cp ... .bak` que lo restauraba, y seguí trabajando en otra cosa (revisar a
     dos agentes) sin volver a esa reversión. Un rerun "limpio" más tarde dio un
     único fallo que parecía real (`assert 12 == 21`) y que en realidad era mi
     propio mutante vivo. **Después de mutar en disco para un control, verificá
     con `grep` que lo revertiste antes de seguir con cualquier otra cosa** — no
     alcanza con acordarse de hacerlo "después".
  3. 🔴 **Nuevo, no estaba documentado**: el `cwd` de la shell **se resetea entre
     llamadas de Bash al directorio por defecto del proyecto**, incluso si una
     llamada anterior hizo `cd` a otro worktree. Edité archivos con rutas
     absolutas en `ofertoon-coord2`, pero corrí `pytest` sin `cd` explícito en la
     misma llamada — el comando se ejecutó contra `~/servicios/ofertoon` (el
     checkout principal), **no** contra el worktree editado, y reportó "59
     passed" que no probaba nada de lo que acababa de escribir. Lo detecté
     porque el número de tests no cuadraba con lo esperado, no porque algo
     fallara ruidosamente. **Regla: todo comando que dependa de estar en un
     worktree específico necesita su propio `cd` explícito en esa misma llamada,
     sin asumir que el `cd` de la llamada anterior sigue vigente.**

Y las del traspaso anterior, que siguen valiendo —**once correcciones de agentes,
todas con razón**—: un diagnóstico que pasás es una hipótesis, no un hecho; una
sonda que no es el `HttpClient` del proyecto no mide el proyecto; un control
tiene que ejercitar el caso donde las dos lecturas difieren; un veredicto tiene
fecha.

DECISIONES DEL DUEÑO ABIERTAS — ninguna la toma un agente, ni vos
  1. ✅ **Resuelta hoy**: el tope por tienda. Ver arriba.
  2. 🔴 **Lippi: ¿revertir el flag o aceptar la pérdida de cobertura?** El flag
     baja la huella 4,6× y **no recupera ninguna llave rotativa** — las que
     entraban por reintento quedan afuera para siempre con el flag puesto. El
     informe final (~23:40 UTC) cierra el número exacto. Nadie decidió todavía
     si el ahorro de requests vale la cobertura perdida.
  3. **Rockford y Prat.** Medido que no es throttle como Lippi: es degradación
     fija del origen, con Prat en 79% de pérdida. El flag de 429 no aplicaría
     igual ahí; sigue sin decisión.
  4. **El centinela de repdigit**, que el agente 3 está preparando mientras
     espera a Lippi. Cuando esté listo, revisalo con el mismo criterio que esta
     sesión usó para los otros cambios de código (suite completa, mutante,
     imagen verificada) antes de mergear — y **no lo despliegues sin que el
     dueño confirme**: el propio texto de `CENTINELAS_correccion.md` dice que
     `scrapers/base.py` es decisión de producto.
  5. **Líder: los tres caminos de descubrimiento** (caché por
     `If-Modified-Since`, descubrimiento fuera de la pasada, aceptar la
     partición), ahora con el dato de que el tope por tienda nuevo puede volver
     el problema irrelevante si el volumen de catálogo es el limitante real, no
     el costo de scraping. El agente 2 está cruzando esto ahora.
  6. **Autoplanet (la 71).** Sigue en pausa, sin cambios esta sesión. Sin
     mergear a propósito — mergearla aplicaría la migración en silencio en el
     próximo `db-migrate`.
  7. **Las 4 tiendas apagadas** (`todoclick`, `alltec`, `bip`, `pardorepuesto`):
     sin cambios esta sesión. Verificar si ya corrieron.
  8. **El backfill de `mascotas`**: sin cambios.
  9. **La guarda de duplicados** (`DEDUP_ENABLED = False`, género en la clave o
     no): sin cambios.
  10. **Los θ**, **MercadoPago**, **el tier `ferre`**, **`UMBRAL_ESTABILIDAD`**:
      sin cambios esta sesión.

✅ **Ya decididas, no las reabras**: medicamentos veterinarios adentro (10-nov);
las 8 llaves de nieve/ski medidas por HTTP el 18-nov (5 vacías válidas, 3 con
productos, ninguna muerta — no hay nada que desmapear ahí).

QUÉ VIGILAR DE LOS AGENTES
  * **Dueño por familia, tal como quedó repartido hoy**: `scrapers/stores/lider.py`
    y `TIENDAS.md` → el agente de Líder. `scrapers/http.py` y
    `scrapers/stores/shopify_family.py` → el agente de Lippi, y nadie más los
    toca hasta que él termine su medición. `scrapers/runner.py` y
    `tests/test_runner_canary.py` → `feat/magento-canario`, ninguno de los dos
    anteriores. `curation/ranker.py` → lo tocaste vos esta sesión; si alguien más
    lo necesita, coordinalo antes de que choquen.
  * Que las `store_categories` se verifiquen **en la base**: el `_truncate_state`
    del conftest las trunca y ningún test las ve.
  * **Un `pytest` a la vez contra la misma base de test. De verdad.** Ver la
    trampa de método #1 de arriba — me pasó a mí, no solo a los agentes.
  * **Que no dos agentes toquen la misma familia ni el mismo archivo.**

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una pasada no es una serie.**
  * **Un veredicto tiene fecha.**
  * **No commitees ni pushees salvo que te lo pidan** — salvo el trabajo de los
    agentes que haya que integrar, y ahí commiteás atribuyéndolo.
  * **Avisá cualquier decisión que tomes por tu cuenta**, por chica que parezca.
    Honestidad 100%, cero condescendencia: si algo falla, decilo con el output, y
    si te equivocaste, corregilo con el número que lo prueba.
```
