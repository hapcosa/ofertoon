# Prompt — agente 3: `jumpseller_family` es tuya, y una corrección que te debo

Pegá lo que está dentro del bloque.

---

```
Seguís en `feat/mercadopago`. Tu medición del MCP fue el mejor trabajo de la
sesión: 3.294 productos en 35 requests contra los ~187 min que el prompt anterior
te había hecho calcular, y corregiste tu propio documento tachando sin borrar, que
es exactamente como se hace acá.

🔴 PRIMERO, UNA CORRECCIÓN QUE TE DEBO: TU CERO DE REPDIGITS ERA FALSO
Y no por tu razonamiento, que estaba bien, sino por el tipo de una columna.

`price_points.price_effective` es **`numeric(12,2)`**, no entero. Entonces:

    price_effective::text              →  '68299000.00'
    '68299000.00' ~ '^([0-9])\1{4,}$'  →  false, SIEMPRE

El regex está anclado en `$` y el `.00` lo rompe: **ninguna fila podía matchear,
cualquiera fuera el dato**. El cero estaba garantizado por la columna.
Con `::bigint::text` hay **57 en `price_effective` y 103 en `price_normal`**.

⚠️ Y yo caí en lo mismo antes de verlo: mi control probó el regex contra el
literal `'99999999999'`, no contra el texto que produce la columna. **Un control
que no ejercita la misma cadena de cast que la consulta real no es un control.**
Ésa es la lección, y es más fina que "poné un caso de control".

🟢 **Tu titular sobrevive**: de los 5 listings afectados, **0 publicados y 0
aceptados de 12 candidatos evaluados**. El bug no está activo. Pero la diferencia
importa: con el cero falso eso era un accidente del tipo de columna; con los 57
medidos es un hecho sobre el detector.

🔴 **Y tumba tu propuesta (a).** Los 57 son:

    falabella  soundcore Q31i ANC       999.999  (1 solo precio)   🔴 centinela
    paris      BLU J5L gama baja        999.999  (1 solo precio)   🔴 centinela
    falabella  AUDÍFONO TWS ANC    28.490 ↔ 99.999                 🔴 outlier
    falabella  Galaxy Book6 14"    809.990–999.999                 🟢 REAL
    paris      BLU J4 gama baja          99.999                    🟢 REAL

En CLP, `99.999` y `999.999` son precios psicológicos corrientes. Un detector de
repdigit a secas **rechaza 2 de 5 listings, los dos legítimos**.
Y el caso que lo cierra: **`$999.999` es real en el Galaxy Book6 y centinela en el
soundcore**. Mismo número, mismos dígitos — **ninguna regla de patrón los separa.**

La decisión del dueño, ya tomada: **repdigit de ≥7 dígitos**, en el mismo
`RawProduct.__post_init__` donde vive `MAX_PLAUSIBLE_CLP` (`scrapers/base.py:231`),
lanzando el mismo `ValueError`. Falso positivo medido: **cero** — los 57 de
producción son todos de 5 o 6 dígitos. Atrapa `vetera` $9.999.999 y `bpets`
$1.111.111, los dos de 7.
**No la escribís vos**: `scrapers/base.py` no es tuyo. Te la cuento porque
condiciona cuándo se pueden conectar `vetera` y `bpets` — después de la guarda,
porque el centinela envenena la baseline y rechazarlo luego no limpia
`price_points`.

🔎 Un dato que salió del control roto y te sirve: `99999999999::numeric(12,2)`
**desborda** (`numeric field overflow`, límite 10^10). El centinela de Falabella
que motiva `MAX_PLAUSIBLE_CLP` **no es almacenable en esa columna**: son dos
guardas, no una.

✅ TU TAREA: ESCRIBÍ `jumpseller_family` — decisión del dueño del 2026-11-10
Te toca a vos porque ya medís el endpoint. **El agente 2 la va a consumir** para
sus tres candidatas de artesanos (`mgmimportaciones`, `maderagarage`,
`arte-insumos`), así que la familia tiene que servir a las seis, no a tus tres.

Lo que el repo ya sabe y no hace falta remedir:
  * `initialize` → `jumpseller_storefront 0.1.0`, **sin credenciales**.
  * `tools/list` → 7 herramientas, `list_products` con `page`/`limit` (máx 100).
  * `price` es **entero en CLP en el 100%** de los casos — sin la trampa de
    `currency_minor_unit` de Woo.
  * `/api/mcp` **no está prohibido** por el robots; los `Disallow` de `/api/` son
    `analytics` y `cart`. El bloque `User-agent: *` **no declara `Crawl-delay`**.
  * ⚠️ **Dos de los tres hosts necesitan `www.`**: `biopetshop.cl` y
    `todoparasumascota.cl` contestan **301** y recién el `www.` da 405. Si la
    familia no sigue redirects, se lee como "no existe".

Lo que la familia tiene que resolver, y que es donde está el trabajo de verdad:
  1. **El patrón del repo es una subclase por tienda** con `slug` y `base_url` de
     clase, y `stores.adapter` apunta a la subclase, no a la familia (§Pasos 1.3).
     Son ~5 líneas por tienda más su docstring — **y obliga a reconstruir la
     imagen antes de migrar**, que es la parte que importa.
  2. **El stock.** Tu propia medición lo marca: `biopetshop` da 1.213 `true` y
     1.111 `false`, `lamascota` da 105 `true` y ninguno `false`. Un listado donde
     nada está agotado es sospechoso: o la tienda no publica agotados, o el campo
     no significa lo que parece. **Medilo antes de confiar**, y el fixture tiene
     que incluir un agotado o la guarda no se ejercita.
  3. **El GTIN es por tienda, no por plataforma**, y lo dijiste vos: 89,6% en
     `todoparasumascota`, 73,3% en `lamascota`, **0,1% en `biopetshop`**. La
     familia lo expone cuando está y no lo inventa cuando no. Ante la duda no se
     agrupa (regla 6).
  4. **El presupuesto de requests por tienda**, que con 100 por página sale de
     `ceil(productos/100)`. Anotalo en el header de la migración.

⚠️ **Y el GTIN es el hallazgo mayor, tratalo como tal.** `PLAN_EXPANSION` dice que
es lo único que desbloquearía el cross-store, que hoy da **cero mensajes**, y
ninguna familia del repo lo aporta en esta vertical (Shopify 0 de 5.042, Woo
ningún atributo). Dos de estas tres lo traen. Pero **no toques
`catalog/identity.py`** en el mismo cambio: primero que entren los GTIN, después
se mide si el cross-store aparece. Una cosa por vez.

NÚMEROS DE MIGRACIÓN — barré, no confíes en este prompt
El máximo global al escribir esto era **60** (`60_casaroyal`, del agente 2), así
que lo libre es el **61**. Pero el agente 2 está trabajando en paralelo:

    for d in ~/servicios/ofertoon*; do
      find "$d/migrations" -maxdepth 1 -name '*.sql' -printf '%f\n' 2>/dev/null
    done | grep -oE '^[0-9]+' | sort -n | tail -1

Tomá **máximo + 1** justo antes de escribir el archivo. **Gana el barrido.**

LO QUE YA ESTÁ EN PRODUCCIÓN — medido, no heredado
  * **Tu 58 y tu 59 están aplicadas.** `mascotas` es categoría (θ 0.250 sin
    calibrar, piso 10) con tema propio de cuota 20 **sin cablear**, y `petvet` y
    `dandipet` están conectadas en `publish_enabled=FALSE`.
    🟢 **`dandipet` ya ingirió 441 items en su primera corrida, `status=ok`.**
  * **40 tiendas, 817 llaves, 18 categorías, 58 migraciones.**
  * **La regla 7 del CLAUDE.md ya está corregida** con tus dos valores
    (`refurbished`, `server_hw`) y los otros cinco, con total y fecha. Gracias.
  * ⚠️ **Traéte `main` antes de empezar**: tu árbol tiene el checksum viejo de la
    57, y eso bloquea aplicar **cualquier** migración posterior, la tuya incluida.

        git fetch ../ofertoon main && git merge FETCH_HEAD

QUÉ NO TOCAR
  * `scrapers/base.py` (la guarda la escribe el dueño), `curation/ranker.py`,
    CLAUDE.md y TRAMPAS → no son tuyos.
  * **`solvet`, `vetera`, `bpets` y `agropets` siguen en pausa.** Tu razón para
    `solvet` es mejor que la anterior y queda: no la frena la cobertura ni los
    fármacos, la frena **no tener llave de catálogo** — 22 ejes de marca de 6-13
    productos dejan el canario casi ciego. `vetera` y `bpets` esperan la guarda.
  * 🔴 **Nunca aplicar migraciones ni reiniciar scraper/publisher.**
  * ⚠️ **Nunca editar una migración aplicada, ni sus comentarios.**
  * ⚠️ **Tu base de test con nombre propio**, y no le pegues a una tienda que el
    agente 2 esté midiendo: el `RateLimiter` es por proceso.

CÓMO SE TRABAJA ACÁ
  * **Verificá el efecto, nunca el mensaje.**
  * **Un control tiene que ejercitar la misma cadena que la consulta real.** Es
    tu propia lección de hoy, y la pagamos los dos.
  * **Si un número de un documento decide tu trabajo, re-medilo.**
  * **No commitees a `main` ni pushees** — commiteá en tu rama, y commiteá
    seguido: la unidad de trabajo va entera en un árbol.
  * **Avisá cualquier decisión que tomes por tu cuenta.** Honestidad 100%.
```
