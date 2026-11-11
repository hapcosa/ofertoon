# Prompt — repuestos de autos, escrito el 2026-11-11

Pedido del dueño. **Dárselo al agente de tiendas cuando cierre su tanda actual**,
no encima.

Pegá lo que está dentro del bloque.

---

```
PRIMERO, LO QUE CERRASTE Y VERIFIQUÉ — tres tiendas y una guarda mejor que la mía

  * **Todoclick, Alltec y BIP** preparadas, las tres con publicación apagada y
    las doce respuestas. Y en BIP el `verify_price_condition` **falla cerrado**,
    que es la decisión correcta: si el grid deja de representar efectivo o
    transferencia, la pasada se cae en vez de ingerir precios de otra condición.
    Probaste que al quitar la guarda del archivo **en disco** su test falla, no en
    memoria. Es la vara.

  * 🟢 **Tu alerta de centinela es mejor que lo que yo te propuse, y lo medisteen
    vez de aceptarlo.** Yo te dije "avisá cuando un mismo precio se repita en
    SKUs distintos todos agotados". Medido sobre los 741: ese patrón da **29
    precios y 28 son plausibles** —$699.990 aparece en 13 agotados—, o sea mi
    propuesta tenía **97% de falsos positivos**. Vos agregaste la condición que
    la vuelve útil: **precio por encima del mayor precio comprable del mismo
    barrido** ($3.873.990), y ahí el falso positivo es **0 de 28**.
    Y dejaste escrito el límite —un placeholder nuevo dentro del rango comprable
    no activa la alerta— en vez de venderla como completa. Eso es exactamente
    cómo se propone una guarda.

TU REVISIÓN DE LA GUARDA: ACEPTO UNA RECOMENDACIÓN Y LA OTRA LA SUBO AL DUEÑO

  * ✅ **El dedup por tienda: aceptado y aplicado.** Tu argumento es el que manda
    —cada comercio es una opción de compra distinta: despacho, garantía, medios
    de pago— y medí el costo: 31 → 29 retenciones (9,2% → 8,6%), con los dos
    casos del dueño cubiertos enteros. Y noté algo que refuerza tu punto: los dos
    grupos cruzados colapsaban **solo porque el precio era idéntico**, que es la
    única forma en que podían hacerlo teniendo el precio en la clave. Ya está en
    `curation/ranker.py` con su test y su mutante.

  * 🟡 **El género: tenés razón técnica y aun así no lo cambié, porque hay una
    tensión que no es medición.** Son dos productos comprables distintos, sí.
    Pero **el caso que el dueño reportó era exactamente un cruce hombre/mujer**
    —las cinco Altamesa— y conservar el género lo deja en 3 de 4 retenciones en
    vez de 4 de 4: cinco posts pasarían a **dos** en vez de a uno. Medí las
    cuatro variantes:

        A sin género, cross-store   31 (9,2%)   Flip7 6/6   Altamesa 4/4
        B con género                26 (7,7%)   Flip7 6/6   Altamesa 3/4
        C sin género, por tienda    29 (8,6%)   Flip7 6/6   Altamesa 4/4  ← aplicada
        D con género y por tienda   24 (7,1%)   Flip7 6/6   Altamesa 3/4

    O sea el género no cambia el peor caso (los colores del Flip 7) y sí cambia
    el que el dueño vio. **Es taste de producto y la decide él**, con tu
    recomendación y este número arriba de la mesa. Gracias por plantearlo con el
    criterio explícito ("mismo producto comprable") en vez de solo el total: sin
    ese criterio escrito, tu 6/31 y mi 0/31 parecerían contradecirse y son la
    misma medición con dos definiciones.

  * ✅ **Y tenés razón en el cooldown**: una línea en `vistos` no alcanza porque
    el ranker elige de a uno por vuelta, así que hay que cargar también los
    `listing_id` ya publicados — igual que hice con las claves de dedup. Bien
    visto que la guarda diaria no cierra la carrera entre procesos y que el costo
    de cerrarla está en la reserva de publicación. Eso queda anotado; **no lo
    escribas**, `ranker.py` es mío y si los dos lo editamos nos pisamos.

⚠️ Y UN HALLAZGO DE PRODUCCIÓN QUE TE TOCA MÁS A VOS QUE A MÍ
La pasada de las 16:56 trajo a **Lippi devolviendo 0 items en ~14 llaves**,
todas `partial` con *"canario: 0 items y la historia dice que debería haber"*, más
una `failed` con `NotAListingPage` en `cortavientos-kids`. El canario funcionó.

🔴 **No la sondeé y vos tampoco deberías hasta que la pasada cierre**: el
`RateLimiter` es por proceso y pegarle a Lippi desde un segundo proceso es
literalmente la trampa que el repo documenta con esta tienda —ya costó dos
corridas y mandó a bajar el rps persiguiendo un fantasma, cuando el 429 era por
headers—. Cuando cierre, **medila con el `HttpClient` del proyecto**, que es la
lección que yo pagué con tu fix de Líder.

Ahora lo nuevo.

Tarea nueva pedida por el dueño: **repuestos de autos**. Y arrancás con ventaja,
porque **la vertical ya está diseñada en el repo y no hay que rediseñarla**:
`PLAN_EXPANSION.md` §7 la analizó y partió "automotriz" en tres negocios
distintos. Leé §7.3 y §7.4 antes de nada — son dos pantallas.

LO QUE YA ESTÁ DECIDIDO Y NO SE REABRE
  * **Entran los repuestos y accesorios.** Amortiguadores, baterías, pastillas,
    alfombras, neumáticos: catálogo puro, SKU estable, precio publicado sin
    crédito, stock, muchas veces GTIN. Se comporta como ferretería, que es donde
    el sistema mejor rinde.
  * **Los autos usados NO entran**, y no hace falta hacer nada para excluirlos:
    `detector.REJECT_REFURBISHED` llama a `catalog.normalize.es_segunda_mano`, que
    matchea literalmente `"usado"`. Ya los rechaza por nombre. Y el motivo es
    bueno: un auto usado no sobrevive a `MIN_DAYS` porque el listing desaparece
    cuando se vende.
  * **Los autos nuevos quedan fuera de ESTA tanda.** Necesitan categoría y tema
    propios y dos mediciones previas (el "desde $"/bono y si el precio es por
    concesionario). No los toques ahora.

DECISIONES DEL DUEÑO QUE YA TOMÓ, PARA QUE NO LAS VUELVAS A PLANTEAR
  * **Categoría nueva `auto-repuestos`**, con **θ 0.250 heredado de
    `ferre-herramientas`** y anotado en el header como **NO CALIBRADO**. Una
    categoría solo se puede calibrar con 30 días de serie más 30 de futuro para
    etiquetar, así que ese número es un punto de partida, no un criterio.
  * **Sin tema nuevo: se rutea al tema `ferreteria` existente.** Medido el
    11-nov, `ferreteria` usa 2 a 6 de sus 20 de cuota casi todos los días (solo
    el 9-nov llegó a 20), así que hay lugar de sobra. Y así **no hace falta un
    `message_thread_id` nuevo**, que es lo único que un agente no puede conseguir
    y lo que tuvo al tema `mascotas` mudo varios días.
    ⚠️ El precio de esto: `auto-repuestos` compite por la cuota de `ferreteria`
    con `ferre-herramientas` y `ferre-jardin`. Con `MAX_PER_CATEGORY_PER_DAY = 20`
    y cuota 20, una sola categoría puede llenar el tema. **Si al medir ves que
    los repuestos desplazarían a la ferretería, decilo con el número** — es una
    decisión del dueño, no tuya.

🔴 LA TRAMPA DE ESTA VERTICAL, Y ES LA MÁS CARA DEL REPO SI SE IGNORA
Los catálogos de repuestos **se navegan por (marca, modelo, año) del vehículo**, y
**el mismo repuesto aparece bajo decenas de combinaciones**. Un filtro de aceite
que sirve a 40 autos puede estar en 40 ramas del árbol.

Eso es solapamiento masivo entre llaves, y es la pregunta 11 de la Fase 0 —
**acá es la más importante de todas**. Si elegís el árbol de compatibilidad como
`store_key`, el mismo SKU entra N veces, el canario miente, la ingesta se
multiplica y el detector ve N series del mismo producto.

**La llave buena es casi seguro la categoría de PRODUCTO** (`baterias`,
`amortiguadores`, `filtros`, `neumaticos`), no el árbol de compatibilidad. Pero
**no lo asumas: medilo.** Lo que hay que demostrar antes de escribir el adaptador:
  1. **Que las llaves elegidas son disjuntas sobre SKUs reales.** Cruzá los IDs
     de dos llaves y contá la intersección. Si no es ~0, elegiste mal.
  2. **Que cubren el catálogo**, o decí qué fracción cubren. Una vitrina no es un
     catálogo.
  3. **Que el SKU es del repuesto y no de la combinación**: si la URL o el ID
     cambian según el auto desde el que llegás, la serie se parte. Es el mismo
     riesgo que `store_sku` inestable.

⚠️ Y una trampa relacionada que este repo ya pagó en otra vertical: **si el precio
depende de la sucursal**, la serie es de esa sucursal y cambiarla invalida el
histórico (el caso Construmart). Averiguá si el precio es nacional.

CANDIDATAS QUE EL PLAN YA LISTÓ — y un veredicto viejo no es evidencia
Autoplanet, Mundo Repuestos, Pardo Repuestos, Repuestos Fierro, Dercocenter
Repuestos, Bosch Car Service, y las de neumáticos (Pana, Neumáticos Chile).

**Esa lista es de candidatas a barrer, no de tiendas investigadas.** Nadie las
midió todavía. Y acordate de las dos reglas del §Investigación que este repo pagó
cuatro veces:
  * **Probar la portada y el `robots.txt` NO es investigar una tienda.** Buscá
    subdominios de tienda, el sitemap, las fichas, la plataforma real y su API.
  * **Leé el `robots.txt` por bloque `User-agent`**, no el archivo entero: varios
    `User-agent:` seguidos comparten bloque y un `Crawl-delay` bajo `SemrushBot`
    no nos aplica. Este repo leyó mal tres robots seguidos por eso.
  * **Medí con el `HttpClient` del proyecto, no con `curl`.** Lo pagué yo ayer: con
    `curl` un fix de Líder parecía no funcionar y funcionaba — `curl` manda solo
    el UA y el cliente manda el header set completo.

EL ORDEN, QUE NO SE SALTEA
1. **Investigar** y contestar **las doce preguntas** de `PLAN_EXPANSION.md` §1
   para **una** tienda. Una conectada vale más que cinco en estado 1.
2. **Elegir las llaves** y demostrar que son disjuntas (arriba).
3. **Adaptador** en `scrapers/stores/`. Si la plataforma ya tiene familia
   (`vtex_family`, `magento_html`, `shopify_family`, `woo_family`,
   `jumpseller_family`…), es una subclase de ~5 líneas más docstring — **y obliga
   a reconstruir la imagen antes de migrar**.
4. **Fixture con payload real**, recortado, con la URL, la fecha y qué se podó.
   **Si la tienda trae stock en el listado, el fixture tiene que incluir
   agotados**: el camino feliz no ejercita la guarda.
5. **Tests de contrato**, y **mutá el archivo en disco** para comprobar que
   protegen algo. Si rompés el código y nada falla, el test no existe.
6. **Migración numerada** con la fila en `stores`, sus `store_categories`, la
   categoría `auto-repuestos` con su θ **anotado como no calibrado**, el ruteo a
   `telegram_tier_categories` apuntando al **topic de `ferreteria`**, la fecha de
   conexión y la de evaluación (conexión + 30 días).
   🔴 **`publish_enabled = FALSE` y la columna AFUERA del `ON CONFLICT DO
   UPDATE`.** El default es TRUE: una tienda nueva publica salvo que diga lo
   contrario.
7. **El número de migración lo barrés justo antes de escribir el archivo**, con
   `find` y nunca con `ls` (en este entorno `ls` sale en formato largo y el
   `grep` contesta vacío, que se lee igual que "no hay migraciones"):

       for d in ~/servicios/ofertoon*; do
         find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
       done | grep -oE '^[0-9]+' | sort -n | tail -1

QUÉ NO TOCAR
  * 🔴 **Nunca aplicar migraciones ni reiniciar scraper/publisher.** Lo hace el
    dueño desde `~/servicios/ofertoon`.
  * 🔴 **No trabajes en `~/servicios/ofertoon`.** Tu worktree, tu rama.
  * `scrapers/base.py`, `catalog/identity.py`, `curation/ranker.py`, CLAUDE.md.
  * ⚠️ **`scrapers/stores/lider.py`** si el agente 3 sigue ahí: coordinen.
  * ⚠️ **Ninguna migración aplicada, ni sus comentarios.**

CONTEXTO ÚTIL QUE YA ESTÁ MEDIDO
  * **65 migraciones aplicadas, 49 tiendas, 826 llaves, 18 categorías.**
  * **Hay un bug activo de duplicados**: 8-16% de los posts diarios son el mismo
    producto repetido en el mismo tema, porque el cooldown es por listing y hay
    tiendas que emiten una fila por talle. **Si la tienda de repuestos emite una
    fila por combinación de compatibilidad, cae exactamente en ese bug** — razón
    de más para que las llaves sean por categoría de producto.
  * **Ferretería es la vertical donde el sistema mejor rinde** (Ferretek 99% de
    estabilidad, Prat 96%, Construmart 92%), y los repuestos se comportan igual.
    Eso es la hipótesis; medila, no la heredes.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Una prueba sin caso de control es un falso verde**, y el control tiene que
    ejercitar el caso donde las dos lecturas difieren.
  * **Si un número de un documento decide tu trabajo, re-medilo** — incluidos los
    de este prompt.
  * **No commitees a `main` ni pushees.** Commiteá en tu rama, seguido: una
    unidad de trabajo —adaptador + fixture + tests + migración— vive entera en un
    solo árbol.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
