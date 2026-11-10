# TRAMPAS.md — lo que ya costó tiempo

Catálogo de trampas verificadas contra producción. **No se lee entero**: se busca
la sección de lo que estás haciendo y se lee esa.

Vive aparte de [`CLAUDE.md`](CLAUDE.md) a propósito. Era el **63% de ese archivo**
—598 de 942 líneas— y eso lo volvía inservible como puerta de entrada: quien va a
tocar el publisher no necesita saber cómo pagina Magento, y quien conecta una
tienda no necesita el etiquetado del backtest.

**Cada viñeta es una medición con fecha, no una opinión.** Si vas a contradecir
una, medí de nuevo y actualizala con lo que midas — pero leela antes, porque casi
todas existen porque alguien ya probó el camino obvio.

## Índice

**A.** Llegar al catálogo: robots, User-Agent y bloqueos — 10 trampas. Todo lo que hace que una tienda parezca inaccesible sin estarlo — y al revés.
**B.** Elegir las llaves: catálogo o vitrina, y solapamiento — 10 trampas. Una llave mal elegida construye 30 días de serie equivocada sin un solo error.
**C.** Paginación y completitud — 11 trampas. Cómo se enumera un catálogo entero, y cuándo el canario exacto es sostenible.
**D.** Precio, stock e identidad del producto — 18 trampas. Qué número se guarda como `price_effective`, y qué cosa es un listing.
**E.** Las guardas: canario, agujero y volumen — 13 trampas. Tres alturas distintas, y los modos de falla que no veía ninguna.
**F.** Infraestructura, Docker y verificación — 17 trampas. Los fallos silenciosos: donde el mensaje de éxito y el de «no hizo nada» son el mismo.
**G.** Detector, θ, backtest y publicación — 10 trampas. Lo que decide si una señal es una oferta de verdad, y cómo se mide.


---

## A. Llegar al catálogo: robots, User-Agent y bloqueos

Todo lo que hace que una tienda parezca inaccesible sin estarlo — y al revés.

- **Un HTTP 200 no significa que el adaptador funcione.** Easy hace UA-sniffing
  (200 + home), PC Factory acepta solo nombres en `categorias`, Paris ignora los
  parámetros de paginación del SSR (por eso el adaptador va contra el
  microservicio de catálogo), SP Digital devuelve `edges: []` con 200 si el id
  de categoría no existe. Eso es lo que el canario de `runner.py` vigila.

- **Prat también bloquea por User-Agent, pero responde 429 y eso cuesta más
  caro.** Verificado el 2026-10-01 aislando la variable, 4 intentos de cada uno
  contra la misma URL: con `DEFAULT_USER_AGENT` da **HTTP 429 las 4 veces**, con
  `BROWSER_USER_AGENT` **HTTP 200 las 4 veces**. Los dos UA son idénticos salvo el
  sufijo `(+ofertascl-bot)`: lo que bloquea es ese token, no la tasa. **El 429 es
  la trampa**, porque parece un límite de tasa legítimo y la reacción natural
  —bajar `rate_limit_rps`— no lo arregla nunca. Costó tres pasadas completas
  (30-sep 15:36 → 1-oct 15:37, 6 corridas, las dos categorías, `FetchError:
  agotados 3 reintentos`) sin una sola observación de la tienda, justo cuando su
  reloj de `MIN_DAYS` había arrancado de cero con la migración 22. Regla general:
  **ante un 429 persistente, probar `BROWSER_USER_AGENT` ANTES de tocar el rps.**

- **Y el caso inverso existe: Unimarc rechaza el UA de NAVEGADOR y acepta el
  identificable.** Medido el 2026-11-06 aislando la variable, 4 intentos de cada
  juego contra la misma URL: `DEFAULT_USER_AGENT` **200 las 4 veces**,
  `BROWSER_USER_AGENT` **403 las 4 veces**, `BROWSER_HEADERS` **200 las 4 veces**.
  Lo que su borde rechaza no es el token `(+ofertascl-bot)` sino un UA de
  navegador **sin el resto de los headers que un navegador manda** — o sea
  exactamente el atajo que funciona en Prat, Easy y Ferretek. Por eso
  `UnimarcAdapter` no pasa `BROWSER_HEADERS` ni fuerza `BROWSER_USER_AGENT`, que
  la rompería, y se queda con el default de `HttpClient`. Verificado además sobre
  una paginación completa (5 págs, 241/241, cinco 200), no solo sobre requests
  sueltas. **Moraleja: los tres juegos se prueban aislando la variable, no se
  copia el del adaptador de al lado.**

- **`Crawl-delay` no es el único presupuesto que una tienda declara, y hay dos
  directivas que el proyecto no conoce.** Medido el 2026-11-10 en el bloque `*`
  de `all-vet.cl`:

      Crawl-delay: 60
      Request-rate: 6/60m          ← seis requests por HORA
      Request-rate: 3/60m 1200-0300  ← tres, fuera de la ventana
      Visit-time: 0300-1200        ← solo se puede recorrer de 03:00 a 12:00

  `Request-rate` y `Visit-time` **no las lee nada del sistema**: el
  `RateLimiter` solo entiende rps. O sea una tienda puede declarar un
  presupuesto que el adaptador no sabe honrar, y respetarlo o no es una decisión
  que hoy no está en ningún lado. Con 6 requests/hora, un catálogo de 300
  productos tarda **50 horas** — no entra en ninguna pasada, y el problema no es
  el techo de página 1 sino el presupuesto.
  **Al investigar, leer el bloque entero y no solo los `Disallow`.** Una sonda
  que busca `crawl-delay` y disallows deja estas dos invisibles: pasó con el
  documento de candidatos del 9-nov, que registró de `all-vet.cl` solo el
  `Disallow: /*?`.

- **Ferretek bloquea por User-Agent.** El Varnish que tiene adelante responde
  `403 Empty UA blocked` a cualquier cosa que no parezca un navegador —el
  `robots.txt` incluido—, así que su adaptador manda `BROWSER_USER_AGENT`. Es el
  mismo caso que el UA-sniffing de Easy: un 403 acá no es anti-bot serio.

- **SP Digital declara `Crawl-delay: 5`** en su `robots.txt` y el adaptador lo
  respeta con `rate_limit_rps = 0.2`. No lo subas sin releer el robots.

- **Un 503 de una API que la tienda NO USA no dice nada del origen.** Tottus
  estuvo descartada semanas como "el borde pasa, el origen falla" porque su API
  VTEX contesta 503 y sus rutas 526. Las dos cosas son ciertas y ninguna
  significaba eso: Tottus **no es VTEX**, corre la plataforma de Falabella
  (`__NEXT_DATA__`, 641 menciones de `falabella` en su home, cero de `vtex`), así
  que el 503 `no healthy upstream` era la respuesta a una ruta inexistente y el
  526 un `store_key` inventado (`/category/` en vez de `/lista/`). Antes de
  declarar roto un origen, **verificar qué plataforma usa la tienda de verdad**.
  Y el 200 de su home no probaba nada: venía con `cf-cache-status: HIT` y `age:
  2381`, o sea de la cache de Cloudflare y no del origen.

- **El sitemap de una tienda puede estar viejo, y entonces sus redirecciones
  fabrican solapamiento.** Jumbo y Santa Isabel reorganizaron su taxonomía: las
  URLs que PLAN_SUPERMERCADO §4 había medido ahora responden 301, y dos raíces
  distintas del sitemap caen **en el mismo destino** (`desayuno` → `/despensa`,
  `congelados` → `/lacteos-huevos-y-congelados`). Dos `store_key` que redirigen al
  mismo lugar escriben dos `price_points` del mismo listing por pasada y lo hacen
  pesar el doble en su propio p50 — y el adaptador no lo ve, porque para él son
  dos llaves. **Las llaves salen de la navegación vigente de la tienda, no de su
  sitemap.**
  ⚠️ El caso más caro de esa trampa apareció al conectar belleza:
  **`jumbo.cl/farmacia` ya no existe y redirige a `/bebe-y-jugueteria`**. Una
  llave con ese nombre no falla ni avisa — ingiere **juguetes bajo belleza** con
  HTTP 200 y un listado perfectamente válido, y construye 30 días de serie de
  precios equivocada antes de que alguien lo note. Es el mismo modo de falla que
  `cat2049/Audifonos` de Falabella (la página con la forma correcta y el contenido
  equivocado), pero fabricado por una redirección en vez de por un id mal
  adivinado: acá el tamiz no es contar nombres sino **mirar la URL efectiva**, que
  es lo que delata que `/farmacia` terminó en otra parte. Es el mismo principio que la llave `cat2049/Audifonos` de Falabella:
  la llave correcta la publica la tienda, no la adivina uno.

- **Y una medición de hace dos semanas puede estar vieja igual que el sitemap.**
  Ese mismo plan concluyó que Jumbo y Santa Isabel **no paginan** —"probadas ocho
  variantes, las ocho devuelven los mismos 40 primeros"— y de ahí salía una
  estrategia de elegir a mano hojas de ≤40 productos, de las que solo 6 de 14
  entraban. Medido el 2026-11-04: **paginan con `?page=N` y sin tope de
  profundidad** (`jumbo/despensa` 83 páginas, 82×40+19 = 3.299 = su total
  declarado; la 84 da 404). Alcanzan los departamentos, 5 llaves por tienda. Antes
  de construir sobre una restricción medida, volver a medirla.


- **Un veredicto de «bloqueada» caduca, y este repo se equivocó en cuatro
  tiendas a la vez.** El 2026-11-05, con los mismos headers que ya usa el
  proyecto y sin navegador, una revisión reabrió lo que estaba cerrado:

        Unimarc      "bloqueada de verdad, once accesos probados, 403 en todo,
                     hasta smu.cl; lo único que quedaría es evasión"
                     → catálogo Next.js paginado, **719 de 719 SKUs**, 243 con
                       precio Club. Hay 435 KB de precios en research/2026-11-05/
        PC Express   "403" → era el HOST equivocado: `pcexpress.cl` da 403 y
                     **`tienda.pc-express.cl` entrega catálogo, precios y
                     paginación**
        Imperial     "403 de Akamai, descartada: es bloqueo, no caída"
                     → listado con 11 precios; el 520 reaparece al repetir, o sea
                       es INESTABILIDAD, no bloqueo
        Ripley       "el hueco más grande del sistema, sin API pública"
                     → `__NEXT_DATA__` con 907 de 917 entradas únicas

  Las cuatro conclusiones viejas eran mías y las cuatro eran falsas. El patrón no
  es "me equivoqué": es que **probar la portada y el robots de un dominio no es
  investigar una tienda**. Un 403 en `www` no dice nada de un subdominio de
  tienda; un 403 de hoy no dice nada del de la semana que viene; y un 520 que se
  repite es un origen inestable, que se trata distinto que un WAF.
  ⚠️ Lo que **sí** aguantó la reprueba: Decathlon, MTS y Adidas siguen en 403 de
  portada. Y ahí hay una inversión que conviene recordar — **que el `robots.txt`
  responda 200 no significa que el catálogo esté accesible** (Adidas), igual que
  un 403 en el robots no significa que la tienda esté cerrada (Ferretek).

---

## B. Elegir las llaves: catálogo o vitrina, y solapamiento

Una llave mal elegida construye 30 días de serie equivocada sin un solo error.

- **Las categorías de una tienda se solapan, y eso duplica observaciones.** Las
  vitrinas (`Ofertas`, `Outlet`, `Marcas`, `Despacho Gratis`) repiten los
  productos del catálogo, y las hojas suelen estar contenidas en su paraguas.
  Dos `store_key` solapados escriben dos `price_points` del mismo listing por
  pasada y lo hacen pesar el doble en su propio p50. Verificá que toda llave
  nueva sea disjunta **sobre SKUs reales** antes de meterla en la migración.

- **Una llave puede ser una vitrina curada a mano y no un catálogo — y cuando el
  comerciante la reedita, mata series sin avisar.** Prat cambió
  `herramientas-electricas` el 2026-09-25: de 345 items a 131, y **240 de los 246
  listings que dejó de mostrar seguían a la venta** (verificado contra las 39
  páginas de su `/products.json`). No fue rotación de catálogo ni un bug del
  adaptador. El tamiz que las separa es el stock: las colecciones que son
  catálogo vienen filtradas por disponibilidad (`jardin` y
  `herramientas-y-maquinarias` traen 100% con stock, el catálogo entero 71%), las
  vitrinas no (`herramientas-electricas`: 54%). Y **no asumas jerarquía**: esa
  vitrina tenía solo 71 de sus 131 SKUs dentro del paraguas homónimo. Ver la
  migración 22.

- **En Falabella, una llave puede devolver la página correcta con el contenido
  equivocado, y la guarda del adaptador NO lo ve.** `cat2049/Audifonos`,
  `cat1012/Audio` y `cat70028/Audio` devuelven HTTP 200, 60 productos y **pasan
  `NotAListingPage`** — pero el contenido es impresoras, soportes de TV y cámaras.
  La guarda detecta la página con la *forma* equivocada, no la que tiene forma
  correcta y *contenido* equivocado. Si una de esas entra en una migración, el
  sistema construye 30 días de serie de precios de impresoras bajo `tecno-audio`
  antes de que alguien lo note. El tamiz es **contar qué fracción de los nombres
  coincide con la categoría**: la llave buena da 99%, esas tres ~0%. Hacelo con
  tildes normalizadas — medir "Botines-Mujer" con el patrón `botin` dio 32% y era
  un bug del clasificador, no de la llave. La llave correcta sale de la navegación
  propia de la tienda (buscar el término y leer los `/category/catNNN/Nombre` que
  ella misma enlaza), no de adivinar el id. Ver migraciones 23 §5 y 24 §7.

- **`FalabellaAdapter` no deduplica entre categorías**, a diferencia del Magento de
  Andesgear (`dedupe_across_categories`). Por eso en Falabella el solapamiento
  entre llaves **no es inocuo** y hay que elegir: `cat2083/Zapatillas` es el
  paraguas de `Zapatillas-Hombre` y `Zapatillas-Mujer` (solapa 7% y 20%), y esas
  dos solapan 4% entre sí. Entra el paraguas, no las hojas.

- **Andesgear cross-lista el mismo SKU en varias categorías** (`montana-nieve/*`
  re-lista lo de `hombre/*`, `mujer/*` y `escalada/*`; el calzado unisex está en
  hombre y en mujer). Por eso su adaptador tiene `dedupe_across_categories`: el
  SKU se emite una vez por pasada y gana la primera llave del orden de
  `db.load_store_targets` —que por eso ordena también por `store_key`—. Es inocuo
  **solo porque los solapamientos medidos caen dentro de la misma categoría
  interna**; una llave que cruce dos categorías internas rompe el supuesto.

- **El `categorySlug` de un producto NO sirve para verificar que una llave trae
  lo que dice.** Mide la categoría **principal** que la tienda le asignó, y esa
  puede ser una vitrina estacional. En Unimarc, `bebidas-y-licores` medido con ese
  campo da **34%** de coincidencia y se ve igual que el caso `cat2049/Audifonos`
  de Falabella (forma correcta, contenido equivocado) — y no lo es: el contenido
  es Coca-Colas, cervezas y vinos, pero 32 de las 50 entradas de la página 1
  tienen `categorySlug` = `fiestas-patrias/bebestibles/*`. El tamiz de la
  fracción de coincidencia hay que hacerlo sobre el **nombre** del producto o
  sobre `categories[]`, nunca sobre el slug de categoría. Y de paso: esa vitrina
  transversal existe y **no debe ser una llave**, porque cross-lista catálogo que
  ya entra por su departamento.

- **No se conectan categorías de precio estacional.** `Frutas-y-Verduras` y
  `Carnes` de Tottus quedaron afuera a propósito, y no por tamaño: el p50 de 60
  días de un tomate no es una baseline, es el promedio de dos temporadas
  distintas, y el detector marcaría "oferta real" cada vez que baja la
  estacionalidad. Es el mismo criterio que excluye los días degradados del
  backtest — mejor no medir que medir algo que no significa lo que dice.

- **Medir sobre la página 1 miente, y no solo para los GTIN de Paris.** La
  página 1 de un listado suele venir ordenada por promoción: en Tottus,
  `Aseo-y-Limpieza` declaraba descuento en el **79%** del catálogo mirando 48
  productos y en el **43%** mirando 192. Esa diferencia alcanzaba para concluir
  que había dos comportamientos de precio y crear dos categorías con θ distinto,
  cuando con 4 páginas por llave la distribución es una sola (p50 del descuento
  declarado 18-22% en las cinco). **Cualquier fracción medida sobre una sola
  página no sirve para decidir una categoría.**

- **El bloque patrocinado de un listado se sirve además de su posición natural.**
  En Jumbo la página 1 de `leches` abre con 4 productos marcados "Patrocinado" que
  reaparecen más adelante en el recorrido: 298 filas → 294 únicos; en
  `chocolates-galletas-y-snacks`, 1.873 → 1.824. Por eso `cencosud_family`
  deduplica en la pasada entera, como `AndesgearAdapter` — con la misma letra
  chica: es inocuo **solo mientras las llaves que se solapan mapeen a la misma
  categoría interna**, porque gana la primera del orden de `db.load_store_targets`
  y `belleza` ordena antes que `supermercado`.

- **En Sparta, el dedupe entre categorías cambia el θ de un producto.** Las
  nueve raíces sugeridas por la investigación del 2026-11-04 se solapan 1,72×
  y algunas cruzan `deporte-vestuario` con `deporte-equipamiento`.
  `db.load_store_targets` ordena por `category_slug` **antes** que por
  `store_key`: equipamiento gana alfabéticamente, así que una prenda compartida
  podría puntuarse con θ=0,250 en vez de 0,350. Ordenar las llaves no lo
  corrige. La primera tajada de la migración 52 elige 63 hojas que dieron
  **cero SKUs cruzados** entre sus tres categorías internas en dos mediciones
  (2026-11-04 y 2026-11-06; 1.208 SKUs únicos en la segunda). El dedupe queda
  dentro de cada categoría. Ver `research/2026-11-07/sparta.md`.

- 🔴 **Separar una categoría nueva de una llave que ya ingesta NO mueve ni un
  listing, y el backfill no se puede escribir como un `UPDATE`.** Dos cosas
  distintas, las dos medidas el 2026-11-09 al separar `mascotas` de
  `supermercado` (migración 58):
  1. `db.upsert_listing` hace `category_id = COALESCE(listings.category_id,
     EXCLUDED.category_id)` a propósito —si mandara la última pasada, un listing
     rebotaría de categoría y con él su θ—. Así que re-apuntar la llave solo
     afecta a los SKUs **nuevos**: los 1.497 que ya estaban siguen en la
     categoría vieja para siempre. Y "nuevos" es poco: el régimen estable de las
     cuatro cadenas de supermercado es de **23 a 90 listings nuevos por día en
     todas sus llaves juntas**, o sea 1-5 de la categoría que se separa. Para
     llenar un tema eso no es lento, es inviable.
  2. El arreglo obvio —`UPDATE listings SET category_id … WHERE la llave es X`—
     **no es expresable**: `store_key` existe en `store_categories` (la config) y
     en `scrape_runs` (la corrida), **en ninguna tabla de items**. `listings` no
     guarda qué llave lo encontró y `price_points` solo tiene `listing_id`. Por
     URL tampoco: son slugs de producto, no rutas (de 30.799 listings de
     supermercado, 46 tienen "mascota" en la URL, y
     `alimen-cong-perro-cerdo-barf-200g` es alimento para perro y no está entre
     ellos). Por nombre es fuzzy y la regla 6 lo deja afuera.
     Lo único honesto es re-leer la llave de la fuente —una pasada devuelve sus
     `store_sku`, y `(store_id, store_sku)` sí identifica un listing— y eso es un
     script más una corrida del scraper, **no una migración**.
  Y hay dos efectos laterales que conviene saber antes: re-apuntar una llave le
  **resetea la historia al canario** (busca por `(store_id, category_id,
  store_key)`, así que las primeras 3 corridas van solo contra el piso de 5
  items) y **cambia el orden del dedupe** dentro de la pasada, porque
  `load_store_targets` ordena por `category_slug`.


---

## C. Paginación y completitud

Cómo se enumera un catálogo entero, y cuándo el canario exacto es sostenible.

- **La API de Paris es 1-indexada**: `page=0` devuelve HTTP 500. Costó dos
  diagnósticos falsos de "anti-bot".

- **VTEX contesta `206 Partial Content` y eso NO es un error.** El rango que se
  pide con `_from`/`_to` es parcial respecto del total, así que 206 es la respuesta
  normal y completa. `http.SUCCESS_STATUS = {200, 206}` lo cubre; antes el primer
  fetch de cualquier tienda VTEX moría con `FetchError: HTTP 206`. Se listan los
  códigos uno por uno y no "todo 2xx" a propósito: un 204 sin cuerpo devolvería
  `""` y el parser lo leería como catálogo vacío, que es el fallo silencioso que
  `NotAListingPage` existe para evitar.

- **El total de una categoría VTEX viene en un HEADER, no en el cuerpo**:
  `Resources: 0-49/2546`. Es la fuente de `completeness()`, o sea del canario
  **exacto**, y para leerlo está `HttpClient.get_with_headers`. Si el header falta
  se devuelve `None` y el runner cae al canario estadístico: degradar a la guarda
  más débil es correcto, inventar un total no.

- **VTEX corta la paginación profunda en ~2.500** (`_from` más alto da error), así
  que **las llaves son las subcategorías, nunca la raíz**. En Nike la raíz declara
  2.389 y ya roza el tope. `vtex_family.MAX_OFFSET` lo documenta y el adaptador
  avisa (`categoria_mas_grande_que_el_tope`) cuando una llave no se puede enumerar
  completa.

- **`product_list_limit` de Magento solo acepta los valores que el sitio ofrece.**
  Con `=96`, Kupfer responde **HTTP 200 y sirve 12 productos** —su default—: no
  clampea al máximo, ignora el parámetro. Por eso `magento_html.PAGE_SIZE` es 36
  (lo que lista su `<select id="limiter">`) y por eso subirlo a ojo reduciría el
  alcance a un cuarto sin un solo error.

- **Que una tienda de `magento_html` pagine o no lo decide su `robots.txt`.**
  Kupfer prohíbe `/*?p=`, así que trae cada categoría en **una** request y reporta
  lo que no entró vía `CountingAdapter` (`paginates = False`). Construmart no lo
  prohíbe, así que pagina con el tamaño por defecto —sin mandar
  `product_list_limit`, que roza su `Disallow: /*?limit=`— y corta en el
  `#am-page-count` que la tienda declara, sin probar nunca una página pasada del
  final.

- **El total declarado de Magento es el ÚLTIMO número del `toolbar-amount`, no el
  primero.** Sparta escribe "Artículos 1-36 de 1080" en **tres**
  `span.toolbar-number`; quedarse con el primero daba 1 para una categoría de
  1.080 y —lo peor— no fallaba ruidosamente: `canary_verdict` solo marca `partial`
  cuando lo enumerado es MENOR que lo declarado, así que 36 contra 1 pasaba `ok` y
  la guarda exacta quedaba anulada en silencio.

- **`max_pages` recorta el catálogo en silencio, y en la familia Falabella estuvo
  recortando diez días.** Eran 20 páginas × 48 = 960 productos por llave, contra
  `cat2083/Zapatillas` que declara **18.412**. El canario estadístico no puede
  verlo: el volumen enumerado es estable corrida a corrida, así que 960 de 18.412
  se ve igual de sano que 960 de 1.000 comparado contra su propia historia. El daño
  es sobre la baseline y es proporcional al exceso — la ventana se reposiciona
  entre días, así que de los 3.363 SKUs que `ropa-calzado` vio el 2-oct solo **107
  (3%)** seguían en la ventana diez días después, con 2,1 días observados de 8.
  Ahora son 55 páginas (2.640) y hay un aviso explícito
  `catalogo_mas_grande_que_la_ventana`. Al subirlo, 19 de las 21 llaves activas de
  la familia entran completas; solo Zapatillas (384 págs) y Audífonos (177) exceden.

- **La familia Falabella NO puede sostener un canario exacto, y conviene no volver
  a intentarlo** — a diferencia de `vtex_family`, `magento_html`, `ferretek` y
  `spdigital`, que sí lo implementan. Lo probé el 2026-10-12: la tienda **repite productos cuanto más
  profundo se pagina**, así que lo enumerado nunca alcanza lo declarado y el gap es
  función de la profundidad (Lavadoras 5 págs → 100%; Refrigeradores 8 → 99,7%;
  Notebooks 26 → 84%; Almacenamiento 37 → 77%; Smartphones 43 → 83%). Con el
  canario exacto encendido quedaban **19 llaves en `partial` permanente**, una de
  ellas por UN producto de 352 — y una alarma que suena siempre es una alarma
  apagada. `completeness()` devuelve `None` a propósito y la medición está en su
  docstring. Lo que sí hacía falta era conocer el total, y para eso alcanza el log.

- **`cencosud_family` tampoco sostiene un canario exacto, y esta vez el dato está
  a mano.** La tienda declara el total en el HTML y la paginación llega al final,
  así que el chequeo exacto se puede calcular. No se usa: sobre el recorrido
  completo de las diez llaves, **siete quedan entre 1 y 10 ítems cortas** y no de
  forma estable —`jumbo/despensa` dio 3.299 de 3.299 en un recorrido y 3.299 de
  3.303 en el siguiente—, o sea deriva entre el servicio que cuenta y el que
  pagina. Siete llaves en `partial` casi toda pasada es un mensaje de Telegram por
  pasada: la alarma que suena siempre. Misma decisión que la familia Falabella y
  misma compensación: queda `catalogo_mas_grande_que_la_ventana` y el canario
  estadístico.


- **El canario exacto de `vtex_family` suma FILAS, así que un duplicado puede
  alcanzar el total declarado y dar `ok` sin haber enumerado el catálogo.**
  Reportado el 2026-11-05. Es la misma decisión que `cencosud_family` documenta
  —ahí contar filas es lo que hace que lo enumerado iguale lo declarado— pero en
  VTEX el efecto es el contrario: **tapa** una enumeración incompleta en vez de
  reflejarla. Los adaptadores nuevos de esa revisión cuentan identificadores
  **únicos** antes de filtrar por vendedor o por precio, que es lo correcto.
  Si se corrige `vtex_family`, esperar que aparezcan `partial` que antes no
  estaban: eso sería la guarda empezando a funcionar, no una regresión.

---

## D. Precio, stock e identidad del producto

Qué número se guarda como `price_effective`, y qué cosa es un listing.

- **Paris solo trae EAN para los primeros ~60 productos** del ranking de cada
  categoría; el corte es por posición absoluta, no por página. El fixture es la
  página 1 y **engaña**. La cobertura se acumula sola entre pasadas porque el
  upsert usa `COALESCE`.

- **Falabella, Sodimac, Easy y PC Factory NO exponen GTIN ni modelo en el
  listado** (auditado contra payload real). Habría que abrir fichas (F3).

- **La identidad ya corre, pero el copy cross-store todavía no existe.**
  `catalog/identity.assign_products()` estuvo escrita y **sin llamador** hasta el
  2026-09-28 (`products` en 0 con 3.216 `gtin_raw` guardados); ahora la invoca
  `pricing/pipeline.py`, última y aislada en su propio `try`, porque no alimenta
  al detector y un fallo suyo no puede costar la corrida de la señal. Lo que
  **sigue faltando** es el consumidor: `cross_store_prices()` no lo llama nadie y
  `publisher/formatter.py` solo produce "El más barato en 60 días", que sale de
  la historia propia del listing. O sea que poblar `products` es condición
  necesaria y no suficiente: **ninguna oferta dice todavía "más barato que en
  Paris"**.

  ⚠️ **Y no hay que escribir ese consumidor: está medido que daría cero mensajes.**
  El 2026-10-12, con `products` ya en 6.871 (de 3.357): solo **12 tienen 2+
  tiendas** (8 paris+spdigital, 4 ferretek+urban) y —lo que decide— de **10.484
  candidatos aceptados, CERO** tienen el mismo producto en otra tienda. Nike sumó
  2.554 products con EAN al 100% y no movió el número, porque nadie más vende Nike
  con GTIN en este catálogo.
  O sea el cuello de botella **no es el consumidor, es la cobertura de GTIN**: las
  tiendas que lo exponen (Paris parcial, SP Digital, Ferretek, Urban, Nike) casi no
  se solapan entre sí, y las grandes (Falabella, Sodimac, Tottus, Easy, PC Factory)
  no lo exponen en el listado. Para desbloquearlo hay que abrir fichas de esas
  grandes (~22.000 por pasada) o aflojar la identidad a (marca, modelo), que es
  justo lo que la regla 6 mantiene afuera. Hasta entonces, escribir el copy es
  trabajo con resultado medido en cero.

- **Una tienda repite el mismo GTIN en dos listings propios.** Paris publica el
  mismo SKU con `store_sku` numérico y alfanumérico (13 GTIN así; 13 en Ferretek,
  1 en SP Digital). Comparten `product_id`, que es correcto, pero por eso
  `cross_store_prices()` filtra `o.store_id <> l.store_id`: sin eso el copy diría
  "más barato que en Paris" sobre una oferta **de Paris**.

- **En VTEX un producto tiene N items y los items son los talles.** Un zapato son
  ~10 items al mismo precio: emitir uno por talle multiplicaría los listings por 10
  con series idénticas. Se emite **uno por producto**, y el talle que da el precio
  es el **disponible más barato** —tomar el de un talle agotado publica un precio
  que nadie puede pagar—. `in_stock` mira todos los talles: el producto es
  comprable si alguno lo está.

- **Unimarc cotiza por canal de venta, y el canal del anónimo es un número que
  hay que fijar.** Es el segundo caso Construmart. Su `salesChannel` sale de la
  dirección que el cliente eligió (el front lo escribe en la cookie `co_sc`) y un
  visitante anónimo recibe el **39**. Medido el 2026-11-06 pidiendo la MISMA URL y
  cambiando solo la cookie: `co_sc=39` da idéntico a no mandar cookie (0 de 33
  precios distintos, o sea el default confirmado), `co_sc=1` cambia 1 precio,
  `co_sc=2` cambia 2, y **`co_sc=40` cambia el SURTIDO** (35 entradas en vez de
  33). Por eso el adaptador manda el 39 explícito en toda request en vez de
  confiar en el default del servidor: **cambiar ese número invalida el histórico
  entero de la tienda**. Lo que no se pudo resolver es qué sucursal física es el
  39 — el endpoint que traduce coordenadas a canal exige sesión —, así que lo
  afirmable es "la serie es la del canal 39", no "cobertura nacional".

- **Una etiqueta promocional NO es un campo de condiciones**, y tratarla como tal
  publica letra chica inventada. `promotionalTag.text` de Unimarc es el espacio de
  marketing del tile: de las cuatro etiquetas que aparecen en las 8.213 entradas
  medidas el 2026-11-06, solo dos condicionan un precio — `Club Unimarc` (2.615) y
  `Exclusivo .cl` (220) — mientras `Diamante` (5) es un sello de vino sobre un
  precio **igual** al de lista y `Pronto disponible` (15) es un estado de **stock**
  (son los 15 agotados, 14 de ellos con precio 0). Publicar "Requiere Diamante"
  sobre un vino que cuesta lo de siempre es el error simétrico de callar el Club.
  El filtro que los separa no es una lista de nombres sino una regla de dominio:
  **la condición se emite solo si acompaña un precio condicionado** (precio menor
  al de lista, o una promo de multicompra), y eso clasifica bien las 8.213 — de
  las Club y las Exclusivo, cero tienen precio igual al de lista sin promo.

- **Construmart cotiza por sucursal.** Cada sucursal es un `customer_group_id`;
  para un anónimo el HTML del listado no trae un solo `$` y todas las filas salen
  "Sin Stock" (su `products-render-info` contesta sin token pero devuelve
  `final_price: 0`). El adaptador manda la misma cookie que escribe su front,
  `persistent_customer_group_id=35` (DEPARTAMENTAL, Santiago). **Su serie es la de
  esa sucursal**: cambiar `ConstrumartAdapter.CUSTOMER_GROUP_ID` invalida el
  histórico entero de la tienda, porque el p50 de un SKU quedaría mezclando dos
  sucursales.

- **Un `span.price-label` no es una señal de stock salvo que hable de stock.**
  Kupfer pone ahí "Disponible para compra online", pero Sparta pone "Precio
  habitual" como rótulo del precio tachado: leerlo como disponibilidad marcaba
  agotados justo a los 14 de 36 productos CON descuento, o sea a los únicos
  publicables. `_STOCK_WORDS` es el filtro.

- **En Construmart, `items_seen` es bastante mayor que `items_ok`, y está bien.**
  Las filas "Sin Stock" de la sucursal vienen sin precio ni SKU: se enumeran
  (cuentan para el total declarado, que el canario compara) y no se emiten. De 302
  filas conectadas, ~217 traían precio.

- **`in_stock` sigue ciego en la INGESTA de Paris, Falabella, Sodimac y Tottus**
  —lo asumen `True`, así que la guarda del detector no protege nada ahí— pero desde
  el 2026-10-02 **el candidato se verifica en su ficha antes de publicar**
  (`publisher/stock.py`, migración 30). En Tottus el campo `availability` del
  LISTADO es una trampa: habla de modos de envío (`expressShipping`,
  `pickUpFromStoreShipping`), no de stock.
  Cuánto arreglaba, medido antes de construirlo: de los 40 candidatos aceptados más
  recientes de Falabella y Sodimac, **39 disponibles y 1 agotado (2,5%)**. Es un
  pulido de ~1 oferta cada cinco días, no un salto de precisión — no esperes ver el
  efecto en el backtest.
  **Paris queda afuera del verificador y no por falta de intentos** — buscado a
  fondo el 2026-10-12, para que nadie repita el camino: su ficha trae JSON-LD de
  Product **sin** `offers.availability`, no tiene `__NEXT_DATA__` ni
  `__APOLLO_STATE__`, y en 2 MB de HTML no aparece ni una vez `stock`, `agotado` ni
  `no disponible`. Su API de catálogo es **commercetools** y tampoco lo trae: las
  claves de producto, `masterVariant` y las 19 variantes son `assets, attributes,
  collections, ean, id, images, isMatchingVariant, key, prices, sellersSKU, sku` —
  cero inventario (`published` es flag de publicación, no de stock, como ya dice el
  adaptador). Filtrar esa API por `partNumber` o `sku` devuelve HTTP 500. Y el HTML
  de la ficha no menciona ningún host de API ni ruta de inventario: el front pide
  el stock desde sus bundles JS minificados. Perseguir eso es frágil y
  desproporcionado para una guarda que corrige el 2,5%.

- **`isOutOfStock` cambia de lugar entre fichas de la familia Falabella, y el
  agujero cae justo donde importa.** Está en `pageProps.isOutOfStock` en algunas
  fichas y en `pageProps.productData.isOutOfStock` en otras. Mirando solo la
  primera, 2 de 14 fichas reales quedaban sin señal **y las dos estaban agotadas**:
  las fichas que anidan el dato son justamente las que no traen `availability` en su
  JSON-LD, así que el fallback "no sé, publico" se activaba en el único caso que la
  guarda existe para atajar. Con las dos ubicaciones la cobertura es 100% sobre 18
  fichas frescas de las tres tiendas. Moraleja general: **un lector de ficha hay que
  probarlo contra fichas agotadas, no contra las que están a la venta** — el camino
  feliz no ejercita la guarda.

- **En la publicación, la duda no bloquea.** `publisher/stock.py` devuelve `None`
  ante una tienda sin lector, una ficha que no responde o un formato cambiado, y
  `None` publica: callar el canal es peor que una oferta agotada. Solo un `False`
  explícito frena. El resultado se persiste (`deal_candidates.stock_ok`) porque un
  candidato vive 13 h y el daemon despierta cada 300 s: sin eso serían ~150 fetches
  de la misma ficha contra un presupuesto diario de 10-30.

- **El orden por defecto de un listado puede ser inestable, y eso mata la serie
  en silencio.** Tottus ordena por `_score,desc` ("Recomendados"), un ranking de
  relevancia con boost de publicidad que cambia entre requests: paginarlo devuelve
  repetidos en el medio del catálogo y deja otros SKUs sin ver nunca. Medido sobre
  `Mascotas` (427 declarados): sin `sortBy` 435 filas → 389 únicos (0,911) y dos
  recorridos del mismo día dieron 326 y 389; con
  `sortBy=derived.currentPrice,asc`, 427 filas → 422 únicos (**0,988**). Lo que
  importa no es la cobertura por la cobertura: **un SKU que aparece de forma
  intermitente no acumula observaciones, nunca llega a `MIN_DAYS` y por lo tanto
  nunca produce una baseline**. Ante una cobertura que no cierra, mirar si la
  tienda ofrece un orden determinista antes de dar el faltante por perdido.

- **Nike no declara `price_normal`, así que ahí θ no se puede fijar midiendo.**
  `con_dto = 0%` en las cuatro llaves medidas: su API nunca manda un "antes"
  tachado. El método de la migración 24 —"si un 30% es precio de lista de
  cualquier martes, θ va más arriba"— no se puede aplicar, y el θ de
  `ropa-accesorios` es herencia de sus vecinos, no una medición. Lateral bueno
  para el producto: en Nike no hay número de la tienda que inflar, el descuento
  sale entero de nuestra baseline.

- **El `pum` (precio por unidad de medida) cuelga de UNA entrada de `prices`, no
  del producto.** Cada entrada trae el suyo, así que `resolve_prices` devuelve el
  de la entrada que ganó el precio efectivo: el del `normalPrice` tachado es el
  precio por kilo de un precio que ya no existe y el del `cmrPrice` es el de un
  precio que exige tarjeta de la casa. Se persiste desde la migración 34
  (`price_points.pum_price` + `pum_label`, las dos juntas o ninguna) y es **copy,
  no señal**: `discount_real` sigue saliendo solo de `1 − price_today / p50_60d`.
  El "antes real" por unidad del mensaje se **deriva** del p50
  (`p50 × pum_hoy / price_hoy`) y no tiene baseline propia — una segunda serie con
  su propio p50 sería la implementación divergente que la regla 2 prohíbe. Y la
  etiqueta va verbatim: `10GR` y `100UN` no son errores, son la base que elige la
  tienda, y dos `pum` de bases distintas no se comparan sin normalizar.

- **Jumbo y Santa Isabel son las primeras tiendas de supermercado con stock real
  en el listado**, y lo que lo prueba no es el campo sino **dónde caen los
  agotados**: el orden por defecto los manda al final (`jumbo/despensa` páginas
  1-41 al 100% `InStock`, páginas 81-83 al 100% `OutOfStock`). Entre 3,2% y 9,6%
  del catálogo de Jumbo viene agotado. ⚠️ Medido **solo sobre la página 1** da
  0,8%, que habría hecho concluir que el campo es una constante inútil — el engaño
  de la página 1, otra vez. **La ficha no sirve para cruzar el dato**: ocho fichas
  abiertas a mano, tres de ellas `OutOfStock` en el listado, devolvieron las ocho
  `schema.org/InStock`. No construir un lector de `publisher/stock.py` sobre ella.
  Consecuencia que se cruza con la guarda de arriba: ese 3-10% permanentemente
  agotado **no madura nunca**, y sin el descuento de `s/stock` hundiría la
  estabilidad medida de las dos tiendas.


- **En `vtex_family` la identidad del listing es el TALLE, no el producto**, y eso
  puede congelar series sin que nada avise. `_elegir_item` elige el talle
  disponible más barato y `scrapers/stores/vtex_family.py:159` hace
  `sku = item.get("itemId")`: si el talle más barato cambia entre pasadas —se
  agota, o bajan otro— **cambia el `store_sku`**, nace un listing nuevo y la serie
  del anterior deja de crecer. El docstring dice "se emite uno por producto" y es
  cierto para la *emisión*; no para la *identidad*.
  Verificado en el código el 2026-11-05 a partir de la revisión de ese día. No
  está medido cuánto pasa en producción — eso es lo primero que hay que medir
  antes de tocarlo, porque el arreglo (usar `productId` como identidad) **cambia
  la identidad de todos los listings VTEX ya ingeridos** y eso no se deshace.
  Afecta a Nike y a cualquier tienda que entre por esta familia.

- 🔴 **`MAX_PLAUSIBLE_CLP` no atrapa los centinelas de todos los rubros: hay
  verticales que los usan cien veces más chicos.** El techo de 100.000.000
  existe por los $99.999.999.999 de Falabella. Medido el 2026-11-09 en la
  vertical de mascotas y veterinarias, sobre el catálogo completo:

      vetera.cl    $9.999.999   VETPLUS SAMYLIN MEDIUM BREED TABS, SMALL BREED
      bpets.cl     $1.111.111   Synoquin ×4, Samylin ×3, PROMAX ×3, Coatex, Cystaid

  Los dos **pasan el techo global limpios** y envenenarían la baseline de ese
  SKU para siempre, que es exactamente lo que la regla 4 existe para evitar.
  Dos señales de que no es una curiosidad de una tienda:
  son **repdigits** (`9999999`, `1111111`) —el placeholder típico de "sin precio
  de lista"— y son **los mismos productos en dos tiendas sin relación**, ambos de
  VetPlus. O sea es cómo el rubro marca "pedilo por receta / consultá precio".
  ⇒ Antes de conectar una tienda, **mirar el máximo observado sobre el catálogo
  completo** (pregunta 10) y no confiar en que el techo global alcanza. Si la
  tienda los usa, hace falta un techo por tienda o un filtro de repdigits.
  `petvet.cl` y `dandipet.cl` entraron en la migración 59 justamente porque sus
  máximos son $140.680 y $89.990.

- **Una petshop cross-lista por tres ejes a la vez, y es peor que Sparta.**
  Especie × tipo de producto × etapa de vida, todo sobre el mismo catálogo.
  Medido el 2026-11-09 sobre ids reales: `dandipet.cl` declara **1.871**
  productos en 60 categorías sobre **446** reales (**4,2×**), `lionpetshop.cl`
  1.031 sobre 305 (3,4×), y en `petvet.cl` la colección `alimentos-perros`
  **declara 2.615, más que el catálogo completo de 2.390**. Las contenciones son
  totales: `Farmacia Perro` ⊂ `Farmacia`, `Etapa de vida` ⊂ `Perros`.
  La salida que funcionó no fue elegir hojas disjuntas sino **usar la llave que
  ES el catálogo entero** (`todos los productos` en Woo, `all` en Shopify): una
  llave sola es trivialmente disjunta consigo misma. ⚠️ Eso vale **solo cuando
  toda la tienda rutea a una misma categoría interna** —si no, se pierde el θ por
  categoría, que es lo que hacía distinto al caso Sparta—. Y ojo con las llaves
  que parecen catálogo y son **vitrina**: `BLACK FRIDAY` (139) y `SALE` (104) en
  dandipet; Prat perdió 240 series cuando el comerciante reeditó una.

---

## E. Las guardas: canario, agujero y volumen

Tres alturas distintas, y los modos de falla que no veía ninguna.

- **Los `partial` de Andesgear por completitud son deriva de catálogo, no un bug
  del adaptador — y no hay que "arreglarlos".** Verificado el 2026-10-01 recorriendo
  `hombre/top` página por página: la tienda sirve **24 productos por página**,
  declara **22 páginas** (22×24 = 528 ≥ 518 declarados), y el recorrido dio 24 filas
  exactas por página, **cero duplicados y cero deriva**. El adaptador está bien. Los
  faltantes de 1 a 9 ítems aparecen cuando el catálogo se mueve mientras paginamos
  —el total se lee en la página 1 y no se vuelve a mirar, a propósito— y la ráfaga
  del 30-sep al 1-oct (10, 15 y 15 `partial` de 25) coincidió exactamente con la
  ventana en que los totales declarados crecían (`hombre/top` 502→518, `mujer/top`
  241→252). **Se resolvió sola**: la pasada del 1-oct 15:16 volvió a 2.
  ⚠️ No le pongas una tolerancia al chequeo exacto: la distribución medida sobre 50
  corridas es un **continuo de 0,771 a 0,998** (p50 0,976) sin hueco, así que
  cualquier umbral es inventado, y taparía el único caso informativo —
  `mujer/calzado` 162 de 210, que son **dos páginas enteras** perdidas—.

- **El canario se calla solo ante un cambio de nivel, en ~4 corridas.** Con
  `CANARY_WINDOW=7`, cuatro corridas al nivel nuevo vuelven la mediana el nivel
  nuevo y el verdict pasa a `ok`. Es deliberado —así sigue a un catálogo que
  cambia de verdad— pero significa que **el `partial` dura ~2 días y después no
  queda alarma**: si una tienda cae de nivel, el diagnóstico se hace en esa
  ventana o no se hace. Un `ok` posterior no dice que se haya resuelto.

- **Una caída de red saliente silencia su propia alerta.** El aviso de
  `alerts.py` viaja por `api.telegram.org`: cuando el host pierde la salida,
  fallan todas las tiendas Y el mensaje que avisaría de eso. Pasó el 19-ago y
  otra vez del 18 al 20-sep de 2026 (48 h, 562 corridas `failed`, cero avisos,
  descubierto cinco días después). Por eso el agujero se detecta leyendo el
  Postgres **local** (`db.dias_sin_observaciones`) y se reporta en la primera
  pasada que vuelve a alcanzar Telegram, aunque esa pasada esté verde. Para
  mirarlo a mano: `python -m scripts.salud_serie`.

- **Las tres guardas son tres alturas distintas, y hubo un modo de falla que no
  veía ninguna.** El canario (`runner.canary_verdict`) mira un target contra su
  propia historia; el agujero (`db.dias_sin_observaciones`) mira días
  completamente vacíos; la guarda de volumen (`runner.pasadas_flacas`) mira la
  pasada entera contra la mediana de las últimas 7. La tercera se escribió el
  2026-09-29, después de que una pasada perdiera 62 de 129 objetivos y escribiera
  1.481 observaciones contra ~16.500 **sin una sola alerta**: el día no quedó
  vacío, los objetivos que nunca corrieron no dejaron fila que comparar, y el
  proceso murió dentro de `run_once` —antes de `run_pricing` y de `send_alert`—
  así que sus propios `outcomes` nunca llegaron al mensaje. Es el modo de falla
  "la pasada corrió a medias" y ya había pasado tres veces (19-ago, 18-20-sep,
  29-sep). Al escribirla se subió `GAP_LOOKBACK_DAYS` de 3 a 7 por la misma
  razón: con 3 días, una caída de viernes a la que se llega el lunes caía afuera
  de la ventana y no se reportaba nunca.

- **Una corrida manual no es una pasada, y ensuciaba la guarda de volumen.** Un
  `--once --store X` escribe filas separadas de la pasada anterior por más de
  `PASS_WINDOW`, así que `pasadas_flacas` las leía como una pasada entera que
  escribió muy poco: el 2026-10-01, 13 corridas de diagnóstico (9.476 obs, ratio
  0,57) se reportaron al lado del incidente real del 29-sep. Lo arregla
  `scrape_runs.is_partial_run` (migración 29), que el runner deriva de
  `bool(only_store or only_category)` y `volumen_por_pasada` excluye **en el
  `WHERE`, antes de agrupar** —filtrarlas después del `LAG` partiría en dos una
  pasada sana—. Es una columna y no un umbral a propósito: "13 de 152 no es una
  pasada" apunta al mismo lugar que la guarda vigila (el incidente que la justificó
  corrió 67 de 129 objetivos), así que cualquier vara así está a un cambio de
  catálogo de tapar el caso real.

- **La guarda de volumen suma `items_ok`, no `items_seen`.** Lo que vigila es
  cuánta serie ENTRÓ: un target que enumera 900 productos y no persiste ninguno
  es exactamente el agujero que hay que ver, y en `items_seen` no se nota. Dos
  cosas medidas que la hacen defendible: sobre las 113 pasadas del 4-ago al
  29-sep, la pasada sana más flaca quedó en 0,89 de su mediana móvil y los ocho
  incidentes reales entre 0,00 y 0,09 —entre 0,89 y 0,09 no hay nada, así que el
  umbral no es delicado—, y apagar la tienda más grande (`is_active = false` en
  Falabella, 25,3% del volumen) deja el ratio en 0,75, **sin disparar**. Hace
  falta apagar dos tiendas grandes a la vez para que avise, y eso merece un
  aviso. Lo que sí hereda del canario es el autoapagado: con la ventana entera en
  cero ya no hay vara, así que una racha larga deja de avisar a la quinta pasada
  —ahí la que cubre es la de agujero, que un día vacío no se autoanestesia—.

- **El loop del scraper no corre una pasada al arrancar.** `espera_hasta_proxima`
  la ancla al arranque de la última pasada registrada, así un despliegue o un
  reinicio del daemon de Docker no meten una pasada extra. Si necesitás una
  pasada ya, es `--once` (o `--dry-run`), que la saltean a propósito. Ojo al
  tocar `db.ultima_pasada`: `scrape_runs` tiene una fila por (tienda, llave) y
  arrancan escalonadas ~13 min, así que el ancla es el `MIN(started_at)` del
  grupo. Un `MAX` devuelve el arranque de la última tienda y le suma esos
  minutos a cada ciclo — que es justo la deriva que el ancla elimina.


- **Las tres guardas de arriba miran la INGESTA, y por eso ninguna vio el canal
  mudo del 6-nov.** Ese día la ingesta estaba sana: lo que se había reagendado
  era el ciclo de 12 h del scraper, con el pipeline a bordo, y el canal publicó
  recién 17:18 UTC contra las 11:00 de siempre. La cuarta guarda
  (`publisher/guarda_canal.py`, 2026-11-09) mira **el primer post del día, no el
  total** — y la distinción no es estética: ese día terminó con **23 posts**, un
  total perfectamente sano, así que un chequeo de total diario no lo habría visto
  nunca. "No arrancó" y "publicó poco" son dos fallas distintas con dos
  mitigaciones distintas.
  ⚠️ **Y el umbral de esa guarda es una hora UTC, lo que la hace frágil de una
  forma no obvia: un deadline en hora UTC absoluta solo vale para la ventana que
  lo produjo.** Medido sobre los 49 días de historia de `deal_posts`: con el
  deadline en 12:00 UTC la guarda dispara **26 veces, 23 de ellas falsas**,
  porque `ranker.WINDOW_START_HOUR` era 9 hasta el 2026-10-21 y la ventana abría
  justo a las 12:00 UTC. Con 13:00 dispara 3 veces y las 3 son incidentes
  diagnosticados (29-sep la pasada flaca, 14-oct el apagón de cinco días, 6-nov
  el canal mudo). El backtest anterior medía 12 días, todos del lado nuevo de ese
  cambio, y por eso daba cero falsos positivos para las 12:00 — el número estaba
  bien calculado sobre un recorte que no representaba al sistema. Si alguien
  mueve `WINDOW_START_HOUR`, o cuando Santiago pase a UTC-4 el **2027-04-04**,
  hay que volver a medirlo: el backtest vive en `tests/test_guarda_canal.py` y
  corre en CI.

### El criterio de aceptación de una tienda

Las cuatro viñetas que vivían en la §«Agregar una tienda» de `CLAUDE.md`. Las
tres primeras son **tres causas distintas de falso positivo del mismo
indicador** y es facilísimo confundirlas entre sí. Todas están también en el
docstring de `scripts/aceptacion_tienda.py`, que es donde el código las aplica.

⚠️ Falta una cuarta, medida el 2026-11-05 y **todavía no implementada**: el día
en que `dias_con_serie` iguala exactamente a `MIN_DAYS`, madurar exige estar
presente en **todos** los días observados sin faltar a ninguno, así que el
porcentaje de ese primer día medible está sesgado a la baja por construcción.
Nike dio 30% con **el 21% de su cohorte a uno o dos días** de madurar: con un día
de holgura habría dado 49%, arriba del umbral. La guarda actual solo bloquea
mientras `dias_con_serie < MIN_DAYS`, así que no cubre el día del empate. Hasta
que se arregle: **no apagar una tienda con el número de su primer día medible**;
re-medir cuando tenga unos días de holgura.

- **Anotar la fecha de conexión.** Una tienda nueva no publica nada durante 30
  días (`MIN_POINTS`/`MIN_DAYS` son un rechazo, no un default), así que se
  evalúa 30 días después de esa fecha, nunca antes.

- **Los días que habilitan a madurar son los OBSERVADOS, no los calendario.**
  `scripts.aceptacion_tienda` comparaba contra la antigüedad de la conexión, y el
  2026-11-04 eso dio **APAGAR para Tottus y Nike con 0% de maduros** — teniendo
  2.755 y 80 aceptados y 44 y 11 publicaciones. Era aritmética: conectadas el
  1-oct, 34 días calendario menos los 5 del agujero del 14-18 de octubre son 29
  observados, así que **ningún** listing suyo podía llegar a los 30 de `MIN_DAYS`;
  el 0% era por construcción. Hacerle caso habría apagado dos tiendas grandes a
  la vez — justo lo que la guarda de volumen vigila. Ahora el veredicto mira
  `dias_con_serie` (días distintos con `items_ok > 0` en `scrape_runs`) y devuelve
  `EN ESPERA` mientras ese número no alcance `MIN_DAYS`. **Un agujero de
  infraestructura corre la fecha de evaluación de toda tienda que lo atravesó.**

- **Un listing que nunca tuvo stock tampoco pudo madurar, y sale del
  denominador.** `compute_baseline` filtra `if in_stock`, así que un listing sin
  una sola observación con stock no tiene baseline ni `n_days` por diseño: su
  reloj de `MIN_DAYS` arranca el día que aparece stock. Es la **segunda** causa de
  falso positivo del mismo indicador, distinta de la de arriba y fácil de
  confundir con ella. El 2026-11-04 Kruuse daba **APAGAR con 14%**: de los 628
  listings de su cohorte, **518 nunca tuvieron stock** —es un importador de
  maquinaria y vende a pedido, 3.467 de 3.772 en `backorder`— y sobre los 110 que
  pudieron madurar son 89, o sea **81%: MANTENER**. Sobre las 15 tiendas la
  corrección mueve tres y no empeora ninguna: kruuse 14%→81%, prat 82%→96% (ya era
  MANTENER) y nike, cuyos 163 sin stock no cambian su 0% porque ahí la causa es el
  agujero de octubre. Las columnas `s/stock` y `%bruto` del reporte dejan a la
  vista cuántos se descontaron y qué decía el número viejo.

- **El criterio de aceptación es una consulta, no una impresión**:
  `python -m scripts.aceptacion_tienda --store <slug>`. Mide, **sobre la cohorte
  de listings que tuvieron la oportunidad de madurar**, qué fracción llega a
  `MIN_DAYS`; por debajo del 40% la tienda rota demasiado catálogo y se apaga con
  `stores.is_active = false`. Esa espera de 30 días **es** el test de
  estabilidad: no hace falta estudiarla antes de conectarla. Medido
  transversalmente contra los listings vivos el número **miente**: mete a los
  SKUs recién llegados en el denominador y hace ver igual a la tienda que crece
  su catálogo y a la que lo rota (Easy: 34% transversal, 96% por cohorte).

- **La alerta de una guarda puede ser rechazada por larga, y entonces la guarda
  falla JUSTO en el caso grave.** Es el cuarto fallo de esta familia después del
  agujero, la pasada flaca y el canario por target, y el más irónico: la guarda
  corrió, detectó y armó el aviso. Medido el 2026-11-07, cuando una pasada perdió
  202 de 727 objetivos por inestabilidad de la red saliente:

      telegram_http_error method=sendMessage status=400
      body={'description': 'Bad Request: message is too long'}
      ERROR alerts no se pudo enviar la alerta; queda solo en el log

  `alerts.py` tenía `MAX_LINES = 25` con un comentario que citaba el límite de
  Telegram — pero **acota líneas y el límite es de caracteres**. Con las URLs
  percent-encodeadas de los `FetchError`, la mediana de línea era 163 y el máximo
  435: 28 líneas dieron **5.766 caracteres** contra los 4.096 permitidos. La
  relación es perversa — pocos fallos dan mensaje corto que sí llega, muchos
  fallos dan mensaje largo que no.
  ⚠️ **Y había un test que decía cubrirlo**:
  `test_mensaje_acotado_para_no_exceder_el_limite_de_telegram` afirmaba
  `len(cuerpo) == MAX_LINES + 1` —cuenta líneas— con un error de fixture de 11
  caracteres (`"canario: X"`). Con ese error las dos cosas coinciden y el test
  pasa sin ejercitar nada. **Un test cuyo nombre promete un límite y cuya
  aserción mide otra unidad es un falso verde con nombre tranquilizador**, que es
  peor que no tenerlo. Al arreglarlo, el fixture pasó a llevar un `FetchError`
  real de 435 caracteres.
  El arreglo son dos capas, porque una sola no alcanzaba: recortar cada error a
  `MAX_ERROR_CHARS` (5.766 → 4.512) y un tope duro de caracteres en el camino de
  salida, `recortar_para_telegram` dentro de `send_alert` (4.512 → 4.077),
  preservando siempre la primera línea, que es la que trae los conteos. El tope
  va en el envío y no en cada sección a propósito: es el único punto por el que
  pasan todos los avisos, así que se cumple sin importar qué sección lo armó ni
  cuántas se agreguen después.

---

## F. Infraestructura, Docker y verificación

Los fallos silenciosos: donde el mensaje de éxito y el de «no hizo nada» son el mismo.

- **Conexión a la DB desde el host**: el `.env` trae el DSN de la red Docker
  (`@postgres:5432`); desde el host hay que reescribirlo a `@localhost:5436`.
  `psql` falla por autenticación; usá asyncpg.

- **`docker build` falla sin `.dockerignore`**: `data/postgres` es el bind mount
  de Postgres y es de root (`can't stat`). Ya está resuelto — no lo borres.

- **Después de tocar el código hay que reconstruir el contenedor.** El
  Dockerfile copia las fuentes, no las monta: un cambio en el host no llega al
  scraper que ya está corriendo.

- **Eso vale también para `db-migrate`, y ahí el fallo es SILENCIOSO.** Una
  migración nueva no está en la imagen vieja, así que
  `docker compose run --rm db-migrate` contesta `listo — 0 migración(es)
  aplicada(s)` — que es **exactamente** lo que contesta una corrida idempotente
  sana, o sea el mensaje de éxito y el de "tu migración no existe acá" son el
  mismo. Pasó el 2026-10-26 con la 34. Es `docker compose build db-migrate`
  primero, o `--build` en el `run`; y verificar la columna en la base, no el
  mensaje.

- **`--dry-run` NO ejercita el INSERT, y ahí se esconde la clase de bug más caro
  de un adaptador nuevo.** `persist_batch` sale antes del INSERT cuando
  `dry_run=True`, así que una corrida de validación recorre las llaves, parsea y
  reporta "186 observaciones nuevas" **sin tocar la base**. Pasó el 2026-11-04 con
  Cencosud: el dry-run salió perfecto y la primera pasada real dejó las cinco
  llaves de Jumbo en `failed` con
  `StringDataRightTruncationError: value too long for type character varying(64)`,
  porque su `store_sku` es el slug de la ficha y llega a **130 caracteres** contra
  los 64 de la columna (migración 39). Es el mismo patrón que la trampa de
  `db-migrate` sobre una imagen vieja —el mensaje de éxito y el de "no hizo nada"
  son el mismo— y la contramedida es la misma: **verificar el efecto, no el
  mensaje**. Para un adaptador nuevo, eso es una corrida que escriba de verdad
  contra una base descartable, o mirar `scrape_runs.status` después de la primera
  pasada real.
  ⚠️ Y el daño es desproporcionado al error: con `BATCH_SIZE = 100`, el primer
  flush que falla se lleva la **categoría entera** a `failed` y se pierde todo lo
  ya scrapeado de esa llave. Cinco llaves × ~3.300 productos quedaron sin una
  observación por dos caracteres de más.
  Cerrado el mismo día midiendo el catálogo **completo** de las dos tiendas: el
  `store_sku` más largo de las diez llaves de supermercado es **108** (10.714
  SKUs) y el de las dos de belleza **130** (4.816), contra el tope de 255; la
  marca más larga es 28 contra los 80 de `brand_raw`. Y se ejercitó el INSERT de
  verdad contra una base descartable —130 y 255 entran, 256 falla—, que es la
  única forma de no repetir el error de confiar en el dry-run: un caso de control
  que **tiene** que fallar es lo que distingue una verificación de un falso verde.

- **`restart: unless-stopped` NO protege de un apagado manual, y eso ya costó
  dos agujeros.** Si los contenedores se detienen explícitamente (`docker compose
  stop/down`), Docker recuerda ese estado y **no los levanta** cuando el host
  reinicia. Pasó dos veces en octubre de 2026: el 12-oct (2 h, sin pérdida de
  pasadas) y del 13 al 19-oct, que dejó **cinco días sin una sola observación** para
  62.286 listings — el agujero más largo de la serie. La pista que lo delata es que
  signalsTrading, en el mismo host, vuelve entero: su política sí lo revive porque
  nunca fue detenido a mano. Verificar con `docker ps -a | grep oferta`: un
  `Exited (0)` de hace días con el host arriba es esto, no un crash.
  El daño no se recupera —la serie no tiene relleno hacia atrás— y corre las fechas
  de madurez: las siete categorías conectadas en octubre pasaron de madurar el
  31-oct a hacerlo entre el 30-oct y el 6-nov.

- **Docker puede reportar `Up` un contenedor VACÍO, y eso no lo ve ninguna guarda.**
  El 2026-10-21 el host reinició y dejó `ofertascl-scraper` y `ofertascl-publisher`
  en `Up 13 minutes` **sin un solo proceso adentro**: `docker ps` verde, cero líneas
  de log, `docker logs` y `docker exec` devolviendo vacío. El shim de containerd
  murió con el host y el daemon quedó sin forma de hablarle al contenedor; por eso
  `docker stop` y `docker rm -f` **cuelgan** sobre ellos y `compose up` falla con
  `Conflict. The container name is already in use`. Es peor que un `Exited`: un
  contenedor detenido se ve, y este miente.
  **Cómo verificarlo de verdad**: `ps -eo etime,cmd | grep -E 'scrapers\.|publisher\.'`
  desde el host. Si no aparece `python -m scrapers.runner`, el contenedor está vacío
  por más que `docker ps` diga `Up`.
  **Cómo se recuperó, en dos tiempos.** Para volver al aire sin tocar nada global:
  `compose up` deja contenedores nuevos en `Created` con nombre prefijado y se
  arrancan por ID con `docker start <id>`. Eso devuelve el servicio, pero **no
  alcanza**: el nombre canónico sigue tomado, así que ni `compose up` ni un script de
  deploy pueden recrear ese servicio nunca más — el `deploy-production.sh` de
  signalsTrading construyó sus 19 imágenes y murió en ese punto exacto.
  Lo único que lo arregla es `sudo systemctl restart docker`, y antes hay que matar
  los shims colgados (`ps -eo pid,cmd | grep containerd-shim`, cruzando el `-id` con
  el ID del contenedor). ⚠️ El reinicio del daemon relevanta los ~50 contenedores del
  host, signalsTrading incluido: **no se hace sin autorización explícita del dueño**.
  Dos cosas que ahorran dolor cuando se llega a ese punto:
  **`docker rename` funciona en caliente** — una vez muerto el fantasma, el
  reemplazo prefijado toma el nombre canónico sin cortar el servicio, y ahí el deploy
  vuelve a funcionar; y **al reiniciar el daemon pueden quedar dos instancias vivas
  del mismo servicio** (el fantasma revive de verdad junto a su reemplazo), que para
  el publisher sería cuota doble y para el scraper una observación duplicada que hace
  pesar el doble a un listing en su propio p50. Verificar siempre con
  `docker ps --format '{{.Label "com.docker.compose.project"}}/{{.Label "com.docker.compose.service"}}' | sort | uniq -c | awk '$1>1'`.
  En el mismo reinicio, `postgres` y `bot` quedaron en `Exited (137)` —el SIGKILL
  del apagado, no un OOM: `free` mostraba 13 GB libres y el kernel no registró
  ningún `oom-kill`— y `gate` y `paypal-webhook` en loop de reinicio con
  `socket.gaierror: Name or service not known`, que es simplemente que no estaba el
  Postgres al que resolverle el nombre: los dos se recuperaron solos al levantarlo.
  O sea el diagnóstico correcto fue de abajo hacia arriba — **el `gaierror` de un
  servicio no es un problema de red, es que el contenedor de la base no está**.


- **Dos `pytest` contra la misma base descartable se pisan, y el síntoma es una
  tabla que "no existe".** CLAUDE.md §Trabajo multi-agente lo documenta para dos
  agentes con el mismo nombre de base; pasa igual con **un** agente que lanza una
  suite en background y corre un subconjunto en paralelo, porque el setup de
  sesión del conftest hace `DROP SCHEMA public CASCADE` y lo recrea. Medido el
  2026-11-06: una suite que había dado **944 passed / 0 fallos** dio
  **934 passed / 14 errors** con `UndefinedTableError` en `test_paypal_webhook`,
  `test_onboarding_bot_payments` y `test_tottus`, solo por haber corrido
  `pytest tests/test_paypal_webhook.py` mientras la suite estaba a mitad de
  camino. Los 13 de paypal pasan aislados. **Un pytest a la vez por base**, o una
  base por corrida — y ante un `UndefinedTableError` en tests que no tocaste,
  sospechar esto antes de buscar la regresión.

- **`migrate.py` no verifica que la secuencia esté completa: aplica lo que el
  checkout tenga delante.** `discover()` es `sorted(MIGRATIONS_DIR.glob("*.sql"))`
  y se aplica todo lo que no esté en `schema_migrations`. No hay chequeo de
  huecos ni de orden contra la base; la única guarda es el `checksum_mismatch` de
  un archivo que cambió **después** de aplicarse.
  Dos consecuencias simétricas, las dos medidas el 2026-11-05:
  **(1)** un checkout al que le faltan migraciones ya aplicadas contesta
  `0 migración(es) pendiente(s)` y se ve perfectamente sano — es el inverso del
  `checksum_mismatch`, el archivo que *falta* en vez del que *cambió*;
  **(2)** con migraciones repartidas en dos worktrees que no se ven entre sí,
  correr `db-migrate` desde uno aplica las suyas y **saltea las del otro en
  silencio**, dejando un hueco que nada reporta.
  La regla práctica: **aplicar siempre desde un checkout que tenga la secuencia
  completa**, y mirar `schema_migrations` contra `ls migrations/`, no el mensaje.
  Caso vivo del 2026-11-06: la base tenía **47 migraciones, 01-46 y 48 — con la
  47 pendiente**, porque la 47 y la 48 se escribieron en ramas distintas y la 48
  se aplicó primero. Desde `main`, que no tiene ninguno de los dos archivos,
  `migrate.py --status` contesta "sin pendientes" **y es falso**. Un hueco en el
  medio de la secuencia no es hipotético y no lo reporta nada: el único lugar
  donde se ve es `SELECT filename FROM schema_migrations`.

- **Hay filas que no las puede verificar ningún test, y las
  `store_categories` son el caso.** El `_truncate_state` del conftest preserva
  solo `categories`, `stores` y `schema_migrations`, y trunca el resto entre
  tests — así que las llaves que inserta una migración existen al aplicarla y ya
  no están cuando corre el primer test. Una suite en verde **no dice nada** sobre
  si las llaves de una tienda nueva quedaron bien mapeadas. Verificado el
  2026-11-06 con la 47: en la base de test `stores` tenía `unimarc` y
  `store_categories` estaba vacía.
  La forma de verificarlas antes de desplegar es aplicar la secuencia **completa**
  sobre una base descartable propia y mirarla —`CREATE DATABASE` + `migrate.py`
  con `DATABASE_URL` apuntado ahí a mano, nunca `docker compose run db-migrate`,
  que escribe en la real—. Así salieron las 8 llaves de Unimarc (7 a
  `supermercado`, `perfumeria` a `belleza`) y el `publish_enabled=false` de su
  fila.

- **Dos ramas pueden quedar interdependientes A TRAVÉS DE LA BASE, y entonces
  ninguna de las dos se puede desplegar sola.** No es un conflicto de git: los
  archivos no se tocan. Pasó el 2026-11-06 entre `feat/unimarc` y el trabajo de
  PC Express: aplicar la 47 sin el código deja las 8 llaves de Unimarc en
  `failed` cada pasada (`resolve_adapter` no encuentra el módulo), y desplegar el
  código de Unimarc solo rompe `pc-express`, que **ya está en la base** apuntando
  a un `scrapers/stores/pc_express.py` que esa rama no tiene. El síntoma no
  aparece en ningún test: los dos árboles pasan en verde.
  La única salida es integrar primero y desplegar una sola vez — merge, **una**
  build, **una** aplicación—, y el merge se **verifica**, no se asume. Se puede
  verificar sin tocar el árbol del otro agente, incluso con su trabajo sin
  commitear:

  ```bash
  GIT_INDEX_FILE=/tmp/idx git add -A                 # índice temporal, no el suyo
  T=$(GIT_INDEX_FILE=/tmp/idx git write-tree)
  S=$(git commit-tree "$T" -p <base> -m simulacro)   # commit sintético
  git merge-tree --write-tree --name-only "$S" <mi-rama>
  ```

  Devuelve el árbol mergeado y la lista de conflictos sin escribir una sola
  referencia. Y sobre ese árbol se puede correr la suite de verdad
  (`git archive <tree> | tar -x -C <dir>` y `pytest` ahí): el 6-nov dio
  **954 passed** con un único conflicto, dos filas de `TIENDAS.md`.

- **Una migración aplicada está congelada ENTERA, no solo su SQL: el checksum
  cubre los comentarios.** `migrate.checksum` es
  `sha256(path.read_bytes())[:32]`, así que reescribir el header de una
  migración ya aplicada —aunque el SQL no cambie ni una línea— la deja en
  `checksum_mismatch`, y eso **bloquea toda aplicación posterior**, no solo la
  suya. Pasó el 2026-11-09 con la 56: se aplicó a las 15:32:46, después se
  corrigió el header para decir 632 productos en vez de 626, y el chequeo
  pre-deploy la encontró antes de que frenara el despliegue siguiente. El SQL era
  idéntico; el efecto en la base, idéntico; el deploy, bloqueado igual.
  La regla 11 dice "si hay que corregir, se escribe una nueva", pero acá no había
  nada que corregir **en la base** — solo en la documentación. La salida correcta
  fue restaurar el archivo byte a byte y mover los números corregidos al
  documento de investigación, que es donde un número que cambia puede vivir.
  **Corolario para el que escribe la migración**: el header es la última cosa que
  se toca antes de aplicar, no la primera que se mejora después.

- **`docker compose up` APLICA MIGRACIONES como efecto lateral, y por eso el
  orden del despliegue no es el que dice la receta.** `scraper` y `publisher`
  declaran `depends_on: db-migrate: service_completed_successfully`, así que
  cualquier `up -d --force-recreate scraper` corre `db-migrate` primero y aplica
  lo que su imagen tenga. Medido el 2026-11-09 desplegando la migración 54: el
  `up --force-recreate` la aplicó a las 13:43:25 y el `docker compose run --rm
  db-migrate` que vino después contestó **`listo — 0 migración(es) aplicada(s)`**
  — el mismo mensaje que da una imagen vieja sin la migración. Sin mirar
  `schema_migrations.applied_at` las dos lecturas son idénticas.
  Las dos consecuencias:
  **(1)** `0 aplicadas` después de un `up` no significa que falte nada: puede
  significar que ya se aplicó treinta segundos antes;
  **(2)** 🔴 y la peligrosa: **recrear un servicio con una imagen vieja aplica el
  juego de migraciones de esa imagen**, en silencio. El `build` no es un paso
  opcional previo al `run db-migrate`, es un paso previo a **cualquier** `up` de
  scraper o publisher.
  La verificación es siempre la misma y no es el mensaje:
  `SELECT filename, applied_at FROM schema_migrations ORDER BY applied_at DESC`.

- **Antes de recrear el scraper, mirá si hay una pasada EN VUELO — y el momento
  más probable de que la haya es justo cuando desplegás.** El ciclo de 12 h
  arranca a una hora fija derivada de la última pasada, no de cuándo desplegás
  vos, así que la colisión no es improbable: es una lotería de 2 h sobre 12.
  Pasó el 2026-11-09 desplegando las seis migraciones pendientes: el ciclo
  disparó una pasada a las **04:50** y el `up -d --force-recreate` entró a las
  **04:53**. La pasada murió en **79 de ~800 corridas** (72 `ok`, 6 `partial`) y
  dejó **una fila huérfana en `scrape_runs` con `status='running'`**, que no se
  cierra nunca porque el proceso que la iba a cerrar ya no existe.
  Lo que NO se pierde: las 72 corridas escribieron sus observaciones, así que la
  serie no tiene un hueco — tiene una pasada corta. Lo que sí se pierde es
  `run_pricing`, que vive al final del loop: sin pasada completa no hay baselines
  ni detector, y de ahí al canal mudo es el camino de la viñeta de abajo.
  La guarda es una consulta antes de tocar nada:

  ```bash
  # ¿hay corridas de los últimos minutos? Entonces hay pasada en vuelo.
  SELECT count(*), max(started_at) FROM scrape_runs
   WHERE started_at > now() - interval '10 minutes';
  ```

  Si hay, o se esperan los ~2 h de `PASS_WINDOW`, o se acepta cortarla **sabiendo
  que el `--once` posterior no es opcional**. Cortarla es tolerable; cortarla sin
  saberlo es cómo se llega a un día sin publicar.

- **Reiniciar el scraper le cuesta al canal hasta un DÍA de publicación, y el
  costo no es el que advierte la regla.** CLAUDE.md prohíbe reiniciarlo desde un
  worktree por la pasada que se mata a medias; el 2026-11-06 se midió el otro
  costo, que es mayor y silencioso: **el canal se quedó mudo 6 h 18 min de su
  ventana** —primer post a las 17:18 UTC contra las 11:00 de los cinco días
  anteriores— sin un solo error y con el `publisher` en `Up`, su proceso vivo y
  su último log siendo el de arranque.
  ⚠️ **Corrección del 2026-11-07**: la primera versión de esta trampa decía "el
  canal publicó CERO". Era cierto a las 17:00, cuando se midió, y dejó de serlo a
  las 17:18: la pasada cerró con 8 h de ventana por delante y el día terminó con
  **23 posts**, dentro del rango normal de 21-34. El costo real fue el retraso,
  no el día. Pero el peor caso sigue siendo el día entero: si el reinicio cae de
  modo que la pasada termine después del cierre de ventana (23:00 de Santiago),
  no hay nada que recupere ese día.
  La cadena, y cada eslabón es correcto por separado:
  **(1)** se reinicia el scraper a las 03:37 para que la imagen traiga un
  adaptador nuevo (lo manda §Pasos 1.7);
  **(2)** `espera_hasta_proxima` loguea `última pasada hace poco; la próxima en
  12.0 h` y duerme — correcto, existe para que cada despliegue no meta una pasada
  extra (su docstring cuenta las 562 corridas del crash-loop del 18-sep);
  **(3)** sin pasada no corre `run_pricing`, que vive **dentro** del loop después
  de `run_once`, así que no hay baselines ni detector;
  **(4)** los últimos candidatos vencen 13 h después de detectarse
  (`ranker.MAX_AGE_HOURS`) — también correcto, un precio de hace más de un ciclo
  no está verificado;
  **(5)** la ventana de publicación abre a las 08:00 de Santiago, y al abrir ya
  estaban todos vencidos hacía tres horas.
  ⇒ Después de **cualquier** despliegue que reinicie el scraper, hay que disparar
  la pasada a mano. El propio runner lo documenta: `--once` es una orden directa
  del operador y no espera la cadencia.

  ```bash
  docker compose exec scraper python -m scrapers.runner --once
  ```

  No desarma nada: `espera_hasta_proxima` sigue cubriendo el reinicio **no**
  supervisado, que es el caso que le importa. Detalle completo y la aritmética en
  `research/2026-11-06/INCIDENTE_canal_mudo.md`.

- **Un día con CERO publicaciones no lo reporta ninguna guarda.**
  `runner.pasadas_flacas` mira pasadas con pocas observaciones y el canario mira
  llaves que traen menos de lo suyo: las dos viven del lado de la ingesta.
  **Ninguna mira el canal.** El 6-nov el sistema pasó un día entero sin publicar
  con todos sus componentes sanos y no disparó nada — ni log, ni alerta. Es una
  guarda que falta, y es de una tercera altura: no "entró poco" ni "esta llave
  trae menos", sino "el producto no salió".
  **Desde el 2026-11-09 ya no falta**: `publisher/guarda_canal.py`, apagada por
  default, mira el PRIMER post del día y no el total. El por qué de esa
  distinción y el backtest de su umbral están en la §E.

- **Un test que construye su input con la MISMA suposición que el código no
  prueba nada — y en una firma de pago eso se paga con dinero.** Medido el
  2026-11-09: el webhook de MercadoPago verificaba la firma comparando el `ts`
  del header contra `time.time()`, y el `ts` de MercadoPago viene en
  **milisegundos**. O sea `abs(1,76e9 − 1,76e12)` contra una ventana de 10
  minutos: **el 100% de las notificaciones auténticas se habría rechazado con
  401**. Los 11 tests pasaban en verde porque armaban el `ts` en segundos, la
  misma unidad que el bug. Y el síntoma en producción no habría apuntado a la
  causa: PayPal cobrando normal y las suscripciones de MercadoPago sin
  activarse nunca.
  La salida no es "escribir más tests" sino **cerrar el lazo contra una fuente
  que no seas vos**: el SDK oficial del proveedor (acá
  `github.com/mercadopago/sdk-go`, `pkg/webhook/webhook.go`, que nombra la
  variable `tsMs` y compara contra `UnixMilli()`), un payload real, o el
  ejemplo literal de su documentación — `ts=1742505638683`, 13 dígitos, se ve a
  simple vista. En el mismo paso aparecieron dos divergencias más contra el
  SDK: el manifiesto firmado **omite los pares vacíos** (sin `x-request-id` es
  `id:X;ts:Y;`, no `id:X;request-id:;ts:Y;`) y la clave del header se compara
  en minúsculas.
  **Y hay un cuarto modo de falla del mismo color, hoy cerrado**: solo sabemos
  verificar `v1`, así que el día que MercadoPago migre a `v2` el webhook
  rechaza todo con el secreto bien y la firma bien. Un comentario no alcanza
  para eso — ahora cuando llega una versión desconocida se loguea a ERROR
  nombrándola, así un 401 en masa se diagnostica leyendo una línea en vez de
  revisando el secreto. La prueba contra una entrega real quedó en
  `scripts/verificar_firma_mercadopago.py`, que usa el verificador de
  producción y no una copia: cuando falla imprime el manifiesto, los dos
  hashes y cuántos dígitos tiene el `ts`.

---

## G. Detector, θ, backtest y publicación

Lo que decide si una señal es una oferta de verdad, y cómo se mide.

- **El producto reacondicionado no es una oferta, y envenenaba la calibración.**
  Un reacondicionado baja de precio y **se queda abajo**: su precio sigue la
  depreciación y el grado del equipo, no una promoción, así que `label_outcome` lo
  marca `fake` con razón. Medido el 2026-10-12 sobre `tecno-celulares` corriendo el
  backtest real con y sin ellos: la precisión sube de 67,4% a 78,1% (θ 0.10) y de
  41,7% a 71,4% (θ 0.20), y **desaparece el patrón invertido** que tenía la
  categoría —un descuento más grande predecía peor—, porque entre los aceptados con
  ≥30% el **44%** eran reacondicionados contra el **8%** entre los de menos de 30%.
  Era además un problema de producto ya materializado: **8 de las 132 ofertas
  publicadas eran reacondicionados**. Lo rechaza `detector.REJECT_REFURBISHED` vía
  `catalog.normalize.es_segunda_mano`, que mira el nombre (ninguna tienda expone la
  condición en un campo aparte) con tildes normalizadas. Alcance: 46% del catálogo
  de celulares y 29% del de notebooks; ~0% en el resto.

- **Al cambiar la cuota hay que recalcular los topes finos, o el limitante pasa a
  ser el tope.** `MAX_PER_STORE_PER_DAY` y `MAX_PER_CATEGORY_PER_DAY` acotan cuánto
  se lleva una tienda o una categoría por día, y si quedan bajos cortan antes que
  la cuota — que es justo lo que un tope no tiene que decidir. Pasó dos veces en
  tres días: al subir la cuota a 14, seis tiendas maduras × tope 2 daban un techo
  real de 12; al subirla a 30, 6 × 3 = 18 y 14 categorías × 2 = 28, las dos por
  debajo. La cuenta es `tiendas_con_baseline_madura × tope ≥ cuota` y
  `categorías × tope ≥ cuota`. Hoy: 6 tiendas × 5 = 30 y 14 categorías × 3 = 42.

- **El canal publica hardware de servidor si no se lo frena.** El 2026-10-20 salieron
  dos discos HPE de $5.989.990 y $7.789.990 que se llevaron **2 de los 14 lugares
  del día**. Lo rechaza `detector.REJECT_SERVER_HW` vía
  `catalog.normalize.es_hardware_servidor`, y **no es un techo de precio** a
  propósito: un televisor de 85" cuesta $1,9M y es consumo legítimo (14 aceptados en
  esa semana). Lo que descalifica al disco es qué es, no cuánto vale — también se
  filtra una memoria ECC de servidor de $16.990.
  Son 14 listings de los 847 de PC Factory (1,7%) y **no hay una llave que
  desactivar**: vienen mezclados en `Discos Internos SSD` y `Memorias PC`, que son
  llaves legítimas. Sobre el histórico, el filtro rechaza 5 de 11.485 aceptados
  (0,04%).
  ⚠️ Dos patrones que parecían obvios quedaron AFUERA porque filtraban consumo, y
  están en el docstring para que no vuelvan: **`rack`** atrapaba el "Nike Squat
  Rack" de $449.990 y un "Rack Para Lavadora", y **`SFF`/`BC`** atrapaban una
  "Torta Red Velvet Bc" de Tottus de $4.590.

- **Los θ de `categories.discount_threshold` NO están calibrados.** Son valores
  de partida del plan. El gate de F1 es el output de `pricing/backtest.py`:
  precisión ≥80% con ≥3 ofertas/día/canal.

- **La liquidación de temporada es una oferta y va al canal** (decidido el
  2026-10-01, PLAN_TIENDAS §1.3). El detector nunca la rechazó: `detect_ramp`
  exige un alza sostenida (≥15% sobre el p50 por ≥5 días entre d−21 y d−3) ANTES
  de la baja, y una liquidación baja sin haber subido, así que `ramp_flag` queda
  en False y se acepta. Lo que estaba mal era la **medición**: `label_outcome`
  marcaba `fake` todo pozo que se queda abajo, y como θ sale del backtest, eso
  empujaba θ hacia arriba hasta dejar afuera justo las mejores ofertas de
  vestuario y calzado. La corrección es `LABEL_LIQUIDATION`, y el discriminante
  mira el pasado: `price < piso de 60 días` es liquidación (precio nunca visto),
  `price >= piso` es el inflado volviendo a un nivel que ya existía. Cuenta como
  acierto en `precision` y lleva columna propia en el reporte, con aviso cuando
  pasa la mitad de los aciertos — un canal cuya precisión es toda liquidación es
  un outlet, no un canal de ofertas.

- **El 89% de lo que el backtest llama `fake` NO es un precio inflado, y eso hace
  que la precisión medida subestime al detector.** `label_outcome` usa "¿el precio
  volvió a subir?" como proxy de "¿era una oferta real?", y ese proxy falla en toda
  categoría con tendencia descendente de precio — o sea en toda la tecnología.
  Clasificados los 19 `fake` de las 7 categorías con datos, a sus θ vigentes
  (2026-10-12), según la forma del futuro de la señal:

        SIGUE_BAJO    13 (68%)   el precio bajó TODAVÍA MÁS después de la señal
        PLANO          4 (21%)   se quedó exactamente en el precio publicado
        REBOTA_POCO    2 (10%)   subió algo, sin llegar al umbral de recuperación

  Los dos primeros no son fallas: si se publica a $99.990 un producto cuyo p50 era
  $134.990 y después baja a $79.990, **la oferta fue real** —el descuento existía y
  quien compró obtuvo un precio genuino—; que siga bajando no la vuelve falsa, la
  vuelve "no era el fondo". `PLANO` es un cambio de precio de lista, tampoco un
  inflado. En `tecno-celulares` el 75% de los `fake` son `SIGUE_BAJO`, que es la
  misma raíz del caso reacondicionado pero más general: los productos de tecnología
  bajan de precio por ciclo de producto, no por promoción.
  Es exactamente el mecanismo que motivó `LABEL_LIQUIDATION` (§1.3), un nivel más
  abajo: el discriminante del piso solo rescata los que bajan a un precio **nunca
  visto**, así que uno que baja a un nivel donde ya había estado queda `fake`
  aunque después siga bajando.
  ⚠️ **No se tocó el etiquetado**, y a propósito: son 19 muestras. El Cyber Monday
  del 5-7 de octubre aportó ~1.000 señales/día y se puede etiquetar desde el 5 de
  noviembre — recién ahí hay evidencia para decidir si `SIGUE_BAJO` cuenta como
  acierto, y mover el gate con 19 casos sería calibrar a ojo.

- **El "patrón invertido" de `ferre-jardin` NO existe: es ruido de muestra chica.**
  La precisión que cae de 76,5% a 50% y 0% al subir θ está construida sobre **6 a
  14 señales etiquetadas** (a θ 0.25 son 3 `real` y 3 `fake`). No confundirlo con
  `tecno-celulares`, donde el mecanismo sí quedó demostrado por los
  reacondicionados. Mirar los tres `fake` de jardín igual sirvió: son motosierras
  y cortadoras que bajaron de nivel y se quedaron, lo que llevó al hallazgo de
  arriba.

- **El piso de la liquidación se calcula hasta AYER, no con `min_60d`.**
  `backtest.piso_previo` corta en el comienzo del día a propósito: la pasada de la
  mañana ya trae el precio nuevo, así que el `min_60d` de la baseline con la que
  el detector acepta (que es la historia hasta la observación de la tarde) ya
  incluye la bajada, y `price < min_60d` **nunca se cumple**. Con eso, una
  liquidación de libro quedaba etiquetada `fake` igual que antes y la etiqueta
  nueva no servía para nada. Mirar menos datos no es look-ahead: es la versión
  conservadora.

- **Hay días que no se pueden replayear como días de mercado**
  (`backtest.DIAS_DEGRADADOS`, `--exclude-day`). El 18 y 19 de septiembre de 2026
  no tuvieron una sola observación; el 29 tuvo 19.361 puntos contra ~33.000. El
  daño no está donde parece: `replay_listing` ya salteaba los días sin
  observaciones, así que no emitían señales — pero sí contaban en el **divisor**
  de señales/día, que es la mitad del gate de F1. El numerador pierde las señales
  y el denominador igual cuenta el día: sobre 30 días con los tres adentro, el
  volumen sale 10% abajo. No se excluyen solos (cambiar el divisor del gate en
  silencio sería peor), pero el comando avisa si el rango los toca. Los días
  excluidos **siguen alimentando la baseline**: borrarles puntos sería la segunda
  implementación divergente que la regla de no-look-ahead prohíbe.

- **Una tienda nueva nace PUBLICANDO, y con el piso de historia en 20 días eso
  la pone en el canal antes de su propia evaluación de aceptación.** El default de
  `stores.publish_enabled` es `TRUE` —tiene que serlo, para no apagar las que ya
  estaban cuando la migración 40 agregó la columna—, así que una fila nueva
  publica salvo que diga lo contrario. Y la cuenta no cierra: una tienda conectada
  el 6-nov acumula los 20 días de `min_history_days` el **26-nov**, diez días
  antes del **6-dic** en que recién se la evalúa. La fecha anotada en el header de
  la migración **no se hace cumplir sola**: la hace cumplir
  `publish_enabled = FALSE` en el INSERT, como en `ripley`, `pc-express` y
  `unimarc`. Abrirla es un `UPDATE` del dueño después de correr
  `scripts.aceptacion_tienda`.
  Y conviene dejar la columna **afuera del `ON CONFLICT DO UPDATE`**: si el dueño
  ya la abrió, una reaplicación de la migración se la cerraría en silencio.
