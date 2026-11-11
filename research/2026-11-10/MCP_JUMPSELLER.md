# El MCP de Jumpseller sirve el catálogo — y con GTIN

Medido el **2026-11-10** con los headers del proyecto. **Invierte la conclusión
de `INVESTIGACION_mascotas.md` §4**, que decía que Jumpseller no valía la pena.

> ⚠️ Esa conclusión mía estaba construida sobre un `Crawl-delay: 60` que **no
> existe** para nosotros: la sonda del documento de candidatos buscó la directiva
> en todo el archivo en vez del bloque `User-agent: *`. Re-medido acá volcando el
> robots completo de las tres. **Es el mismo error de parseo por bloques que este
> repo ya cometió tres veces** — y esta vez me costó una conclusión entera, no un
> dato suelto.

---

## 1. Lo que re-medí del robots, de primera mano

Volcado completo de los tres, aislando el bloque que nos aplica:

| tienda | `/api/mcp` prohibido para `*` | presupuesto declarado para `*` |
|---|---|---|
| `lamascota.cl` | **no** | **ninguno** |
| `www.biopetshop.cl` | **no** | **ninguno** |
| `www.todoparasumascota.cl` | **no** | **ninguno** |

Los `Disallow` de `/api/` son `/api/analytics/`, `/api/cart` y `/api/cart/`. El
bloque `*` de las tres **no declara `Crawl-delay`, `Request-rate` ni
`Visit-time`**, así que rige el default conservador del proyecto.

Y el endpoint **se anuncia solo**, en un comentario de la primera línea:

```
# MCP endpoint: https://www.todoparasumascota.cl/api/mcp
```

⚠️ **Dos de los tres hosts necesitan `www.`**: sin él, `biopetshop.cl/api/mcp` y
`todoparasumascota.cl/api/mcp` contestan **301**, que leído sin seguir el
redirect parece "no existe".

## 2. Qué es: un MCP server de storefront, sin credenciales

JSON-RPC 2.0 sobre HTTP. `initialize` contesta:

```json
{"protocolVersion":"2024-11-05","capabilities":{"tools":{}},
 "serverInfo":{"name":"jumpseller_storefront","version":"0.1.0"}}
```

**No pide token ni credenciales** — si las hubiera pedido, acá se terminaba
(regla 6 de §Investigación: se pide acceso, no se evade). `tools/list` expone
**siete** herramientas:

| herramienta | para qué |
|---|---|
| **`list_products`** | catálogo paginado: `page`, `limit` (máx **100**), `category` |
| `search_products` | búsqueda por nombre/descripción/SKU |
| `get_product` | ficha por id o permalink |
| `list_categories` · `get_category` | la navegación de la tienda |
| `get_store_info` · `search_policies` | metadatos y páginas de la tienda |

## 3. 🟢 Trae precio, stock Y GTIN — las tres cosas

Recorrido del catálogo completo de las tres por `list_products` (`limit=100`):

| tienda | productos | **filas** | requests | **seg** | `barcode` crudo | **GTIN usable** |
|---|---|---|---|---|---|---|
| `www.biopetshop.cl` | 2.324 | **2.959** | 24 | 46,6 | 0,1% | **0,3%** |
| `www.todoparasumascota.cl` | 865 | 865 | 9 | 16,6 | 89,6% | **51,8%** |
| `lamascota.cl` | 105 | **131** | 2 | 2,3 | 73,3% | **60,3%** |
| | 3.294 | **3.955** | **35** | **65,5** | | |

Las **filas** son más que los productos porque las variantes se emiten aparte.
Los segundos son **reloj de pared de una corrida real de `discover()`** (medido
el 2026-11-10), no aritmética: **65,5 s para las tres**, el **0,87%** de la
pasada de hoy (~125 min, 815 corridas), lejísimos de `PASS_WINDOW = 2 h`.

Tres cosas que esto cambia:

1. **`price` es entero en CLP en el 100% de los casos** (105/105, 2.324/2.324,
   865/865). No tiene la trampa de `currency_minor_unit` de la Store API de Woo.
2. **`stock_available` es booleano y discrimina de verdad**: 52% y 77% de
   agotados en dos de las tres.
   🔴 **CORREGIDO el 2026-11-10 (más tarde el mismo día): lo que escribí de
   `lamascota` era falso.** Acá decía que da `true` en 105 de 105 y que por eso
   "oculta lo agotado, patrón Urban Comercial". La corrida real de `discover()`
   —no el fixture, que pasaba en verde— dio **131 filas con 20 agotadas**: el
   stock vive en la **variante**, y de sus 49 variantes **20 están agotadas**.
   El campo del producto se comporta como un **OR sobre las variantes** (no hay
   ningún producto con todas agotadas, así que ninguno puede decir `false`).
   ⇒ **Leer solo el nivel de producto marcaría 20 variantes agotadas como
   disponibles.** La familia lee la variante cuando hay variantes.
3. 🟢 **GTIN, y hay dos números que no son el mismo.** La cobertura **cruda**
   del campo es 89,6% y 73,3%; el **GTIN usable** tras `normalize_gtin`, medido
   sobre las filas que la familia emite, es **51,8%** y **60,3%**. El primero es
   el que se reporta fácil y el segundo el que sirve — **corregido el 2026-11-10
   después de medirlo con el adaptador real**: yo había puesto el crudo.
   Igual es todo lo que hay: ninguna otra familia aporta nada acá (Shopify 0 de
   5.042 variantes, Woo ningún atributo), y `PLAN_EXPANSION.md` §1 pregunta 7
   dice que el GTIN "es lo único que desbloquearía el cross-store, que hoy da
   cero mensajes".

   🔎 **La brecha de 37 puntos es un apóstrofo.** De los 775 barcodes de
   `todoparasumascota`, **324 (41,8%) no son solo dígitos**: vienen como
   `'742832770620`, con el prefijo que Excel pone para no reformatear el número.
   Los otros descartes son 3 (largos 7, 11 y 15). **Limpiarlo subiría el usable
   de 51,8% a ~89% y es la mejora de mayor retorno que queda en esta familia.**
   No la hice: tocar la identidad del producto es una decisión aparte y el orden
   acordado es primero entrar los GTIN y después medir el cross-store.
   ⚠️ `biopetshop` trae 10 usables en 2.959 filas, así que es **por tienda y no
   por plataforma**.

## 4. El costo, que es el número que decide

**3.294 productos en 35 requests.** A 0,5 rps son **~70 segundos** para las tres
juntas, contra los 99-168 min que ya dura la pasada y los 120 de `PASS_WINDOW`.

Comparado con lo que yo había estimado ayer sobre el `Crawl-delay` falso:

| | ayer (con el 60 s falso) | hoy, medido |
|---|---|---|
| las tres Jumpseller de mascotas | ~187 min | **~70 s** |
| conclusión | "no vale la pena" | **es la plataforma de mejor retorno** |

Y el retorno real es mayor que "seis tiendas comparten plataforma": es que el MCP
da **catálogo + stock + GTIN en un solo endpoint paginado**, que es más de lo que
dan `woo_family` y `shopify_family`.

## 5. Para el agente 2: qué podés dar por hecho y qué medir por tienda

`jumpseller_family` está escrita y es de las seis, no de mis tres
(`scrapers/stores/jumpseller_family.py`, migración 62 como referencia).
Para `mgmimportaciones`, `maderagarage` y `arte-insumos` **conectar es una
subclase de ~5 líneas más la fila**, como en Woo y Shopify.

### Dalo por hecho — es de la plataforma, lo medí en tres tiendas

| | |
|---|---|
| endpoint | `https://<host>/api/mcp`, JSON-RPC 2.0 sobre **POST**, **sin credenciales** |
| server | `jumpseller_storefront 0.1.0`, 7 herramientas |
| catálogo | `list_products` con `page` y `limit` (**máx 100**); sin `category` devuelve todo |
| precio | **entero en CLP**, 3.294 de 3.294. La familia igual lo valida y descarta no enteros |
| transporte | puede contestar JSON plano o **SSE** (`data: {…}`); `_desempaquetar` resuelve las dos |
| errores | un `error` JSON-RPC o un `isError` levantan `MCPError`, que **no** se confunde con catálogo vacío |
| paginación | corta sola cuando la página viene incompleta; `NotAListingPage` si la pág. 1 está vacía |

### Medí esto en CADA una — por tienda, no por plataforma

1. 🔴 **El `www.`** Dos de mis tres contestan **301** en `/api/mcp` sin él, y un
   301 en POST puede degradarse a GET. **El `base_url` de la subclase lleva el
   host final**, no se confía en el redirect. Probá los dos.
2. 🔴 **El `robots.txt` por BLOQUE `User-agent: *`, no por archivo.** Es el error
   que me costó una conclusión entera: el `Crawl-delay: 60` que yo heredé estaba
   bajo `SemrushBot`. Verificá que `/api/mcp` no esté en los `Disallow` (en mis
   tres, los de `/api/` eran `analytics` y `cart`) y si el bloque declara
   presupuesto.
3. 🔴 **`stock_available` a nivel VARIANTE, no de producto.** En `lamascota` los
   105 productos dicen `true` y **20 de sus 49 variantes están agotadas**: el
   campo del producto se comporta como un OR. Leer el del producto publicaría
   productos agotados. La familia ya lee el correcto; lo que tenés que medir es
   **la tasa de agotados**, que va de 0% a 77% entre mis tres y cambia cualquier
   cálculo de volumen de ofertas.
4. **Si hay variantes y si difieren en precio.** De las 1.248 de `biopetshop`,
   **378 (30,3%) tienen precio distinto del producto**; `todoparasumascota` no
   tiene ninguna variante. La familia emite por variante cuando hay y por
   producto cuando no, así que no hay nada que configurar — pero **las filas que
   genera una tienda no son sus productos** (biopetshop: 2.324 productos →
   2.959 filas) y eso es lo que cuenta para el presupuesto y para el canario.
5. **La cobertura de `barcode`, y midela USABLE y no cruda.** Es la trampa en la
   que caí: 89,6% crudo contra 51,8% usable, porque 41,8% trae un apóstrofo de
   Excel. Contá `normalize_gtin(barcode, sku)` no nulos sobre las filas emitidas.
6. **El conteo de páginas y el reloj.** `ceil(productos/100)` da los requests,
   pero medilo con reloj: mis tres dieron 35 requests y **65,5 s**. Si alguna de
   las tuyas es grande, es el número que decide contra `PASS_WINDOW`.
7. **El máximo de precio sobre el catálogo completo** (pregunta 10). Mis tres no
   usan centinelas (máx $99.000 / $300.000 / $109.990), pero `vetera` y `bpets`
   de la misma vertical sí los usan **por debajo** del techo global.
8. **Si declara el total de la categoría.** Las mías **no**, así que van con el
   canario estadístico y no con el exacto.

### Lo que NO hace falta remedir
El esquema de `list_products`, la forma del producto, el prefijo `v` del
`store_sku` (los GID salen de dos secuencias y podrían colisionar), ni el
filtrado de GTIN. Eso ya está en la familia y en sus 18 tests.

## 6. Las doce preguntas: cerradas (actualizado 2026-11-10, tarde)

Cuando escribí este documento faltaban cinco. Con la familia escrita y medida,
**quedan once contestadas y una que la plataforma no da**:

| # | pregunta | resultado |
|---|---|---|
| 1 | plataforma real | MCP `jumpseller_storefront 0.1.0` |
| 2 | robots y `Crawl-delay` | `/api/mcp` permitido; bloque `*` **sin presupuesto** |
| 3 | headers | pasa con `DEFAULT_USER_AGENT` |
| 4 | paginación y fin | `page`/`limit` 100; corta con página incompleta |
| 5 | **orden estable** | ✅ dos recorridos completos de cada una: cobertura **1,0000**, cero duplicados y **el mismo orden** |
| 6 | total declarado | ➖ **no lo declara** → canario estadístico, no exacto |
| 7 | GTIN | usable **51,8% / 60,3% / 0,3%** (crudo 89,6% / 73,3% / 0,1%) |
| 8 | `price_normal` | 62,9% / 25,7% / 0,1% ⇒ el θ **no** se fija midiendo acá |
| 9 | stock | real, **a nivel variante** |
| 10 | centinelas | máximos $300.000 / $109.990 / $99.000, **sin repdigits** |
| 11 | llaves disjuntas | ✅ `all` cubre el catálogo y es disjunta consigo misma |
| 12 | costo | **35 requests, 65,5 s de reloj**, 0,87% de la pasada |

## 7. Y una lección sobre mis propios tests, que me costó dos agujeros

La revisión encontró que mi test `…no_lo_hereda_del_padre` **no atrapaba el bug
que lleva en el nombre**: el selector elegía un padre `False` con variante
`False`, o sea las dos lecturas coincidían y el test pasaba igual con el parser
roto.

Barrí el resto con la misma vara —**rompiendo el parser a propósito y mirando si
la suite se queja**— y encontré **dos agujeros más míos**:

```
✅ se queja   stock del padre en vez de la variante
✅ se queja   se cae el prefijo v del store_sku
✅ se queja   barcode crudo sin normalize_gtin
🔴 PASA       precio de la variante tomado del padre      ← agujero
🔴 PASA       no se filtra el antes <= precio (variante)  ← agujero
✅ se queja   parse_price redondea en vez de descartar
```

El primero es el **mismo bug que el del stock, en el precio**, y decide más
series: 378 de 1.248 variantes de `biopetshop` tienen precio distinto del
producto. Mi test de granularidad contaba filas y afirmaba que los `store_sku`
no se repiten, pero **no miraba un solo precio**.

Escribí los dos que faltaban y re-corrí la mutación: **los seis mutantes caen**.

**La regla que me llevo, encadenada con las dos anteriores:**

1. Un control tiene que ejercitar la **misma cadena de casts** que la consulta
   real (el cero falso de los repdigits, por `numeric(12,2)`).
2. Un control tiene que ejercitar el caso donde **las dos lecturas difieren** (el
   stock del padre y de la variante).
3. Y la forma barata de saber si un test protege algo es **romper el código y
   mirar si la suite se queja**. Si no se queja, el test no existe — por más
   que su nombre diga lo contrario.
