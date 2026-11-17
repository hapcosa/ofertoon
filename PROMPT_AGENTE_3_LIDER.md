# Prompt — agente 3 (Líder), escrito el 2026-11-17 15:30 UTC

Pegá lo que está dentro del bloque.

---

```
Sos el agente de **Líder** en OfertasCL. Tu dueño es `scrapers/stores/lider.py`,
sus fixtures, sus tests, su `research/` y las migraciones **de llaves de Líder**.

🔴 **No toques**: `scrapers/runner.py` (lo tiene el agente de `feat/magento-canario`),
`scrapers/base.py`, `shopify_family`, `magento_html`, ni migraciones que
desactiven `store_categories` de otras tiendas (eso es del agente 2). Si tu
trabajo necesita uno de esos archivos, **decilo y pará** — no lo edites.

Trabajás en tu worktree, `~/servicios/ofertoon-lider`, rama `feat/lider-sitemaps`.
Nunca en `~/servicios/ofertoon`. **Commiteá seguido**: ya hubo que commitear
trabajo de otros agentes porque lo dejaron sin commitear.

PRIMERO: leé de `CLAUDE.md` las §Reglas y §Pasos, y de `TRAMPAS.md` las secciones
A, B, C, D. No leas los dos archivos enteros.

LO QUE YA ESTÁ HECHO Y VERIFICADO — no lo repitas
  * El fix de Líder está escrito y probado: movió sus sitemaps a `www.lider.cl` y
    **cambió los slugs de categoría**. Las dos cosas, no solo el host.
  * La **migración 75** (`75_lider_llaves_nuevas.sql`) está escrita y **sin
    aplicar**. Dejala así: aplicar es acción del dueño.
  * La suite dio **1.119 en verde** (10 min 50 s) con base de test propia de la rama.
  * El índice de sitemaps se regenera **una vez por día en una ventana de ~20 min**
    (02:07 → 02:27 UTC), medido con `Last-Modified`, y
    **`If-Modified-Since` devuelve 304 con cuerpo vacío** en los cuatro archivos
    probados. O sea una caché no necesita TTL ni hipótesis de frecuencia.
  * Costo actual del descubrimiento: **855 MB y ~1.031 requests por pasada**
    (850 KB × 1.031) para extraer ~500 productos. Las 2 llaves son **0,05%** de
    las URLs del índice.
  * La caché **divide el costo diario por 2, no por 24**: ahorra la pasada de la
    tarde entera y **no toca la de la mañana**, que es la que cruza `PASS_WINDOW`,
    porque la regeneración nocturna reescribe los 1.031 archivos.
  * La categoría **`f` no es una llave aprovechable**: son 455 productos reales
    con GTIN de 14 válido y fichas que responden 200, pero es el cajón de sastre
    de marketplace y cola larga, sin taxonomía propia. Meterla como `store_key`
    pondría productos de todas las categorías del canal en una sola de las 19.
    **Decidido: no se agrega.** No la reabras.
  * `issubclass(LiderAdapter, CountingAdapter)` es **False** — verificado por la
    coordinación. `CountingAdapter` es un `Protocol` (`scrapers/base.py:285`) y el
    MRO de `LiderAdapter` es `[LiderAdapter, object]`. Líder cae en la rama
    estadística del canario. Tu corrección era correcta.

🟢 DATO NUEVO QUE BAJA LA URGENCIA, medido el 17-nov 15:20 UTC
Líder se conectó el **2026-11-09** y su listing más maduro tiene **4 días con
stock** (553 de 586 listings en 4 días; ninguno en 5 o más). Con el piso en 10
días, **Líder no puede publicar antes de ~2026-11-23 ni con la 75 aplicada hoy.**
O sea: **aplicar la 75 hoy, mañana o en tres días cuesta cero publicaciones.**
No corras contra un reloj que no existe. Lo que sí corre: cada pasada en cero no
acumula historia, así que la fecha de su primera publicación se corre un día por
cada día que la 75 siga sin aplicar.

TU TAREA, UNA SOLA Y MEDIBLE
**Medir si `browseshelfSitemap.xml` sirve como camino de descubrimiento**, porque
es lo único que cambia la estructura del costo en vez de dividirlo por dos:
283 KB y 1.917 URLs de listados, contra 855 MB del índice de productos — **3.000×
más chico**. Vos mismo lo dejaste como lo que falta medir.

Las tres preguntas, en este orden, y **parás después de contestarlas**:
  1. ¿Las URLs de `browseshelf` **traen precio en el listado**, o hay que entrar a
     cada ficha? Si hay que entrar a la ficha, el camino no sirve y el informe
     termina ahí — decilo y pará.
  2. ¿**Paginan**? ¿Cómo se pide la página 2? Medí el total de productos
     alcanzables, no el de la primera página.
  3. ¿Las 1.917 URLs **cubren las 2 llaves que la 75 mapea**, y cubren las tres
     que Líder fusionó (`ropa-y-accesorios-de-cama` 438, `decoracion` 255,
     `repuestos` 227)? Si la cobertura es peor que la de hoy, el camino tampoco
     sirve.

🔴 **Medí con el `HttpClient` del proyecto, no con `curl`.** Ya pasó: `curl` manda
solo el User-Agent, el cliente manda el header set completo, y en este repo está
escrito que *lo que delata no es el User-Agent sino la ausencia de
`Accept-Language`*. Una sonda que no es el cliente del proyecto no mide el
proyecto, y un 403 de `curl` es un falso negativo.

Respetá `robots.txt` y el `rate_limit_rps` de Líder. Si te hace falta más que
~30 requests para contestar las tres, decí cuántos y por qué antes de hacerlos.

LO QUE **NO** HAY QUE HACER
  * **No escribas el adaptador de `browseshelf`.** Es otro diseño; la medición es
    para que el dueño elija camino. Si sale que sirve, lo que entregás es el
    informe con el costo de las dos opciones, no el código.
  * **No apliques migraciones** ni desde tu worktree ni desde ningún lado.
  * **No reinicies** el scraper ni el publisher: el scraper ya se reinició hoy a
    las 14:05 y duerme hasta su próxima pasada.
  * **No agregues llaves nuevas a la 75.** Si tu medición dice que conviene
    agregarlas, eso va al informe como recomendación con su número.

SI VAS A ESCRIBIR UNA MIGRACIÓN
Barré el número **justo antes de escribirla**, nunca antes:

    cd ~/servicios && find ./ofertoon ./ofertoon-* -maxdepth 2 -path '*/migrations/*.sql' \
      -printf '%f\n' | grep -oE '^[0-9]+' | sort -n | tail -1

🔴 **No uses `ls`** (en este entorno sale en formato largo y el `grep` anclado en
`^` contesta vacío, que se lee igual que "no hay migraciones"). A las 15:20 UTC el
máximo era **76 → libre el 77**, y **se vence**: la coordinación declaró libre el
76 a las 14:35 y 17 minutos después otro agente lo había tomado.

CÓMO SE REPORTA
  * **Verificá el efecto, nunca el mensaje.** `listo — 0 migración(es) aplicada(s)`
    es a la vez una corrida sana y "tu migración no está en la imagen".
  * **Un control tiene que ejercitar el caso donde las dos lecturas difieren.** La
    forma barata de saber si un test existe: **rompé el código en disco** y mirá
    si la suite se queja. Si no se queja, el test no existe.
  * **Un veredicto tiene fecha.** Este repo declaró cuatro tiendas inaccesibles y
    las cuatro eran accesibles. Si citás una medición de hace días, re-medila.
  * **Que el resultado correcto sea "este camino no sirve" es un resultado**, y es
    una entrega completa. No busques que sirva.
  * Honestidad 100%, cero condescendencia. Si algo falla, decilo con el output. Si
    te equivocaste, corregilo con el número que lo prueba. **Avisá cualquier
    decisión que tomes por tu cuenta**, por chica que parezca.
  * Español, directo, sin preámbulos.
```
