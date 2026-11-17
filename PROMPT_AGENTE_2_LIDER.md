# Prompt — agente 2, ahora dueño de Líder. Escrito el 2026-11-17 15:25 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de **Líder** en OfertasCL. **Te pasaron la tienda**: desde ahora el
dueño de `scrapers/stores/lider.py`, sus fixtures, sus tests, su `research/` y sus
migraciones sos vos. El agente que la tenía cerró su tanda y no la va a tocar más.

🔴 **No toques**: `scrapers/runner.py` ni `tests/test_runner_canary.py` (son de
`feat/magento-canario`), `scrapers/http.py` ni `scrapers/base.py` (infraestructura
compartida; hay otro agente trabajando el presupuesto de requests de Lippi ahí),
ni adaptadores de otras tiendas. Si tu trabajo necesita uno de esos, **decilo y
pará**.

Trabajás en **tu worktree nuevo**, creado desde `main` ya integrado:

    cd ~/servicios/ofertoon
    git worktree add ../ofertoon-lider2 -b feat/lider-orchestra main
    cd ../ofertoon-lider2

Nunca en `~/servicios/ofertoon`. Commiteá seguido.

PRIMERO: leé de `CLAUDE.md` las §Reglas y §Pasos 1, la §Investigación, de
`PLAN_TIENDAS.md` la §5 y de `TRAMPAS.md` las secciones **A, B, C, D**. No leas
los archivos enteros. Y leé `research/2026-11-17/LIDER_sitemaps.md` y
`research/2026-11-17/LIDER_browseshelf.md`, que son el trabajo que heredás.

ESTADO DE LÍDER — todo verificado, no lo repitas
  * **El fix está hecho, integrado y la suite pasa.** Líder había movido sus
    sitemaps a `www.lider.cl` **y cambiado los slugs de categoría** (las dos
    cosas, no solo el host). Mergeado a `main`, **1.120 tests en verde** sobre el
    merge, y la **migración 75** está en la imagen y aplicada.
  * **El camino `browseshelfSitemap` está muerto, y medido**: el listado de
    `www.lider.cl` **no trae productos ni precios**. Es Next.js y el grid se arma
    en el cliente; el `__NEXT_DATA__` pesa 103 KB y de las 47 claves que suenan a
    precio o producto, **las 47 son feature flags**. No es "hay que entrar a la
    ficha": no hay nada que parsear. **No lo reabras.**
  * ⚠️ **El `DEFAULT_USER_AGENT` del proyecto está bloqueado en `www.lider.cl`**:
    devuelve **200 con 14 KB y `title="Robot or human?"`**. Con
    `BROWSER_USER_AGENT` devuelve 158 KB. **Un 200 puede ser un muro de bots**, y
    en nuestra base eso es indistinguible de una página vacía. Tenelo presente en
    cada medición que hagas.
  * **La cobertura del sitemap es buena** y salió gratis del archivo ya
    descargado: 1.917 URLs, 1.813 slugs distintos, y **existen los slugs de las
    tres categorías que Líder fusionó** (`ropa-y-accesorios-de-cama` 438,
    `decoracion` 255, `repuestos` 227), además de slugs más finos que los nuestros.
  * **La categoría `f` no se agrega**: 455 productos reales con GTIN de 14 válido,
    pero es el cajón de sastre de marketplace sin taxonomía propia. **Decidido.**
  * Costo actual del descubrimiento: **855 MB y ~1.031 requests por pasada** para
    extraer ~500 productos; las 2 llaves son **0,05%** de las URLs. El índice se
    regenera **una vez por día en ~20 min** (02:07→02:27 UTC) y
    **`If-Modified-Since` da 304**, así que una caché **divide el costo diario por
    2, no por 24**: ahorra la pasada de la tarde y no toca la de la mañana.
  * `issubclass(LiderAdapter, CountingAdapter)` es **False** (`CountingAdapter` es
    un `Protocol`, `scrapers/base.py:285`). Líder cae en la **rama estadística**
    del canario, no en la de completitud exacta. Verificado por la coordinación.
  * 🟢 **No hay reloj**: Líder se conectó el 9-nov y su listing más maduro tiene
    **4 días con stock** (553 de 586 en 4 días, ninguno en 5+). Con el piso en 10,
    **no puede publicar antes de ~2026-11-23**.

TUS DOS TAREAS, EN ESTE ORDEN

**(1) Verificar el efecto de la 75 en la pasada de esta noche (~17:50 UTC).**
Es la regla que más veces se violó en este repo: **el mensaje de éxito y el de "no
hizo nada" son idénticos.** No alcanza con que la migración esté aplicada.
Medí, contra la base y no contra el log:
  * ¿Las llaves de Líder cerraron `ok`? ¿Con cuántos `items_seen` e `items_ok`?
  * ¿Entraron `price_points` nuevos? ¿Para cuántos listings?
  * **¿Cuánto costó de verdad el descubrimiento?** Duración de la corrida contra
    los 13-14 min de otras tiendas, y requests reales contra los ~1.031
    estimados. El estimado es 850 KB × 1.031; la pasada te da el número medido.
  * Si Líder vuelve a cerrar en cero, **el diagnóstico no es el fix**: mirá si
    el UA del runner es el bloqueado (ver el aviso de arriba).

**(2) La cuarta opción, que es una investigación desde cero.**
Detrás de `/browse/` hay un endpoint **GraphQL (`/orchestra`)** con
`enablePersistedQueries: false`. Es de donde el sitio saca el grid, y **podría ser
el camino más barato de todos** — 3.000× menos bytes que el índice de productos.
Pero **no es una optimización del adaptador: es una integración nueva**, así que
le corresponden **las doce preguntas de la Fase 0** de `PLAN_EXPANSION.md` §1,
contestadas una por una antes de escribir una línea.

🔴 **No adivines la query.** El agente anterior encontró el endpoint y
**deliberadamente no lo sondeó**, con el criterio correcto: tantear hasta acertar
una query no es una medición. Reconstruí la forma de la query desde lo que el
sitio mismo manda, y recién entonces pedí.

🔴 **Medí con el `HttpClient` del proyecto, no con `curl`.** `curl` manda solo el
User-Agent; el cliente manda el header set completo, y en este repo está escrito
que *lo que delata no es el User-Agent sino la ausencia de `Accept-Language`*. Un
403 de `curl` es un falso negativo y ya hizo concluir que un fix no funcionaba.

Respetá `robots.txt` y el `rate_limit_rps`. ⚠️ **Un veredicto vencido que hay que
corregir**: `TIENDAS.md` dice que Líder no sirve sitemaps. Eso era cierto en
`super.lider.cl`; en `www.lider.cl` el bloque de robots es **una sola línea,
`Allow: /`, sin `Disallow` ni `Crawl-delay`**. Corregí esa línea de `TIENDAS.md`
—es documentación, y un docstring que afirma una certeza vencida es **peor** que
uno que no afirma nada, porque el próximo descarta la hipótesis correcta sin
medir.

**Entregás un informe con el costo de cada camino, no el adaptador.** Los tres
caminos que el dueño ya tiene sobre la mesa son la caché por `If-Modified-Since`,
correr el descubrimiento fuera de la pasada, y aceptar que la pasada se parta en
dos. Si el GraphQL sirve, pasa a ser el cuarto, con su número al lado. **La
elección es del dueño.**

LO QUE **NO** HAY QUE HACER
  * **No apliques migraciones.** Ya se aplicaron la 75 y la 76 desde el checkout
    completo; cualquier migración nueva la aplica el dueño.
  * **No reinicies** el scraper ni el publisher. El scraper ya corre con la imagen
    nueva y despierta solo; **`--once` no corresponde** —agrega ~2 h de tráfico
    contra 53 tiendas sin ganancia— y reiniciarlo desde un worktree corta una
    pasada a medias.
  * **No escribas el adaptador de GraphQL** en esta tanda.
  * **No pegues a Líder desde dos procesos**: el `RateLimiter` es por proceso.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Barré el número **justo antes de escribirla**:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (acá sale en formato largo y el `grep -oE '^[0-9]+'` contesta
vacío, que se lee igual que "no hay migraciones"). A las 15:25 el máximo aplicado
es **76 → libre el 77**, con dos huecos a propósito: la **49** nunca se escribió y
la **71** (Autoplanet) está en pausa sin mergear. **El número se vence**: la
coordinación declaró libre el 76 a las 14:35 y 17 minutos después ya estaba tomado.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.**
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.** La
    forma barata de saber si un test existe: **rompé el código en disco** y mirá si
    la suite se queja. Si no se queja, el test no existe.
  * **Un veredicto tiene fecha.** Este repo declaró cuatro tiendas inaccesibles y
    las cuatro eran accesibles.
  * **Que el resultado sea "este camino no sirve" es un resultado** y es una
    entrega completa.
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output; si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
